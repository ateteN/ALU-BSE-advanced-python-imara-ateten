# Deployment Notes – Imara Financial Services

This document explains how to run the application and summarizes the deployment and operational improvements completed during the release hardening phase. See `BUG_REPORT.md` for security fixes and `README.md` for general project information.

---

## Running with Docker (Recommended)

The easiest way to run the complete system is with Docker.

```bash
cp .env.example .env
# Edit .env and set SECRET_KEY and POSTGRES_PASSWORD
docker compose up --build
```

This starts:

* **PostgreSQL** database
* **Django REST API**
* **Celery worker** for background tasks

Once running:

* Health check: `http://localhost:8000/api/health/`
* Readiness check: `http://localhost:8000/api/ready/`

To stop the application:

```bash
docker compose down
```

---

## Running Locally

If Docker is not available, the application can be run locally:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env

python manage.py migrate
python manage.py test
python manage.py runserver
```

By default, local development uses SQLite unless a PostgreSQL database is configured through `DATABASE_URL`.

---

## Environment Configuration

The application uses environment variables stored in `.env`.

Important variables include:

| Variable            | Purpose                           |
| ------------------- | --------------------------------- |
| `SECRET_KEY`        | Django security key               |
| `DEBUG`             | Enables/disables debug mode       |
| `ALLOWED_HOSTS`     | Allowed hostnames                 |
| `DATABASE_URL`      | Database connection               |
| `POSTGRES_PASSWORD` | PostgreSQL password (Docker only) |
| `CELERY_BROKER_URL` | Celery message broker             |
| `LOG_LEVEL`         | Logging verbosity                 |

A complete example configuration is provided in `.env.example`.

---

## Health and Readiness Endpoints

Two monitoring endpoints were added:

### `/api/health/`

Checks whether the application process is running and able to respond.

### `/api/ready/`

Checks whether the application can successfully connect to the database.

These endpoints allow deployment platforms and administrators to quickly determine whether the system is operational.

---

## Logging

Structured logging was added to improve monitoring and troubleshooting. Application activity from the accounts, merchants, financing, and request-handling modules is written to the console and can be viewed using:

```bash
docker compose logs -f web
```

or

```bash
docker compose logs -f worker
```

---

## Performance Check

A simple load-testing script was added:

```bash
python scripts/load_check.py
```

The script targets the financing request endpoint and provides basic response-time statistics.

During development testing, all requests completed successfully and the application remained responsive under moderate load.

---

## Security Improvement: Login Rate Limiting

Login endpoints previously allowed unlimited authentication attempts.

A rate limit of **5 login attempts per minute** has now been applied to both login endpoints to reduce the risk of brute-force password attacks.

The implementation is covered by automated tests.

---

## Verification Completed

The following checks were performed during the release hardening phase:

* All automated tests passing (**51/51**)
* Application successfully starts using Gunicorn
* Health and readiness endpoints functioning correctly
* Database configuration verified for both SQLite and PostgreSQL
* Load-testing script executed successfully

### Outstanding Verification

* Full `docker compose up --build` validation should be completed and documented before production deployment.

---

## Deployment Readiness Summary

The release hardening phase added:

* Docker and Docker Compose support
* Health and readiness monitoring endpoints
* Structured application logging
* Login rate limiting
* Load-testing utilities
* Expanded automated test coverage (51 tests, 97% coverage)

These improvements increase the application's reliability, security, and operational readiness for partner deployment.
