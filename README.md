# IMARA Financial Services Formative 2

This repository extends the formative 1 MVP with authentication, role-based access control, audot logging, and provacy-aware serialization under the f2/compliance-retrofit branch

## What changed 

|Area           | F1                  | F2                                      |
|---------------|---------------------|-----------------------------------------|
|Authentication | None                | JWT for API, session for admin          |
|Authrotization | None                | RBAC with 4 roles                       |
|Audit Logging  | None                | AuditLog model on every sensitive action|
|User Model     | Default Django User | Custom User with role field             |
|Privacy        | All fields exposed  | Role-aware serialization                |

## Roles

|Role              | Can Do                                                   | 
|------------------|----------------------------------------------------------|
|`merchant`        | Register, create financing requests, and view own profile| 
|`lender_partner`  | List and read all financing requests                     | 
|`compliance_admin`| Full read access + audit log visibility                  | 
|`field_agent`     | Create merchants and financing requests                  | 

## Requirements

- Python 3.11+
- pip

## Local Setup

### 1. Clone and activate

```bash
git clone 
cd advanced-python-imara-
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

```env
SECRET_KEY=your-secret-key-here
DEBUG=True
```

### 4. Run migrations

```bash
python manage.py migrate --noinput
```

### 5. Start the server

```bash
python manage.py runserver
```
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
Authorization: Bearer <access_token>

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

### Health

```bash 
GET /api/health/
```

### Merchants

```bash
POST /api/merchants/              # merchant, field_staff only
GET  /api/merchants/<id>/        # authenticated users
```
### Financing Requests

```bash
POST /api/financing/requests/     # merchant, field_staff only
GET  /api/financing/requests/     # lender_partner, compliance_admin only
```

### Audit Logs
```bash
GET /api/auth/audit-logs/         # compliance_admin only
```

---

## Async Worker

Background alerts use Celery. In development the memory broker is used and
tasks run eagerly without a separate worker process.

To run a real Celery worker with Redis:

```bash
celery -A imara worker --loglevel=info
```

---

## Running Tests

```bash
python manage.py test
```

---

## Branches

| Branch                   | Purpose                                          |
|--------------------------|--------------------------------------------------|
| `f1/mvp`                 | Formative 1 — core API, async alerts, pagination |
| `f2/compliance-retrofit` | Formative 2 — auth, RBAC, audit logging          |