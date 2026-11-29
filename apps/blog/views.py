# Python modules
from typing import Any

# DRF modules
from rest_framework.decorators import action
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny, IsAuthenticatedOrReadOnly
from rest_framework.request import Request as DRFRequest
from rest_framework.response import Response as DRFResponse
from rest_framework.status import HTTP_201_CREATED, HTTP_204_NO_CONTENT
from rest_framework.viewsets import ViewSet

# Django modules
from django.db.models import Count, Q, QuerySet

# Project modules
from apps.abstracts.decorators import (
    find_queryset_object_by_query_pk,
    validate_serializer_data,
)
from apps.abstracts.mixins import CachedListMixin, DRFResponseMixin
from apps.blog.models import Category, Comment, Post, Tag
from apps.blog.permissions import IsPostAuthor
from apps.blog.serializers import (
    CategorySerializer,
    CommentSerializer,
    PostDetailSerializer,
    PostListSerializer,
    PostWriteSerializer,
    TagSerializer,
)
from apps.blog.tasks import send_new_comment_email

POSTS_PAGE_SIZE = 10
CACHE_TIMEOUT = 60 * 10  # 10 minutes
CATEGORIES_CACHE_KEY = "categories"
TAGS_CACHE_KEY = "tags"


class PostPagination(PageNumberPagination):
    """10 posts on a page: ?page=2."""

    page_size = POSTS_PAGE_SIZE


def posts_with_details() -> QuerySet[Post]:
    """Posts with author, category, tags and comments_count. No N+1."""
    return (
        Post.objects.select_related("author", "category")
        .prefetch_related("tags")
        .annotate(comments_count=Count("comments"))
    )


def visible_posts(request: DRFRequest) -> QuerySet[Post]:
    """Published posts and the drafts of the current user."""
    posts: QuerySet[Post] = posts_with_details()
    # AnonymousUser can't be used in filter(): check the login first
    if request.user.is_authenticated:
        return posts.filter(Q(status=Post.Status.PUBLISHED) | Q(author=request.user))
    return posts.filter(status=Post.Status.PUBLISHED)


class CategoryViewSet(CachedListMixin, ViewSet):
    """Categories from the cache."""

    permission_classes = (AllowAny,)

    def list(self, request: DRFRequest, *args: Any, **kwargs: Any) -> DRFResponse:
        """All categories, A -> Z."""
        return self.get_cached_list_response(
            cache_key=CATEGORIES_CACHE_KEY,
            cache_timeout=CACHE_TIMEOUT,
            queryset=Category.objects.order_by("name"),
            serializer_class=CategorySerializer,
        )


class TagViewSet(CachedListMixin, ViewSet):
    """Tags from the cache."""

    permission_classes = (AllowAny,)

    def list(self, request: DRFRequest, *args: Any, **kwargs: Any) -> DRFResponse:
        """All tags, A -> Z."""
        return self.get_cached_list_response(
            cache_key=TAGS_CACHE_KEY,
            cache_timeout=CACHE_TIMEOUT,
            queryset=Tag.objects.order_by("name"),
            serializer_class=TagSerializer,
        )


class PostViewSet(DRFResponseMixin, ViewSet):
    """Posts and their comments."""

    permission_classes = (IsAuthenticatedOrReadOnly, IsPostAuthor)

    def list(self, request: DRFRequest, *args: Any, **kwargs: Any) -> DRFResponse:
        """Published posts, newest first, 10 on a page. ?category=<slug>."""
        posts: QuerySet[Post] = posts_with_details().filter(
            status=Post.Status.PUBLISHED
        )
        category_slug: str | None = request.query_params.get("category")
        if category_slug:
            posts = posts.filter(category__slug=category_slug)

        return self.get_drf_response(
            request=request,
            data=posts.order_by("-created_at", "-id"),
            serializer_class=PostListSerializer,
            many=True,
            paginator=PostPagination(),
        )

    @find_queryset_object_by_query_pk(queryset=visible_posts, entity_name="Post")
    def retrieve(self, request: DRFRequest, *args: Any, **kwargs: Any) -> DRFResponse:
        """One post. A draft: only for its author."""
        return self.get_drf_response(
            request=request,
            data=kwargs["object"],
            serializer_class=PostDetailSerializer,
        )

    @validate_serializer_data(serializer_class=PostWriteSerializer)
    def create(self, request: DRFRequest, *args: Any, **kwargs: Any) -> DRFResponse:
        """Create a post. The author is the current user."""
        serializer: PostWriteSerializer = kwargs["serializer"]
        post: Post = serializer.save(author=request.user)
        return self.get_drf_response(
            request=request,
            data=posts_with_details().get(pk=post.pk),
            serializer_class=PostDetailSerializer,
            status_code=HTTP_201_CREATED,
        )

    @find_queryset_object_by_query_pk(queryset=visible_posts, entity_name="Post")
    @validate_serializer_data(serializer_class=PostWriteSerializer)
    def partial_update(
        self, request: DRFRequest, *args: Any, **kwargs: Any
    ) -> DRFResponse:
        """Change the post. Only the author."""
        serializer: PostWriteSerializer = kwargs["serializer"]
        serializer.save()
        return self.get_drf_response(
            request=request,
            data=posts_with_details().get(pk=kwargs["object"].pk),
            serializer_class=PostDetailSerializer,
        )

    @find_queryset_object_by_query_pk(queryset=visible_posts, entity_name="Post")
    def destroy(self, request: DRFRequest, *args: Any, **kwargs: Any) -> DRFResponse:
        """Delete the post. The author or staff."""
        post: Post = kwargs["object"]
        post.delete()
        return DRFResponse(status=HTTP_204_NO_CONTENT)

    @action(
        methods=("GET", "POST"),
        detail=True,
        url_path="comments",
        url_name="comments",
        # Without IsPostAuthor: anyone logged in may comment
        permission_classes=(IsAuthenticatedOrReadOnly,),
    )
    @find_queryset_object_by_query_pk(
        queryset=Post.objects.filter(status=Post.Status.PUBLISHED),
        entity_name="Post",
    )
    @validate_serializer_data(serializer_class=CommentSerializer, methods=("POST",))
    def comments(self, request: DRFRequest, *args: Any, **kwargs: Any) -> DRFResponse:
        """GET: comments of the post, oldest first. POST: add a comment."""
        post: Post = kwargs["object"]

        if request.method == "POST":
            serializer: CommentSerializer = kwargs["serializer"]
            comment: Comment = serializer.save(post=post, author=request.user)
            # No email about a comment on your own post
            if post.author_id != request.user.id:
                send_new_comment_email.delay(comment.id)
            return self.get_drf_response(
                request=request,
                data=comment,
                serializer_class=CommentSerializer,
                status_code=HTTP_201_CREATED,
            )

        comments: QuerySet[Comment] = post.comments.select_related("author").order_by(
            "created_at", "id"
        )
        return self.get_drf_response(
            request=request,
            data=comments,
            serializer_class=CommentSerializer,
            many=True,
        )
