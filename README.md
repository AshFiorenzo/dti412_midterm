# EventHub Backend

Django 5 + Django REST Framework backend for a tech conference platform.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_data         # sample categories, users, events
python manage.py runserver
```

## Highlights

- **Email login**: `accounts.User` subclasses `AbstractUser`, `USERNAME_FIELD = "email"`, `AUTH_USER_MODEL = "accounts.User"` (set before the first migration).
- **N+1 fix**: `Event.objects.active_with_details()` uses `select_related("category", "organizer")` (SQL JOIN) and `prefetch_related("attendees")`. 2 queries instead of 1 + 3N.
- **Q / F queries** in `events/queries.py`: price < 50 OR category slug `web-dev`; attendees > `max_capacity`.
- **DB index**: `db_index=True` on `start_date`, `price`, `is_active`.

## API (`/api/`)

| Method | URL | Result |
|---|---|---|
| GET | `/api/events/` | 200 list (paginated) |
| POST | `/api/events/` | 201 created / 400 invalid |
| GET | `/api/events/{id}/` | 200 / 404 |
| PUT, PATCH | `/api/events/{id}/` | 200 / 400 / 404 |
| DELETE | `/api/events/{id}/` | 204 / 404 |
| GET | `/api/categories/` | 200 |

Query params for `/api/events/`: `category=<slug>`, `min_price`, `max_price`, `starts_after`, `starts_before`, `is_active`, `search`, `ordering`, `page`.

## Tests

```bash
python manage.py test
```

Postman: import `EventHub_API_Tests.postman_collection.json`, run `seed_data`, start the server, run the collection in order.
