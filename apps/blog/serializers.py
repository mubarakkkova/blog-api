# DRF modules
from rest_framework.serializers import ModelSerializer

# Project modules
from apps.blog.models import Category, Tag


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

