# Blog API

REST API for a blog made with Django and Django REST Framework.

## Features
- Custom User model with email login
- JWT auth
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

All 50 ORM queries are in apps/blog/queries.py.

Run all queries (except 40-44, they change the data):
python manage.py queriesRun one query:
python manage.py queries —number 33Show the SQL too:
python manage.py queries —number 6 —sqlExample output:
#29 posts_stats — 1 SQL query
  total: 100
  published: 85
  drafts: 15
  first_post_at: 2025-11-16 18:01:04.934403+00:00
  last_post_at: 2026-11-12 02:10:08.934403+00:00
  (5 rows)

#33 top_authors — 1 SQL query
  brian.leonard@blog.kz {‘published_count’: 10}
  ronald.beltran@mail.com {‘published_count’: 7}
  joseph.berry@mail.com {‘published_count’: 6}
  nathaniel.phillips@mail.com {‘published_count’: 6}
  anne.wells@mail.com {‘published_count’: 5}
  (5 rows)