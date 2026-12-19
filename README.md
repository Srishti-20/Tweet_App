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