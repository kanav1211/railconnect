# RailConnect API

A demo railway booking backend built with Python 3.11+, FastAPI, SQLAlchemy, and SQLite. It provides account registration and login, train search and administration, ticket booking and cancellation, and an interactive API reference.

## Author

**Kanav Agarwal** · [Kanavagarwal329@gmail.com](mailto:Kanavagarwal329@gmail.com)

## Features

- User registration with bcrypt password hashing and JWT authentication
- Admin-only train creation, updates, and deactivation
- Train search by source, destination, and journey date
- Ticket booking with a unique PNR and simulated payment status
- Booking history, PNR lookup, and cancellation
- Seat counts updated with booking and cancellation operations
- Interactive API documentation at `/docs`

## Requirements

- Python 3.11 or newer
- Windows PowerShell commands are shown below; the app can also run on other platforms with Python and a compatible shell.

## Run locally

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` before starting the API. Set a unique, randomly generated `JWT_SECRET` and a strong `ADMIN_PASSWORD`; keep this file private. For example, generate a JWT secret with:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Start the server and load configuration from `.env`:

```powershell
uvicorn app.main:app --reload --env-file .env
```

Open the interactive API reference at <http://127.0.0.1:8000/docs>. The health endpoint is <http://127.0.0.1:8000/api/health>.

## Configuration

| Variable | Purpose | Example |
|---|---|---|
| `DATABASE_URL` | SQLAlchemy connection string | `sqlite:///./railconnect.db` |
| `JWT_SECRET` | Private key used to sign access tokens | Generate a unique value locally |
| `JWT_ALGORITHM` | JWT signing algorithm | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access token lifetime | `60` |
| `ADMIN_EMAIL` | Email for the initial admin account | `admin@example.com` |
| `ADMIN_PASSWORD` | Password for the initial admin account | Set a strong private value |

The API requires `JWT_SECRET` and `ADMIN_PASSWORD` to be set at startup. The first startup creates the admin account if its email is not already in the database. The values in `.env.example` are placeholders; replace them in your private `.env` file.

## API endpoints

| Method | Endpoint | Access |
|---|---|---|
| `GET` | `/api/health` | Public |
| `POST` | `/api/auth/register` | Public |
| `POST` | `/api/auth/login` | Public |
| `POST` | `/api/auth/logout` | Authenticated |
| `POST` | `/api/auth/forgot-password` | Public |
| `POST` | `/api/auth/reset-password` | Public |
| `GET` | `/api/users/me` | Authenticated |
| `GET` | `/api/users/me/bookings` | Authenticated |
| `POST` | `/api/admin/trains` | Admin |
| `GET` | `/api/admin/trains` | Admin |
| `PATCH` | `/api/admin/trains/{train_id}` | Admin |
| `DELETE` | `/api/admin/trains/{train_id}` | Admin |
| `GET` | `/api/trains?source=Delhi&destination=Jaipur&journey_date=2026-12-01` | Public |
| `POST` | `/api/bookings` | Authenticated |
| `GET` | `/api/bookings/{pnr}` | Booking owner or admin |
| `POST` | `/api/bookings/{pnr}/cancel` | Booking owner or admin |

For protected endpoints, use **Authorize** in Swagger UI and enter `Bearer YOUR_TOKEN`.

## Example request bodies

Register:

```json
{"name":"Test Passenger","email":"passenger@example.com","password":"StrongPass123"}
```

Login:

```json
{"email":"passenger@example.com","password":"StrongPass123"}
```

Add a train with an admin token:

```json
{"train_number":"RC1201","name":"Delhi Jaipur Express","source":"Delhi","destination":"Jaipur","departure_time":"08:00","arrival_time":"13:30","journey_date":"2026-12-01","fare":450,"total_seats":100,"coach_info":"Sleeper"}
```

Book seats with an authenticated user token:

```json
{"train_id":1,"seats":2}
```

## Project layout

```text
app/
  database.py   Database engine and session setup
  main.py       FastAPI application and endpoints
  models.py     SQLAlchemy data models
  schemas.py    Request and response validation
  security.py   Password hashing and JWT authentication
requirements.txt
```

## GitHub publishing

The repository ignore rules exclude `.env`, virtual environments, Python cache files, and local SQLite databases. Keep those files out of commits; commit `.env.example` so contributors can see which settings the app expects.

From this project folder, initialize the local repository and review the files before committing:

```powershell
git init -b main
git config user.name "Kanav Agarwal"
git config user.email "Kanavagarwal329@gmail.com"
git status --short
git add .
git status --short
git commit -m "Prepare RailConnect API for GitHub"
```

Create an empty repository on GitHub, then connect and push it:

```powershell
git remote add origin https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git
git push -u origin main
```

Choose a license before inviting reuse. No license is included in this project yet.

## Demo limitations

- Payments are simulated; this API does not process real payments.
- Password reset returns a one-time token as a development email simulation. A real deployment must send the token through a private email flow and must not return it in the API response.
- Logout asks clients to discard the stateless JWT; there is no server-side token revocation list.
- SQLite is suitable for a demo. Higher-concurrency booking needs a production database and transaction strategy.
- CORS currently allows all origins and should be restricted before deployment.
- Review [TEST_CHECKLIST.md](TEST_CHECKLIST.md) for manual verification steps.

