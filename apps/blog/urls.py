# DRF modules
from rest_framework.routers import DefaultRouter

# Django modules
from django.urls import include, path

# Project modules
from apps.blog.views import (
    CategoryViewSet,
    PostViewSet,
    TagViewSet,
)

router = DefaultRouter(trailing_slash=False)
router.register(prefix="categories", viewset=CategoryViewSet, basename="category")
router.register(prefix="tags", viewset=TagViewSet, basename="tag")
router.register(prefix="posts", viewset=PostViewSet, basename="post")

urlpatterns = [
    path("v1/", include(router.urls)),
]
