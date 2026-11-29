# Third-party modules
from celery import shared_task

# Django modules
from django.conf import settings
from django.core.mail import send_mail

# Project modules
from apps.blog.models import Comment


@shared_task(name="send_new_comment_email")
def send_new_comment_email(comment_id: int) -> None:
    """Send an email to the author of the post about a new comment."""
    comment: Comment = Comment.objects.select_related("author", "post__author").get(
        id=comment_id
    )
    send_mail(
        subject=f'New comment on "{comment.post.title}"',
        message=f"{comment.author.full_name} wrote:\n\n{comment.body}",
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[comment.post.author.email],
    )
