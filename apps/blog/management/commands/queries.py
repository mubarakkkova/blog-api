# Python modules
from collections.abc import Callable
from datetime import timedelta
from typing import Any

# Django modules
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.db import connection
from django.db.models import Count, Model, QuerySet
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

# Project modules
from apps.blog.models import Post
from apps.blog.queries import QUERIES

User = get_user_model()

ROWS_TO_SHOW = 5
CHANGING_QUERIES = range(40, 45)  # 40-44 change the data
INDENT = "  "

# Sample arguments: {query number: {argument: value}}.
# Slugs come from the seed lists. Values that depend on the random data
# (a post slug, an email, a word...) are filled in from the database.
QUERY_ARGUMENTS: dict[int, dict[str, Any]] = {
    7: {"page": 2},
    9: {"domain": "example.com"},
    11: {"slugs": ["python", "django", "devops"]},
    13: {"days": 30},
    16: {"tag_slug": "docker"},
    17: {"category_slug": "python"},
    34: {"min_posts": 10},
    40: {"name": "Django ORM"},
    41: {"days": 180},
    42: {"category_slug": "python", "tag_slug": "tutorial"},
    43: {"source_slug": "career", "target_slug": "frontend"},
}
DAYS_FOR_RANGE = 60
NAME_PREFIX_LEN = 3
MIN_TAGS_FOR_BOTH = 2


class Command(BaseCommand):
    """Run the ORM queries from apps/blog/queries.py."""

    help = "Run the ORM queries and show the result and the number of SQL queries."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "--number",
            type=int,
            help="Run only the query with this number",
        )
        parser.add_argument(
            "--sql",
            action="store_true",
            help="Also print the SQL that Django sent to the database",
        )

    def handle(self, *args: Any, **options: Any) -> None:
        """Command entry point."""
        number: int | None = options["number"]
        show_sql: bool = options["sql"]

        if number is not None and number not in QUERIES:
            raise CommandError(
                f"There is no query #{number}. Choose from 1 to {len(QUERIES)}."
            )

        arguments: dict[int, dict[str, Any]] = self.__build_arguments()

        numbers: list[int] = (
            [number]
            if number is not None
            else [n for n in QUERIES if n not in CHANGING_QUERIES]
        )
        query_number: int
        for query_number in numbers:
            self.__run_query(
                number=query_number,
                arguments=arguments.get(query_number, {}),
                show_sql=show_sql,
            )

    def __build_arguments(self) -> dict[int, dict[str, Any]]:
        """Sample arguments. Values from the database make the results non-empty."""
        arguments: dict[int, dict[str, Any]] = {
            key: dict(value) for key, value in QUERY_ARGUMENTS.items()
        }

        post: Post | None = Post.objects.order_by("-created_at").first()
        if post is not None:
            word: str = post.title.split()[0].lower()
            arguments[4] = {"slug": post.slug}
            arguments[8] = {"word": word}
            arguments[22] = {"text": word}

        now: Any = timezone.now()
        arguments[12] = {"year": now.year, "month": now.month}
        arguments[14] = {
            "start": (now - timedelta(days=DAYS_FOR_RANGE)).date(),
            "end": now.date(),
        }

        author: Any = User.objects.filter(posts__status=Post.Status.PUBLISHED).first()
        if author is not None:
            arguments[15] = {"email": author.email.upper()}
            first_letters: str = author.last_name[:NAME_PREFIX_LEN]
            arguments[37] = {"text": f"{author.first_name} {first_letters}".lower()}

        tagged_post: Post | None = (
            Post.objects.annotate(tag_count=Count("tags"))
            .filter(tag_count__gte=MIN_TAGS_FOR_BOTH)
            .first()
        )
        if tagged_post is not None:
            slugs: list[str] = list(
                tagged_post.tags.values_list("slug", flat=True)[:MIN_TAGS_FOR_BOTH]
            )
            arguments[21] = {"first_slug": slugs[0], "second_slug": slugs[1]}

        return arguments

    def __run_query(
        self, number: int, arguments: dict[str, Any], show_sql: bool
    ) -> None:
        """Run one query, count its SQL queries and print the result."""
        function: Callable[..., Any] = QUERIES[number]

        with CaptureQueriesContext(connection) as context:
            result: Any = function(**arguments)
            # A QuerySet is lazy: run it here, inside the "with" block
            rows: list[Any] | None = (
                list(result) if isinstance(result, QuerySet) else None
            )

        sql_count: int = len(context.captured_queries)
        word: str = "query" if sql_count == 1 else "queries"
        self.stdout.write(
            self.style.SUCCESS(
                f"#{number} {function.__name__} — {sql_count} SQL {word}"
            )
        )

        if show_sql:
            captured: dict[str, str]
            for captured in context.captured_queries:
                self.stdout.write(captured["sql"])

        if rows is not None:
            annotations: list[str] = list(result.query.annotations)
            self.__write_rows(rows, annotations)
        elif isinstance(result, list):
            self.__write_rows(result, [])
        elif isinstance(result, dict):
            self.__write_rows([f"{key}: {value}" for key, value in result.items()], [])
        else:
            self.stdout.write(f"{INDENT}{result}")
        self.stdout.write("")

    def __write_rows(self, rows: list[Any], annotations: list[str]) -> None:
        """First rows of a list or a QuerySet and the total number of rows."""
        row: Any
        for row in rows[:ROWS_TO_SHOW]:
            if isinstance(row, Model) and annotations:
                values: dict[str, Any] = {
                    name: getattr(row, name) for name in annotations
                }
                self.stdout.write(f"{INDENT}{row} {values}")
            else:
                self.stdout.write(f"{INDENT}{row}")
        self.stdout.write(f"{INDENT}({len(rows)} rows)")
