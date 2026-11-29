# Python modules
from typing import Any

from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.request import Request as DRFRequest
from rest_framework.response import Response as DRFResponse
from rest_framework.status import (
    HTTP_200_OK,
    HTTP_201_CREATED,
)

# DRF modules
from rest_framework.viewsets import ViewSet
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView

from apps.abstracts.decorators import use_current_user, validate_serializer_data
from apps.abstracts.mixins import DRFResponseMixin

# Project modules
from apps.auths.models import User
from apps.auths.serializers import (
    UserLoginSerializer,
    UserRegisterSerializer,
    UserSerializer,
)

ACCESS_TOKEN_HEADER = "X-Access-Token"
REFRESH_TOKEN_HEADER = "X-Refresh-Token"


class UserViewSet(DRFResponseMixin, ViewSet):
    """Register, log in and see or change your profile."""

    @action(
        methods=("POST",),
        detail=False,
        url_path="register",
        url_name="register",
        permission_classes=(AllowAny,),
    )
    @validate_serializer_data(serializer_class=UserRegisterSerializer)
    def register(self, request: DRFRequest, *args: Any, **kwargs: Any) -> DRFResponse:
        """Create a user."""
        serializer: UserRegisterSerializer = kwargs["serializer"]
        serializer.save()
        return DRFResponse(data=serializer.data, status=HTTP_201_CREATED)

    @action(
        methods=("POST",),
        detail=False,
        url_path="login",
        url_name="login",
        permission_classes=(AllowAny,),
    )
    @validate_serializer_data(serializer_class=UserLoginSerializer)
    def login(self, request: DRFRequest, *args: Any, **kwargs: Any) -> DRFResponse:
        """The user's data in the body, the tokens in the headers."""
        user: User = kwargs["validated_data"]["user"]
        refresh_token: RefreshToken = RefreshToken.for_user(user)
        return self.get_drf_response(
            request=request,
            data=user,
            serializer_class=UserSerializer,
            headers={
                ACCESS_TOKEN_HEADER: str(refresh_token.access_token),
                REFRESH_TOKEN_HEADER: str(refresh_token),
            },
        )

    @action(
        methods=("GET", "PATCH"),
        detail=False,
        url_path="me",
        url_name="me",
    )
    @use_current_user
    @validate_serializer_data(serializer_class=UserSerializer, methods=("PATCH",))
    def me(self, request: DRFRequest, *args: Any, **kwargs: Any) -> DRFResponse:
        """GET: my profile. PATCH: change my first and last name."""
        if request.method == "PATCH":
            serializer: UserSerializer = kwargs["serializer"]
            serializer.save()
        return self.get_drf_response(
            request=request,
            data=request.user,
            serializer_class=UserSerializer,
        )


class TokenRefreshHeaderView(TokenRefreshView):
    """Refresh token in the body -> a new access token in the header."""

    def post(self, request: DRFRequest, *args: Any, **kwargs: Any) -> DRFResponse:
        """Move the new access token from the body to the header."""
        response: DRFResponse = super().post(request, *args, **kwargs)
        if response.status_code == HTTP_200_OK:
            response[ACCESS_TOKEN_HEADER] = response.data.pop("access")
        return response
