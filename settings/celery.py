# Python modules
import os

# Third-party modules
from celery import Celery

# Project modules
from settings.conf import ENV_ID

# The same settings as manage.py: settings.env.<BLOG_ENV_ID>
os.environ.setdefault("DJANGO_SETTINGS_MODULE", f"settings.env.{ENV_ID}")

app = Celery("blog")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
