# Tweet_App
📸 Tweet App - A sleek social platform built with Django! Create an account to share your thoughts and moments through photos and captions. Connect with others in a lightweight, interactive experience for sharing and discovering photos alongside one-liner tweets.

## Features:

- User-friendly account creation
- Effortless photo uploads
- Engaging social interactions

#### Join the conversation today! #Django #WebApp #PhotoSharing

## Backend Architecture

Tweet_App is a modular Django application built with Python 3.12 and Django 5.2 LTS.

### Settings Configuration

The application separates shared, development and production settings:

| Module | Responsibility |
|---|---|
| `settings/base.py` | Shared application configuration |
| `settings/development.py` | Local development configuration and `.env` loading |
| `settings/production.py` | Production configuration and security enforcement |

### Environment Variables

| Variable | Description |
|---|---|
| `SECRET_KEY` | Required Django cryptographic signing key |
| `DEBUG` | Controls debugging in development; always disabled in production |
| `ALLOWED_HOSTS` | Space-separated list of permitted hostnames |
| `DATABASE_URL` | External database connection URL; currently defaults to SQLite if absent |

Use `.env.example` as a configuration template. Generate a unique secret key for your private `.env` file. Never commit credentials or secrets.

Production settings read configuration from externally supplied environment variables instead of the local `.env` file.

### Application Entry Points

- `manage.py` — Development server and management commands.
- `wsgi.py` — Production WSGI application.
- `asgi.py` — Production ASGI application.

### Testing

Run the Django automated test suite from the directory containing `manage.py` using `python manage.py test`.

## Database and Docker

Tweet_App uses PostgreSQL 17 as its primary relational database.

The local PostgreSQL instance runs in a Docker container,
with a named volume for persistent data storage.

### Start PostgreSQL

```bash
docker compose up -d db
```

### Configure the database

Copy `.env.example` to `.env` and configure your own
secret key and PostgreSQL password.

Set DATABASE_URL using the following format:

postgresql://USERNAME:PASSWORD@127.0.0.1:5432/DATABASE_NAME

Never commit actual credentials to source control.

### Initialize the database

```bash
cd TweetHQ
python manage.py migrate
python manage.py createsuperuser
```

### Run automated tests

```bash
python manage.py test
```

### Stop PostgreSQL

```bash
docker compose down
```

Database records persist across container recreation.
Do not use `docker compose down -v` unless you intend
to delete the database volume.

### Database configuration

- Development: PostgreSQL with an optional SQLite fallback.
- Production: PostgreSQL is mandatory.
- Future cloud deployment: Amazon RDS for PostgreSQL.

## Run Tweet_App with Docker

### Prerequisites

- Docker
- Docker Compose

### Configure environment variables

Copy `.env.example` to `.env` and configure your
Django secret key and PostgreSQL password.

### Build and start the application

```bash
PYTHON_VERSION="$(cat .python-version)" docker compose up --build -d
```

### Apply database migrations

```bash
docker compose exec web python manage.py migrate
```

### Create an administrator account (first-time setup)

```bash
docker compose exec web python manage.py createsuperuser
```

Open http://127.0.0.1:8000/ in your browser.

### Run automated tests

```bash
docker compose exec web python manage.py test
```

### View application logs

```bash
docker compose logs -f web
```

### Stop the application

```bash
docker compose down
```

Database records are preserved in a named Docker volume.
Uploaded images are preserved through a local bind mount.

### Container Architecture

- Django: Python 3.12 and Django 5.2 LTS
- PostgreSQL: PostgreSQL 17
- Production server: Gunicorn with threaded workers
- Static file management: WhiteNoise
- Networking: Internal Docker Compose network
- Database readiness: PostgreSQL health checks

The same Django image supports different environments:
Docker Compose overrides the default Gunicorn command
with Django's development server for local development.

### Search Performance Evaluation

- Benchmarked PostgreSQL search with 50,000 synthetic tweets
  and 100 users.
- Evaluated GIN trigram indexing, UNION ALL, bounded UNION
  ALL, and adaptive hybrid queries.
- Verified result correctness across different search workloads.
- Retained the original ORM search because alternative strategies
  introduced performance regressions for certain workloads.
- Experimental indexes remain isolated in the benchmark database.


### Media Management

- Image upload size limited to 5 MiB.
- JPEG, PNG and WebP content and extension validation.
- Maximum image dimension of 4096 pixels.
- Maximum image resolution of 16 million pixels.
- Transaction-aware image cleanup on tweet deletion.
- Automatic cleanup of replaced or removed images through the service layer.
- Protection against deletion of shared image files.
- Orphaned media detection with dry-run support.
- 24-hour grace period for recently uploaded files.

#### Media Maintenance Commands

Detect orphaned images:

```bash
docker compose run --rm web python manage.py cleanup_orphaned_media
```

Delete eligible orphaned images after backing up media and stopping application writes:

```bash
docker compose run --rm web python manage.py cleanup_orphaned_media --delete
```
### Logging and Observability

- Structured JSON logging with UTC timestamps.
- Transaction-aware tweet lifecycle event logging.
- Request correlation IDs using Python ContextVar.
- X-Request-ID HTTP response headers.
- Request latency monitoring using perf_counter.
- Configurable slow-request threshold of 500 ms.
- Centralized Django exception logging.
- Structured exception types and stack frames.
- Protection against exposing raw exception messages
  in structured error logs.
- Docker-compatible standard output logging.


## REST API

The backend uses Django REST Framework 3.18.3 with versioned
API endpoints, preparing the application for a React and
TypeScript frontend.

### Tweet Endpoints

| Method | Endpoint | Permission | Success Status |
|--------|----------|------------|----------------|
| GET | /api/v1/tweets/ | Public | 200 |
| GET | /api/v1/tweets/{id}/ | Public | 200 |
| POST | /api/v1/tweets/ | Authenticated | 201 |
| PATCH | /api/v1/tweets/{id}/ | Owner only | 200 |
| DELETE | /api/v1/tweets/{id}/ | Owner only | 204 |

### API Features

- Separate API package and read/write serializers.
- Versioned and namespaced URL routing.
- Session authentication with CSRF protection.
- Object-level ownership authorization.
- Paginated tweet listing with 20 tweets per page.
- Optimized database queries and deterministic ordering.
- Partial tweet updates using PATCH.
- Multipart image uploads with content and size validation.
- Transaction-aware image replacement and deletion.
- Database row locking for service-layer updates and deletions.
- Structured logging and request correlation IDs.
- Reusable business logic through the service layer.

### API Usage

Base URL:

http://127.0.0.1:8000/api/v1/

Retrieve public tweets:

```bash
curl -H "Accept: application/json" \
  http://127.0.0.1:8000/api/v1/tweets/
```

Retrieve the second page:

```bash
curl -H "Accept: application/json" \
  "http://127.0.0.1:8000/api/v1/tweets/?page=2"
```

Authenticated write operations require a valid Django session
and CSRF token.

### Automated Testing

The application currently has 180 passing automated tests,
covering models, services, queries, authentication, permissions,
REST APIs, pagination, image management and structured logging.

Run the complete test suite:

```bash
docker compose run --rm web python manage.py test
```
### Authentication and Account Management APIs

| Method | Endpoint | Access |
|--------|----------|--------|
| GET | /api/v1/auth/csrf/ | Public |
| POST | /api/v1/auth/login/ | Public |
| POST | /api/v1/auth/logout/ | Authenticated |
| POST | /api/v1/auth/register/ | Guest only |
| GET | /api/v1/auth/me/ | Authenticated |
| PATCH | /api/v1/auth/username/ | Authenticated |
| POST | /api/v1/auth/password/ | Authenticated |

### Authentication and Security Features

- Database-backed session authentication.
- Explicit CSRF protection for login and registration.
- CSRF secret rotation upon authentication.
- Server-side session invalidation upon logout.
- Secure password hashing and password validation.
- Authenticated account details and username updates.
- Password change with current-session preservation.
- Session key rotation and invalidation of other authenticated sessions.
- Generic invalid-credentials responses.
- Cache protection for account and authentication responses.