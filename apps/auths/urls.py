# DRF modules
from rest_framework.routers import DefaultRouter

# Django modules
from django.urls import include, path

# Project modules
from apps.auths.views import TokenRefreshHeaderView, UserViewSet

router = DefaultRouter(trailing_slash=False)
router.register(prefix="users", viewset=UserViewSet, basename="user")

urlpatterns = [
    path("v1/", include(router.urls)),
    path(
        "v1token/refresh/",
        TokenRefreshHeaderView.as_view(),
        name="token-refresh",
    ),
]
