# API reference

Interactive OpenAPI documentation is exposed at `/docs`; all listed paths are rooted at `/api`.

| Method | Path | Access | Purpose |
|---|---|---|---|
| POST | `/auth/register` | Public | Create student account |
| POST | `/auth/login` | Public | Supabase email/password login |
| GET | `/auth/me` | Signed in | Return server-verified profile |
| POST | `/complaints` | Student/staff | Create report (multipart: title, description, location, optional campus_point_id, optional image) |
| GET | `/complaints` | Signed in | List visible reports by role |
| GET | `/complaints/{id}` | Signed in | Read one visible report |
| PATCH | `/complaints/{id}/status` | Staff/admin | Update state and maintenance note; use proof route to resolve |
| POST | `/complaints/{id}/resolution` | Assigned staff/admin | Resolve report with a reason and required after-repair photo |
| POST | `/complaints/{id}/verify-resolution` | Report owner | Confirm repair or reopen with a note |
| GET | `/complaints/{id}/history` | Signed in | Visible report activity |
| GET | `/campus-points` | Signed in | List active QR report locations |
| GET/POST/PATCH | `/admin/campus-points` | Admin | Manage printable QR report locations |
| GET | `/admin/duplicates` | Admin | Review AI duplicate suggestions |
| POST | `/admin/complaints/{id}/duplicate-cluster` | Admin | Group confirmed duplicate reports |
| POST | `/ai/analyze` | Signed in | Analyze description |
| POST | `/ai/image-analyze` | Signed in | Analyze multipart image and optional description |
| POST | `/ai/voice-transcribe` | Signed in | Transcribe multipart audio (OpenAI key required) |
| GET | `/notifications` | Signed in | Current user's notifications |
| PATCH | `/notifications/{id}/read` | Owner | Update read state |
| GET | `/admin/analytics` | Signed in | Role-scoped database aggregates |
| GET | `/departments` | Signed in | Active departments |
| GET | `/health` | Public | Service/configuration health |

Errors use FastAPI's JSON `detail` response. Authentication failures use 401; authorization failures 403; invalid input 422; missing resources 404; missing integration configuration 503; upstream AI failures 502; rate limit 429.
