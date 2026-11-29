# Blog API

REST API for a blog made with Django and Django REST Framework.

## Features
- Custom User model with email login
- JWT auth (tokens in the response headers)
- REST API for posts, comments, categories and tags
- Redis cache for categories and tags
- Celery: email to the author about a new comment
- Categories, tags, posts, comments
- Seed command for fake data
- Admin panel with Django Unfold
- SQLite for local dev
- PostgreSQL conf for production

## ERD

![ERD](docs/erd.png)

## How to run

```bash
pip install -r requirements/dev.txt
python manage.py migrate
python manage.py seed
python manage.py createsuperuser
python manage.py runserver
```

Redis must be running, and the Celery worker runs in a second terminal (see [Redis and Celery](#redis-and-celery)).

Admin: http://127.0.0.1:8000/admin/

## Seeding

```bash
python manage.py seed
```

Arguments:
- `--users` - number of users (default 20)
- `--posts` - number of posts (default 100)
- `--comments` - number of comments (default 500)
- `--clear` - delete old data before seeding (superusers are not deleted)

Example:

```bash
python manage.py seed --users 50 --posts 300 --comments 1500
```

Password for all seeded users: `seedpass123`

## Admin

Screenshots:

Dashboard

![Dashboard](docs/screenshots/dashboard.png)

Post list with filters

![Post list](docs/screenshots/post_list_filters.png)

Post edit page

![Post edit](docs/screenshots/post_edit.png)

User list

![User list](docs/screenshots/user_list.png)

## Queries

All 50 ORM queries are in `apps/blog/queries.py`.

Run all queries (except 40-44, they change the data):

```bash
python manage.py queries
```

Run one query:

```bash
python manage.py queries --number 33
```

Show the SQL too:

```bash
python manage.py queries --number 6 --sql
```

Example output:

```
#29 posts_stats — 1 SQL query
  total: 100
  published: 85
  drafts: 15
  first_post_at: 2025-11-16 18:01:04.934403+00:00
  last_post_at: 2026-11-12 02:10:08.934403+00:00
  (5 rows)

#33 top_authors — 1 SQL query
  brian.leonard@blog.kz {'published_count': 10}
  ronald.beltran@mail.com {'published_count': 7}
  joseph.berry@mail.com {'published_count': 6}
  nathaniel.phillips@mail.com {'published_count': 6}
  anne.wells@mail.com {'published_count': 5}
  (5 rows)
```

## API

| Method   | URL                                | Who                 | What it does                                  |
|----------|------------------------------------|---------------------|-----------------------------------------------|
| `POST`   | `/api/auths/v1/users/register`     | everyone            | Creates a user                                |
| `POST`   | `/api/auths/v1/users/login`        | everyone            | Email + password → tokens in the headers      |
| `POST`   | `/api/auths/v1/token/refresh`      | everyone            | Refresh token → a new access token in the header |
| `GET`    | `/api/auths/v1/users/me`           | logged in           | My profile                                    |
| `PATCH`  | `/api/auths/v1/users/me`           | logged in           | Change my first and last name                 |
| `GET`    | `/api/blog/v1/categories`          | everyone            | All categories (cached)                       |
| `GET`    | `/api/blog/v1/tags`                | everyone            | All tags (cached)                             |
| `GET`    | `/api/blog/v1/posts`               | everyone            | Published posts, 10 per page, `?category=<slug>` |
| `POST`   | `/api/blog/v1/posts`               | logged in           | Create a post                                 |
| `GET`    | `/api/blog/v1/posts/<id>`          | everyone            | One post (a draft: only for its author)       |
| `PATCH`  | `/api/blog/v1/posts/<id>`          | the author          | Change a post                                 |
| `DELETE` | `/api/blog/v1/posts/<id>`          | the author or staff | Delete a post                                 |
| `GET`    | `/api/blog/v1/posts/<id>/comments` | everyone            | Comments of a published post                  |
| `POST`   | `/api/blog/v1/posts/<id>/comments` | logged in           | Add a comment                                 |

### How to get a token

1. `POST /api/auths/v1/users/login` with the email and the password. Any active user from `seed` works, the password is `seedpass123`:

```json
{
    "email": "<email of a seed user>",
    "password": "seedpass123"
}
```

2. The tokens are in the **response headers**: `X-Access-Token` and `X-Refresh-Token`.
3. Send the access token in every request: `Authorization: Bearer <access token>`.
4. The access token lives 15 minutes. To get a new one, send `{"refresh": "<refresh token>"}` to `POST /api/auths/v1/token/refresh`. The new access token is in the `X-Access-Token` header.

Postman collection: `docs/blog-api.postman_collection.json`. Run **Login** first: it saves the tokens, and the other requests use them.

## Redis and Celery

Redis is the cache for categories and tags and the queue for Celery.

Start Redis:

```bash
# macOS
brew install redis
brew services start redis

# or Docker
docker run -d --name blog-redis -p 6379:6379 redis:7
```

Check: `redis-cli ping` → `PONG`.

Add to `settings/.env`:

```
BLOG_REDIS_URL=redis://localhost:6379/0
```

Start the Celery worker in a second terminal:

```bash
celery -A settings worker --loglevel=info
```

When someone comments on a post, the worker prints an email to the author of the post in its terminal (emails are not really sent).