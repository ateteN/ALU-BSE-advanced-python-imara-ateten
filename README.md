# Imara Financial Services MVP API

A Django REST API for merchant onboarding and financing requests, built as the first
runnable slice of the Imara Financial Services platform.



## Requirements

- Python 3.11+
- pip



## Local Setup

### 1. Clone the repository

```bash
git clone <your-repo-url>
cd advanced-python-imara-<your-github-username>
```

### 2. Create and activate a virtual environment

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS/Linux
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Create a `.env` file in the project root

```env
SECRET_KEY=your-secret-key-here
DEBUG=True
```

### 5. Run migrations

```bash
python manage.py migrate --noinput
```

### 6. Start the development server

```bash
python manage.py runserver
```

The API will be available at `http://127.0.0.1:8000`.

---

## Async Worker

Background alerts are handled by Celery. In the latest MVP, the broker is configured to use an in-memory backend (`CELERY_TASK_ALWAYS_EAGER = True`), so tasks are executed synchronously within the same process.

To run a real Celery worker (when Redis is available):

```bash
celery -A imara worker --loglevel=info
```

Set these in the .env to point at a Redis instance:

```env
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
```

---

## Endpoints

### Health
GET /api/health/

Response `200`:
```json
{"status": "ok", "service": "Imara Financial Services"}
```

---

### Merchants

**Register a merchant**
POST /api/merchants/
Body:
```json
{
    "name": "Imena Grocers",
    "registration_number": "IMARA-M-001",
    "contact_email": "ops@imenagrocers.test"
}
```
Response `201`:
```json
{"id": 1, "name": "Imena Grocers", ...}
```

---

**Get merchant profile**
GET /api/merchants/<id>/
Response `200`:
```json
{"id": 1, "name": "Imena Grocers", ...}
```

---

### Financing Requests

**Submit a financing request**
POST /api/financing/requests/
Body:
```json
{
    "merchant": 1,
    "amount": "1200.00",
    "currency": "RWF",
    "term_days": 30,
    "purpose": "Inventory restock"
}
```
Response `201`:
```json
{"id": 1, "merchant": 1, "amount": "1200.00", "status": "pending", ...}
```

---

**List financing requests (lender view)**
GET /api/financing/requests/
Response `200` — paginated, 20 records per page:
```json
{
    "count": 1,
    "next": null,
    "previous": null,
    "results": [...]
}
```

Use `?page=2` for subsequent pages.

---

## Performance Decision

The MVP performance feature was decided to be pagination rather than caching. The lender-facing
I have a list of requests for financing and want it paginated with 20 requests per page, using DRF's pagination. `PageNumberPagination`. This sets limits to the size of the responses despite growth of the data sets, The most critical constraint in users' experience with low-speed mobile broadband data feeds.

For the full decision record, look at ADR.md.

---

## API Schema

There is a full OpenAPI 3.0 schema in `schema.yml` in the project root.
