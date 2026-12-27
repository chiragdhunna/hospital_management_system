# Hospital Management System

The backend of a hospital management system, built with FastAPI. It is a practice project, structured like a real service.

It covers patient registration, doctors and departments, appointments, admissions and discharge, medical records, prescriptions, billing and payments, with staff logins and role-based access.

## Tech stack

- FastAPI and Uvicorn
- Pydantic for validation
- SQLAlchemy 2 and Alembic migrations
- PostgreSQL, or SQLite for local development
- JWT access tokens and Argon2 password hashing
- pytest

## Getting started

You need Python 3.12 or newer.

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # Linux and macOS
pip install -r requirements-dev.txt
```

Copy `.env.example` to `.env` and set `SECRET_KEY`. This prints a suitable value:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Create the tables and the first admin, then start the server:

```bash
alembic upgrade head
python -m app.create_admin
uvicorn main:app --reload
```

Open http://127.0.0.1:8000/docs, select **Authorize** and sign in with the admin's email and password. Further accounts are created with `POST /auth/register`.

### Settings

| Variable | Default | Purpose |
|---|---|---|
| `SECRET_KEY` | none, required | Signs access tokens; at least 32 characters |
| `DATABASE_URL` | `sqlite:///./hospital.db` | For PostgreSQL: `postgresql+psycopg://user:password@host:5432/hospital` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | How long a login lasts |
| `HOSPITAL_TIMEZONE` | `UTC` | Time zone of the doctors' weekly availability, such as `Asia/Kolkata` |

Use PostgreSQL for anything beyond local development. The row locks that stop two simultaneous requests from booking the same slot or overpaying a bill have no effect on SQLite.

### Tests

```bash
pytest
```

Tests use an in-memory SQLite database. To run them on PostgreSQL, including the concurrency test, point `TEST_DATABASE_URL` at an **empty** database. The tests drop its tables.

## Project structure

```text
app/
  main.py          Application, routers and error handlers
  create_admin.py  Command that creates an admin account
  core/            Settings, security and errors
  db/              Engine, session and column types
  models/          Database tables
  schemas/         Request and response bodies
  crud/            Database queries
  services/        Business rules
  api/             Route handlers and permissions
  tests/           Automated tests
alembic/           Database migrations
```

## API

Every endpoint except `POST /auth/login` and `GET /` needs an access token.

| Module | Endpoints |
|---|---|
| Authentication | `POST /auth/register`, `POST /auth/login`, `GET /auth/me`, `POST /auth/logout` |
| Patients | `POST` and `GET /patients`; `GET`, `PUT` and `DELETE /patients/{patient_id}` |
| Doctors | `POST` and `GET /doctors`; `GET`, `PUT` and `DELETE /doctors/{doctor_id}` |
| Departments | `POST` and `GET /departments`; `GET`, `PUT` and `DELETE /departments/{department_id}` |
| Appointments | `POST` and `GET /appointments`; `GET`, `PUT` and `DELETE /appointments/{appointment_id}` |
| Admissions | `POST` and `GET /admissions`; `GET` and `PUT /admissions/{admission_id}`; `POST /admissions/{admission_id}/discharge` |
| Medical records | `POST` and `GET /medical-records`; `GET`, `PUT` and `DELETE /medical-records/{record_id}` |
| Prescriptions | `POST` and `GET /prescriptions`; `GET`, `PUT` and `DELETE /prescriptions/{prescription_id}` |
| Billing | `POST` and `GET /bills`; `GET` and `PUT /bills/{bill_id}`; `POST /bills/{bill_id}/payment` |

- Lists return `items`, `total`, `limit` and `offset`, and accept filters shown in `/docs`.
- `PUT` changes only the fields you send.
- Dates with a time must include an offset, such as `2027-01-15T10:30:00+05:30`.
- Amounts are returned as strings, such as `"560.00"`, so they stay exact.

### Who can do what

| | Admin | Doctor | Nurse | Receptionist |
|---|---|---|---|---|
| Create staff accounts | Yes | | | |
| Manage departments and doctors | Yes | View | View | View |
| Register and edit patients | Yes | View | Yes | Yes |
| Deactivate patients | Yes | | | |
| Appointments | Yes | Own | Yes | Yes |
| Admit and move patients | Yes | Own | Yes | Yes |
| Discharge patients | Yes | Own | | |
| Medical records | Yes | View all, write own | View | |
| Delete medical records | Yes | | | |
| Prescriptions | Yes | View all, write own | View | |
| Bills and payments | Yes | | | Yes |

"Own" limits changes; doctors can view all appointments and admissions. A doctor's account must be linked to their doctor profile through `user_id` before they can change anything.

### Rules worth knowing

- **Appointments:** a doctor or patient cannot have two at once, and a booking must fit the doctor's weekly availability if any is set. Completed, cancelled and missed are final. Deleting an appointment cancels it.
- **Admissions:** one open admission per patient and one patient per bed, enforced by the database.
- **Patients and doctors:** deleting deactivates them so their history survives. It is refused while they have upcoming appointments or an open admission.
- **Bills:** totals and payment status are calculated. Overpaying is refused, and once a payment is recorded only the notes can change.

## Not included

There is no endpoint yet to change a password or deactivate a staff account, no rate limit on logins, no refunds, and no audit log of who viewed or changed a record. Add these, and serve the API over HTTPS, before using it with real patient data.
