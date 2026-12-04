-- Add QR complaint points, worker repair proof, reporter verification, and admin-reviewed duplicate groups.
create table if not exists public.campus_points (
  id uuid primary key default gen_random_uuid(),
  name text not null unique check (char_length(name) between 2 and 100),
  location text not null check (char_length(location) between 2 and 200),
  active boolean not null default true,
  created_at timestamptz not null default now()
);
alter table public.complaints add column if not exists campus_point_id uuid references public.campus_points(id) on delete set null;
alter table public.complaints add column if not exists resolution_verified boolean not null default false;
alter table public.complaints add column if not exists duplicate_of uuid references public.complaints(id) on delete set null;
alter table public.complaint_updates add column if not exists proof_image_url text;
create index if not exists complaints_duplicate_of_idx on public.complaints(duplicate_of) where duplicate_of is not null;
alter table public.campus_points enable row level security;
drop policy if exists "campus_points_authenticated_read" on public.campus_points;
create policy "campus_points_authenticated_read" on public.campus_points for select to authenticated using (active or public.current_role()='admin');
drop policy if exists "campus_points_admin_manage" on public.campus_points;
create policy "campus_points_admin_manage" on public.campus_points for all to authenticated using (public.current_role()='admin') with check (public.current_role()='admin');
grant select on public.campus_points to authenticated;
grant select, insert, update, delete on public.campus_points to service_role;

