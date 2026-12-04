# Testing

Backend unit checks live in `backend/tests`; run with `cd backend && pytest`. They cover schema validation and AI output validation. Frontend Playwright smoke coverage lives in `frontend/e2e`; run `cd frontend && npm run test:e2e` after installing the Playwright browser. Database RLS and Supabase integration tests require a disposable configured Supabase project and are not run against production credentials.

Before a live release, exercise role permissions and RLS in a test project with student, staff, and admin accounts; verify image bucket access; run complaint, notification, and history workflows; test provider failure and rate limiting; verify migration rollback strategy.
