# Python modules
from collections.abc import Callable
from functools import wraps
from typing import Any

# DRF modules
from rest_framework.request import Request as DRFRequest
from rest_framework.response import Response as DRFResponse
from rest_framework.serializers import Serializer
from rest_framework.status import HTTP_400_BAD_REQUEST, HTTP_404_NOT_FOUND

# Django modules
from django.db.models import Manager, QuerySet

METHODS_WITH_BODY = ("POST", "PUT", "PATCH")
METHODS_WITH_INSTANCE = ("PUT", "PATCH")


def validate_serializer_data(
    serializer_class: type[Serializer],
    many: bool = False,
    methods: tuple[str, ...] | None = None,
) -> Callable:
    """
    Decorator to check the request data with a serializer.

    -methods: check only these HTTP methods. None: check every method.
    """

    def decorator(func: Callable) -> Callable:

        @wraps(func)
        def wrapper(
            self: Any, request: DRFRequest, *args: Any, **kwargs: Any
        ) -> DRFResponse:
            """Bad data: 400. Good data: the serializer goes to kwargs."""
            if methods is not None and request.method not in methods:
                return func(self, request, *args, **kwargs)

            data: Any = (
                request.data
                if request.method in METHODS_WITH_BODY
                else request.query_params
            )
            # PUT and PATCH change the found object, POST creates a new one
            instance: Any = (
                kwargs.get("object")
                if request.method in METHODS_WITH_INSTANCE
                else None
            )
            serializer: Serializer = serializer_class(
                instance=instance,
                data=data,
                context={"request": request},
                many=many,
                partial=request.method == "PATCH",
            )
            if not serializer.is_valid():
                return DRFResponse(data=serializer.errors, status=HTTP_400_BAD_REQUEST)

            kwargs["serializer"] = serializer
            kwargs["validated_data"] = serializer.validated_data.copy()
            return func(self, request, *args, **kwargs)

        return wrapper

    return decorator


def find_queryset_object_by_query_pk(
    queryset: QuerySet[Any] | Manager[Any] | Callable[[DRFRequest], QuerySet[Any]],
    entity_name: str,
) -> Callable:
    """
    Decorator to find an object by the pk from the URL.

    - queryset: where to look. It can be a function that takes the request.
    - entity_name: the name of the object for the error messages.
    """

    def decorator(func: Callable) -> Callable:

        @wraps(func)
        def wrapper(
            self: Any, request: DRFRequest, *args: Any, **kwargs: Any
        ) -> DRFResponse:
            """Not a number: 400. Not found: 404. Found: kwargs["object"]."""
            pk: str = kwargs.get("pk", "")
            if not pk.isdigit():
                return DRFResponse(
                    data={"detail": f"{entity_name} ID must be a number."},
                    status=HTTP_400_BAD_REQUEST,
                )

            objects: QuerySet[Any] | Manager[Any] = (
                queryset(request) if callable(queryset) else queryset
            )
            found: Any = objects.filter(pk=pk).first()
            if found is None:
                return DRFResponse(
                    data={"detail": f"{entity_name} with ID {pk} hasn't been found."},
                    status=HTTP_404_NOT_FOUND,
                )

            # A plain ViewSet doesn't call has_object_permission() by itself
            self.check_object_permissions(request, found)

            kwargs["object"] = found
            return func(self, request, *args, **kwargs)

        return wrapper

    return decorator


def use_current_user(func: Callable) -> Callable:
    """Decorator to put the logged-in user into kwargs["object"]."""

    @wraps(func)
    def wrapper(
        self: Any, request: DRFRequest, *args: Any, **kwargs: Any
    ) -> DRFResponse:
        """The current user is the object of the endpoint."""
        kwargs["object"] = request.user
        return func(self, request, *args, **kwargs)

    return wrapper
