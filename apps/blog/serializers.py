# Python modules
from typing import Any

# DRF modules
from rest_framework.serializers import IntegerField, ModelSerializer

# Django modules
from django.utils.text import slugify

# Project modules
from apps.auths.serializers import UserShortSerializer
from apps.blog.models import Category, Comment, Post, Tag

SLUG_MAX_LEN: int = Post._meta.get_field("slug").max_length
FIRST_DUPLICATE_SUFFIX = 2
DEFAULT_SLUG = "post"


def build_unique_slug(title: str) -> str:
    """my-post, my-post-2, my-post-3, ... like in seed."""
    base: str = slugify(title)[:SLUG_MAX_LEN].strip("-") or DEFAULT_SLUG
    slug: str = base
    number: int = FIRST_DUPLICATE_SUFFIX
    while Post.objects.filter(slug=slug).exists():
        suffix: str = f"-{number}"
        slug = f"{base[: SLUG_MAX_LEN - len(suffix)].strip('-')}{suffix}"
        number += 1
    return slug


class CategorySerializer(ModelSerializer):
    """A category."""

    class Meta:
        """Meta data of the serializer"""

        model = Category
        fields = ("id", "name", "slug")


class TagSerializer(ModelSerializer):
    """A tag."""

    class Meta:
        """Meta data of the serializer."""

        model = Tag
        fields = ("id", "name", "slug")


class PostListSerializer(ModelSerializer):
    """A post in the list: objects instead of ids."""

    author = UserShortSerializer(read_only=True)
    category = CategorySerializer(read_only=True)
    tags = TagSerializer(many=True, read_only=True)
    # Not a model field: it comes from annotate()
    comments_count = IntegerField(read_only=True)

    class Meta:
        """Meta data of the serializer."""

        model = Post
        fields = (
            "id",
            "title",
            "slug",
            "author",
            "category",
            "tags",
            "comments_count",
            "created_at",
        )


class PostDetailSerializer(PostListSerializer):
    """One post: the list fields + body and updated_at."""

    class Meta(PostListSerializer.Meta):
        """Meta data of the serializer."""

        fields = (*PostListSerializer.Meta.fields, "body", "updated_at")


class PostWriteSerializer(ModelSerializer):
    """Create or change a post. The client sends ids."""

    class Meta:
        """Meta data of the serializer."""

        model = Post
        fields = ("title", "body", "category", "tags", "status")

    def create(self, validated_data: dict[str, Any]) -> Post:
        """The slug is made from the title."""
        validated_data["slug"] = build_unique_slug(validated_data["title"])
        return super().create(validated_data)


class CommentSerializer(ModelSerializer):
    """A comment. The client sends only body."""

    author = UserShortSerializer(read_only=True)

    class Meta:
        """Meta data of the serializer."""

        model = Comment
        fields = ("id", "author", "body", "created_at")
