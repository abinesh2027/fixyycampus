# Architecture

```text
React + TypeScript (Vite) ── bearer JWT ──> FastAPI
                                               ├── Supabase Auth token verification
                                               ├── Supabase Postgres (service access; RLS also protects direct clients)
                                               ├── private Supabase Storage bucket
                                               └── OpenAI or Gemini server API
```

The frontend never receives provider secrets or the service-role key. FastAPI verifies each Supabase access token and resolves the role from `profiles`; request body role claims are never used. The API scopes student and staff reads before querying. Database RLS independently scopes reads for authenticated direct clients. Privileged account roles should only be assigned by trusted campus operators.

AI responses are validated against a strict Pydantic model with an allowlisted category/priority. Department mapping is resolved against active database departments. `Other`, low-confidence outputs, and high-priority results surface for human review. AI can suggest classification and next actions but status changes require an authenticated staff/admin API call and resolution note.

Similarity currently uses `pg_trgm` against unresolved report title and description. `embedding vector(1536)` and an HNSW index are provisioned for a future configured embedding integration. Similarity is advisory; reports are never merged automatically.

## Deployment outline

- Frontend: deploy `frontend` to Vercel; set `VITE_API_URL` to the Render API origin.
- Backend: deploy `backend` to Render with `uvicorn app.main:app --host 0.0.0.0 --port $PORT`; set Supabase, AI, and CORS environment variables.
- Supabase: apply schema, policies, and seed scripts; use private storage; rotate service credentials and configure production auth email settings.
- Add monitoring/log collection and a durable rate limiter for multi-instance deployment (the included in-process limiter is per worker).
