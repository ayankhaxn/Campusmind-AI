# CampusMindAI

CampusMindAI is a role-based campus portal for students, faculty and administrators. It brings campus updates, study resources, assignments and AI-assisted answers into one responsive application.

## Stack

- Frontend: React, Vite and Lucide icons
- Backend: FastAPI, SQLAlchemy and SQLite by default
- AI: Google Gemini when `GEMINI_API_KEY` is configured

## Run locally on Windows

Start the API from the `backend` directory:

```powershell
.\venv\Scripts\Activate.ps1
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
# Add your own Gemini key and a new random JWT secret to .env.
python seed.py
uvicorn app.main:app --reload
```

Start the frontend in a second terminal:

```powershell
Set-Location ..\frontend
npm install
npm run dev
```

The frontend uses `http://127.0.0.1:8000` by default. Set `VITE_API_BASE_URL` to override it.

## Environment

Copy `backend\.env.example` to `backend\.env`. Set a new random `JWT_SECRET_KEY` there. Add `GEMINI_API_KEY` to enable Gemini-powered answers; the API can still run without it. Never commit or share the real `.env` file.

SQLite is used for local development through `DATABASE_URL`, defaulting to `sqlite:///./campusmind.db`. The seed script creates demo accounts and sample records. It uses CDGI's public program names and a short public-library summary from [CDGI's website](https://www.cdgi.edu.in/); timetable, attendance, notices, deadlines, assignments, complaints, and study notes are synthetic demo data. They are labeled as examples and must not be treated as official CDGI/RGPV information.

## Demo accounts

After running the seed script:

| Role | Email | Password |
| --- | --- | --- |
| Student | `student@campusmind.ai` | `Student@123` |
| Faculty | `faculty@campusmind.ai` | `Faculty@123` |
| Admin | `admin@campusmind.ai` | `Admin@123` |

These are local demo credentials only. Change or remove them before deployment.
The quick-login buttons are hidden unless the frontend is started with
`VITE_ENABLE_DEMO_ACCOUNTS=true`.
