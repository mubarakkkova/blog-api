# Python modules
from typing import Any

# DRF modules
from rest_framework.permissions import SAFE_METHODS, BasePermission
from rest_framework.request import Request as DRFRequest

# Project modules
from apps.blog.models import Post


class IsPostAuthor(BasePermission):
    """
    Read: everyone.
    Change: only the author.
    Delete: the author or a staff user.
    """

    message = "Only the author can do this."

    def has_object_permission(self, request: DRFRequest, view: Any, obj: Post) -> bool:
        """True if this user may do this with this post."""
        if request.method in SAFE_METHODS:
            return True
        if request.method == "DELETE" and request.user.is_staff:
            return True
        return obj.author_id == request.user.id
