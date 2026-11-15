# Python modules
from collections.abc import Callable
from datetime import date, timedelta
from typing import Any 

# Django modules
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import (
    Avg,
    Case,
    CharField,
    Count,
    Exists,
    F,
    Max,
    Min,
    OuterRef,
    Prefetch,
    Q,
    QuerySet,
    Subquery,
    Value,
    When,
)
from django.db.models.functions import Coalesce, Concat, TruncMonth
from django.utils import timezone
from django.utils.text import slugify

# Project modules
from apps.blog.models import Category, Comment, Post, Tag

User = get_user_model()

NEWEST_POSTS_LIMIT = 5 
PAGE_SIZE = 10
EDIT_THRESHOLD = timedelta(hours=1)
UNCATEGORIZED = "Uncategoized"
TOP_AUTHORS_LIMIT = 5
AVERAGE_PRECISION = 2
FULL_NAME_SEPARATOR = " "

HOT_MIN_COMMENTS = 10
NORMAL_MIN_COMMENTS = 3
POPULARITY_HOT = "hot"
POPULARITY_NORMAL = "normal"
POPULARITY_QUIET = "quiet"

FEED_LIMIT = 50
NEWEST_WITH_TAGS_LIMIT = 20
FEED_SEPARATOR = " | "
TAGS_SEPARATOR = ", "

# Level 1. Fist queries

def categories_by_name() -> QuerySet[Category]:
    """1. All categories, sorted by name A -> Z."""
    return Category.objects.order_by("name")

def published_posts() -> QuerySet[Post]:
    """2. Published posts, newest first."""
    return Post.objects.filter(status=Post.Status.PUBLISHED).order_by("-created_at")

def newest_published_posts() -> QuerySet[Post]:
    """3. The 5 newest published posts."""
    return published_posts()[:NEWEST_POSTS_LIMIT]

def post_by_slug(slug: str) -> Post | None:
    """4. The post with this slug, or None."""
    return Post.objects.filter(slug=slug).first()

def active_users_count() -> int:
    """5. Number of active users without staff."""
    return User.objects.filter(is_active=True, is_staff=False).count()

def has_drafts() -> bool:
    """6. True if there is at least one draft."""
    return Post.objects.filter(status=Post.Status.DRAFT).exists()

def published_posts_page(page: int) -> QuerySet[Post]:
    """7. One page (10 posts) of published posts, newest first."""
    start: int = (page - 1) * PAGE_SIZE
    return published_posts()[start: start + PAGE_SIZE]

QUERIES: dict[int, Callable[..., Any]] = {
   1: categories_by_name,
   2: published_posts,
   3: newest_published_posts,
   4: post_by_slug,
   5: active_users_count,
   6: has_drafts,
   7: published_posts_page, 
}