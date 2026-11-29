# DRF modules
from rest_framework.serializers import IntegerField, ModelSerializer

# Project modules
from apps.auths.serializers import UserShortSerializer
from apps.blog.models import Category, Post, Tag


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
