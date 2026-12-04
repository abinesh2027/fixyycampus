# FixyyCampus

FixyyCampus is a campus maintenance reporting and triage application. Students submit a written report, optional image, or browser voice input; a server-side AI provider classifies and summarizes it, then the backend routes it to an active department and records a reviewable history. Staff and admins update progress; the AI cannot resolve a report.

## Live demo

- **Student and public site:** [https://fixyycampus.netlify.app](https://fixyycampus.netlify.app)
- **Student sign-in:** [https://fixyycampus.netlify.app/login](https://fixyycampus.netlify.app/login)
- **Worker sign-in:** [https://fixyycampus.netlify.app/worker/login](https://fixyycampus.netlify.app/worker/login)
- **Admin sign-in:** [https://fixyycampus.netlify.app/admin/login](https://fixyycampus.netlify.app/admin/login)
- **Backend API docs:** [https://fixyycampus-api.onrender.com/docs](https://fixyycampus-api.onrender.com/docs)

The public app uses the hosted backend. Render's free service can take around 50 seconds to respond after it has been idle.

## Project abstract

Campus maintenance issues such as damaged infrastructure, water leakage, electrical faults, and network problems are often reported through informal channels. This can delay responses, make it difficult to assign work to the right team, and leave students unsure about progress. FixyyCampus is a campus complaint management platform that brings issue reporting, assignment, and tracking into one workflow. Students can submit a description, photo, or voice note and follow updates until the issue is resolved. AI helps categorize and prioritize reports, while campus administrators review and assign them to verified staff. Workers can record progress, explain delays, and provide resolution details. QR codes can prefill a report location. The platform is designed to improve coordination and transparency while keeping final decisions with campus staff.

## Proposed solution

FixyyCampus provides a shared web portal for students, administrators, and maintenance workers:

1. Students sign in with their college email and report an issue with text, an optional photo or voice note, and its campus location.
2. AI analyzes the report and suggests a category and priority. Administrators review reports and assign them to the appropriate verified worker or department.
3. Workers update the issue status, add work notes, explain delays, and record completion details or repair proof.
4. Students track the report and its updates, then confirm whether the repair solved the issue.
5. QR codes at campus locations can prefill where an issue was found. Similar reports are surfaced for staff review to help reduce duplicate work.

AI assists with triage; campus staff remain responsible for assignments and resolution decisions.

## Technologies used

- **Frontend:** React, TypeScript, Vite, HTML, and CSS.
- **Backend:** Python and FastAPI, with REST API endpoints.
- **Database and authentication:** Supabase PostgreSQL and Supabase Auth; Supabase Storage for private complaint images.
- **AI and voice:** Gemini API for report analysis and transcription fallback; browser speech recognition is used when available.
- **Hosting and source control:** Netlify for the frontend, Render for the backend, and GitHub for source control.

## Hardware requirements

- An internet-connected phone, tablet, or computer for students, workers, and administrators.
- A phone camera for scanning QR codes and optionally attaching issue photos; a microphone is useful for voice reports.
- No dedicated physical server is required. The frontend, backend, and database run on cloud services.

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

API docs are available at `/docs` on the backend. For the hosted API, open the Backend API docs link above. The Supabase service-role key is server-side only. Provide either `OPENAI_API_KEY` or `GEMINI_API_KEY` for real AI analysis; missing credentials return an explicit 503, never a fabricated result.

### 3. Frontend

```sh
cd frontend
npm install
cp .env.example .env
npm run dev
```

Open the development URL printed by Vite. The local `.env.local` can point to a backend running on port 8003; `VITE_API_URL` can also point at the hosted API. The frontend stores the access token returned by Supabase Auth and sends it as a bearer token. Voice notes use browser speech recognition when available, with a backend Gemini transcription fallback.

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
