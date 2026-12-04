-- Add community impact support, privacy-safe anonymous reports, and local-first report drafts.
-- Run once in the Supabase SQL Editor for existing CampusFix deployments.
alter table public.complaints
  add column if not exists is_anonymous boolean not null default false;

create table if not exists public.complaint_support (
  complaint_id uuid not null references public.complaints(id) on delete cascade,
  user_id uuid not null references public.profiles(id) on delete cascade,
  created_at timestamptz not null default now(),
  primary key (complaint_id, user_id)
);
create index if not exists complaint_support_issue_idx
  on public.complaint_support(complaint_id, created_at desc);

alter table public.complaint_support enable row level security;
drop policy if exists "support_read_own" on public.complaint_support;
create policy "support_read_own" on public.complaint_support
  for select to authenticated using (user_id = auth.uid());
drop policy if exists "service_manages_support" on public.complaint_support;
create policy "service_manages_support" on public.complaint_support
  for all to service_role using (true) with check (true);

grant select on public.complaint_support to authenticated;
grant select, insert, update, delete on public.complaint_support to service_role;
