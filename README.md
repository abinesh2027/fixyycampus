# FixyyCampus

FixyyCampus is a campus maintenance reporting and triage application. Students submit a written report, optional image, or browser voice input; a server-side AI provider classifies and summarizes it, then the backend routes it to an active department and records a reviewable history. Staff and admins update progress; the AI cannot resolve a report.

## Run locally

### 1. Supabase

Create a Supabase project. Run `database/schema.sql`, then `database/policies.sql`, then `database/seed.sql` in the SQL editor. For an existing deployment, run the additive SQL migrations in `database/migrations/` once, in date order. Create a **private** Storage bucket named `complaint-images`. Add a trigger/storage policy suitable for your deployment; uploads are performed server-side. No SMTP setup is needed for worker accounts: admins create them directly with an email, initial password, and department. The signup trigger creates public accounts as students; trusted staff/admin roles are provisioned through the admin API or secure SQL tooling.

### 2. Backend

```sh
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Fill SUPABASE_URL, SUPABASE_ANON_KEY, SUPABASE_SERVICE_ROLE_KEY and an AI provider key.
uvicorn app.main:app --reload --port 8003
```

API docs: http://localhost:8003/docs. The Supabase service-role key is server-side only. Provide either `OPENAI_API_KEY` or `GEMINI_API_KEY` for real AI analysis; missing credentials return an explicit 503, never a fabricated result.

### 3. Frontend

```sh
cd frontend
npm install
cp .env.example .env
npm run dev
```

Visit http://localhost:5177. The local `.env.local` points to the backend on port 8003; `VITE_API_URL` can point at a deployed API. The frontend stores the access token returned by Supabase Auth and sends it as a bearer token. Voice notes use browser speech recognition when available, with a backend Gemini transcription fallback.

## Implemented

- Responsive landing, separate student, staff and admin sign-in, staff department queue/status updates/problem reporting, admin direct worker account creation, student Campus Pulse and “Affects me too” issue support, anonymous reporting, on-device drafts, QR report points, repair proof and student confirmation, staff assignment and priority-based completion estimates (High: 4h, Medium: 24h, Low: 72h), AI duplicate review, reports, history, and notifications.
- Supabase Auth integration and server-verified JWT/profile role lookup.
- Complaint create/list/detail/status/history, departments, analytics, notifications, health, AI text/image triage, transcription, Campus Pulse community impact/support, and anonymous reporting endpoints.
- Pydantic validated AI output, cautious human-review flag, deterministic category-to-department routing, high priority/admin review notifications.
- Private bucket upload flow with MIME and size checks; staff and admin assignments/status workflow.
- PostgreSQL schema, role constraints, indexes, pgvector column/index and pg_trgm duplicate suggestions, RLS policies, and seed departments.
- Rate limiting, API docs, frontend and backend test scaffolds.

## Public deployment

This app uses a static React/Vite frontend, a FastAPI backend, and Supabase for Auth and database/storage. Netlify hosts the frontend; Render hosts the API. `netlify.toml` configures the Vite build and SPA route fallback, while `render.yaml` configures the Python service.

1. Create the Supabase project, then apply `database/schema.sql`, `database/policies.sql`, `database/seed.sql`, and every migration in `database/migrations/` in date order. Keep the complaint image bucket private.
2. Create a Render Web Service from this repository using the included Blueprint. Configure the Supabase URL, anon key, service-role key, Gemini key, and the final Netlify site URL in `FRONTEND_ORIGINS`. Keep service-role and Gemini keys only in Render environment settings.
3. Import this repository into Netlify. It reads the included `netlify.toml`; set `VITE_API_URL` to the deployed Render API URL in Netlify environment variables, then deploy.
4. In Supabase Auth URL settings, add the Netlify production URL and any intended preview URLs. Keep redirect allowlists limited to domains you control.

Never commit `backend/.env`, `frontend/.env.local`, provider keys, JWTs, or service-role credentials. The `outputs/` directory contains local screenshots and is excluded from Git. A Netlify deploy does not host the API; both hosting services and Supabase must be configured for login and reports to work.

## Configuration and known limits

- Student sign-up is restricted to the college domain configured by `STUDENT_EMAIL_DOMAIN`.
- Promote the first trusted admin through secure Supabase SQL/admin tooling; admins provision worker accounts directly.
- The backend requires Supabase credentials and a Gemini key for AI triage and voice transcription. All model decisions remain reviewable by campus staff.
- Duplicate matching uses PostgreSQL trigram similarity; vector embeddings are not automatically generated. Candidate matches are suggestions and never merged automatically.
- Image URLs are signed and time-limited. For production use, ensure the API refreshes signed URLs for older reports.

## Tests

Backend: `cd backend && pytest`. Frontend build: `cd frontend && npm run build`. Browser smoke test: `cd frontend && npm run test:e2e` (Playwright browser install may be required).
