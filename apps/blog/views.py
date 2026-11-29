# Python modules
from typing import Any

# DRF modules
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny, IsAuthenticatedOrReadOnly
from rest_framework.request import Request as DRFRequest
from rest_framework.response import Response as DRFResponse
from rest_framework.viewsets import ViewSet

# Django modules
from django.db.models import Count, Q, QuerySet

# Project modules
from apps.abstracts.decorators import find_queryset_object_by_query_pk
from apps.abstracts.mixins import DRFResponseMixin
from apps.blog.models import Category, Post, Tag
from apps.blog.serializers import (
    CategorySerializer,
    PostDetailSerializer,
    PostListSerializer,
    TagSerializer,
)

POSTS_PAGE_SIZE = 10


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


class CategoryViewSet(DRFResponseMixin, ViewSet):
    """All categories. For everyone."""

    permission_classes = (AllowAny,)

    def list(self, request: DRFRequest, *args: Any, **kwargs: Any) -> DRFResponse:
        """All categories, A -> Z."""
        return self.get_drf_response(
            request=request,
            data=Category.objects.order_by("name"),
            serializer_class=CategorySerializer,
            many=True,
        )


class TagViewSet(DRFResponseMixin, ViewSet):
    """All tags. For everyone."""

    permission_classes = (AllowAny,)

    def list(self, request: DRFRequest, *args: Any, **kwargs: Any) -> DRFResponse:
        """All tags, A -> Z."""
        return self.get_drf_response(
            request=request,
            data=Tag.objects.order_by("name"),
            serializer_class=TagSerializer,
            many=True,
        )


class PostViewSet(DRFResponseMixin, ViewSet):
    """Posts and their comments."""

    permission_classes = (IsAuthenticatedOrReadOnly,)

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
        """One post. A draft: only fot its author."""
        return self.get_drf_response(
            request=request,
            data=kwargs["object"],
            serializer_class=PostDetailSerializer,
        )
