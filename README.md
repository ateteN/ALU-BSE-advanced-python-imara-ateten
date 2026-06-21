# IMARA Financial Services

IMARA Financial Services is a Django REST API developed across three project phases:
- **Formative 1 (MVP):** Core API functionality and financing workflows
- **Formative 2 (Compliance Retrofit):** Authentication, role-based access control, audit logging, and privacy controls
- **Summative (Release Hardening):** Security fixes, expanded testing, deployment support, and production readiness improvements

This branch contains the final summative release.
## What changed

| Area | F1 | F2 | Summative |
|---|---|---|---|
| Authentication | None | JWT for API, session for admin | Unchanged + login rate limiting |
| Authorization | None | RBAC with 4 roles | 5 bugs found in enforcement, 4 fixed (see `BUG_REPORT.md`) |
| Audit Logging | None | `AuditLog` model on every sensitive action | Fixed: anonymous writes are now logged too (were silently skipped) |
| User Model | Default Django User | Custom User with role field | Unchanged |
| Privacy | All fields exposed | Role-aware serialization | Fixed: merchant detail endpoint was leaking contact emails (IDOR) |
| Tests | None | None | 51 tests, 97% coverage |
| Deployment | `runserver` only | `runserver` only | Docker + docker-compose, see `DEPLOYMENT.md` |

See `BUG_REPORT.md` for full detail on every bug found and fixed in the
Summative pass, and `DEPLOYMENT.md` for deployment/runtime instructions.

## Roles

| Role | Can do |
|---|---|
| `merchant` | Register, create financing requests, view own profile |
| `lender_partner` | view financing requests |
| `compliance_admin` | Full read access and audit log access |
| `field_staff` | Create merchants and financing requests |

## Requirements

- Python 3.11+
- pip
- Docker + Docker Compose (optional, for containerized deployment — see `DEPLOYMENT.md`)

## Local Setup

### 1. Clone and activate

```bash
git clone <repo-url>
cd advanced-python-imara-<username>
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS/Linux
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Create a `.env` file in the project root

See `.env.example` for the full list of variables. Minimum to get started locally:

```env
SECRET_KEY=your-secret-key-here
DEBUG=True
```

### 4. Run migrations

```bash
python manage.py migrate --noinput
```

### 5. Run the tests

```bash
python manage.py test
# OR
python -m pytest -q
```

### 6. Start the server

```bash
python manage.py runserver
```

For Docker-based setup and full deployment/runtime details, see `DEPLOYMENT.md`.

---

## Authentication

### Register a user

`POST /api/auth/register/`

```json
{
    "username": "merchant_one",
    "email": "merchant1@imara.test",
    "password": "testpass123",
    "role": "merchant"
}
```

### Get a token

`POST /api/auth/token/`
```json
{
"username": "merchant_one",
"password": "testpass123"
}
```

Returns `access` and `refresh` tokens. Use the access token in all subsequent requests:
`Authorization: Bearer <access_token>`

Rate-limited to 5 requests/minute per caller (added in the Summative pass — see `DEPLOYMENT.md`).

### Refresh a token

`POST /api/auth/token/refresh/`
```json
{
"refresh": "<refresh_token>"
}
```

### View current user

`GET /api/auth/me/`

**Authorization**: Bearer <access_token>

---

## API Endpoints

### Health & Readiness

```bash
GET /api/health/    
GET /api/ready/      
```

### Merchants

```bash
POST /api/merchants/
GET  /api/merchants/<id>/
```

### Financing Requests

```bash
POST /api/financing/requests/   # any caller 
GET  /api/financing/requests/   # lender_partner, compliance_admin, staff only
```

### Audit Logs
```bash
GET /api/auth/audit-logs/         # compliance_admin only
```

---

## Async Worker

Background alerts use Celer (see `.env.example` for `CELERY_BROKER_URL` / `CELERY_RESULT_BACKEND`). Set `CELERY_TASK_ALWAYS_EAGER=True` to run tasks synchronously in-process without a separate worker.

To run a real Celery worker:

```bash
celery -A imara worker --loglevel=info
```

In Docker, the `worker` service in `docker-compose.yml` runs this
automatically — see `DEPLOYMENT.md`.

---

## Running Tests

```bash
python manage.py test
```

or, using the same command the autograder runs:

```bash
python -m pytest -q
```

51 tests, 97% line coverage on `accounts`, `merchants`, `financing`. Every
bug in `BUG_REPORT.md` has a dedicated regression test.

---

## Branches

| Branch | Purpose |
|---|---|
| `f1/mvp` | Formative 1: core API, async alerts, pagination |
| `f2/compliance-retrofit` | Formative 2: auth, RBAC, audit logging |
| `summative/release-hardening` | Summative: bug fixes, test coverage, deployment readiness |