# Python modules
from typing import Any

# DRF modules
from rest_framework.pagination import BasePagination
from rest_framework.request import Request as DRFRequest
from rest_framework.response import Response as DRFResponse
from rest_framework.serializers import Serializer
from rest_framework.status import HTTP_200_OK

# Django modules
from django.core.cache import cache
from django.db.models import QuerySet


class DRFResponseMixin:
    """Mixin to get DRF response."""

    def get_drf_response(
        self,
        request: DRFRequest,
        data: Any,
        serializer_class: type[Serializer],
        many: bool = False,
        paginator: BasePagination | None = None,
        status_code: int = HTTP_200_OK,
        headers: dict[str, str] | None = None,
    ) -> DRFResponse:
        """Serialize the data and return it. With a paginator: one page."""
        serializer_context: dict[str, Any] = {"request": request}

        if paginator and many:
            objects: list[Any] = paginator.paginate_queryset(
                queryset=data, request=request, view=self
            )
            serializer: Serializer = serializer_class(
                objects, many=many, context=serializer_context
            )
            return paginator.get_paginated_response(serializer.data)

        serializer = serializer_class(data, many=many, context=serializer_context)
        return DRFResponse(data=serializer.data, status=status_code, headers=headers)


class CachedListMixin:
    """Mixin to return a list from the cache."""

    def get_cached_list_response(
        self,
        cache_key: str,
        cache_timeout: int,
        queryset: QuerySet[Any],
        serializer_class: type[Serializer],
    ) -> DRFResponse:
        """Take the list from the cache. No list there: read it and save it."""
        data: list[dict[str, Any]] | None = cache.get(cache_key)
        if data is None:
            data = serializer_class(queryset, many=True).data
            cache.set(cache_key, data, cache_timeout)
        return DRFResponse(data=data, status=HTTP_200_OK)
