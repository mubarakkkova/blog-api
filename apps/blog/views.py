# Python modules
from typing import Any

# DRF modules
from rest_framework.permissions import AllowAny
from rest_framework.request import Request as DRFRequest
from rest_framework.response import Response as DRFResponse
from rest_framework.viewsets import ViewSet

#Project modules
from apps.abstracts.mixins import DRFResponseMixin
from apps.blog.models import Category, Tag
from apps.blog.serializers import (
    CategorySerializer,
    TagSerializer,
)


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