-- Track who owns a complaint and its target completion time.
alter table public.complaints
  add column if not exists assigned_worker_id uuid references public.profiles(id) on delete set null,
  add column if not exists expected_completion_at timestamptz;

create index if not exists complaints_assigned_worker_idx
  on public.complaints(assigned_worker_id, expected_completion_at)
  where assigned_worker_id is not null;
