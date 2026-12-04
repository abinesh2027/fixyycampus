alter table public.profiles enable row level security;
alter table public.departments enable row level security;
alter table public.complaints enable row level security;
alter table public.ai_analysis enable row level security;
alter table public.complaint_updates enable row level security;
alter table public.complaint_support enable row level security;
alter table public.notifications enable row level security;
alter table public.campus_points enable row level security;

create or replace function public.current_role() returns public.user_role language sql stable security definer set search_path=public as $$
 select role from public.profiles where id=auth.uid(); $$;
create or replace function public.current_department() returns uuid language sql stable security definer set search_path=public as $$
 select department_id from public.profiles where id=auth.uid(); $$;

create policy "profiles_read_self_or_admin" on public.profiles for select to authenticated using(id=auth.uid() or public.current_role()='admin');
-- Profile role and department changes are performed only by trusted server/admin tooling.
create policy "departments_authenticated_read" on public.departments for select to authenticated using(active or public.current_role()='admin');
create policy "campus_points_authenticated_read" on public.campus_points for select to authenticated using(active or public.current_role()='admin');
create policy "campus_points_admin_manage" on public.campus_points for all to authenticated using(public.current_role()='admin') with check(public.current_role()='admin');
create policy "departments_admin_manage" on public.departments for all to authenticated using(public.current_role()='admin') with check(public.current_role()='admin');
create policy "complaints_role_scoped_read" on public.complaints for select to authenticated using(public.current_role()='admin' or user_id=auth.uid() or (public.current_role()='staff' and department_id=public.current_department()));
-- Inserts and changes go through FastAPI after JWT and field-level authorization checks.
create policy "analysis_visible_with_complaint" on public.ai_analysis for select to authenticated using(exists(select 1 from public.complaints c where c.id=complaint_id));
create policy "service_writes_analysis" on public.ai_analysis for all to service_role using(true) with check(true);
create policy "history_visible_with_complaint" on public.complaint_updates for select to authenticated using(exists(select 1 from public.complaints c where c.id=complaint_id));
create policy "staff_admin_add_history" on public.complaint_updates for insert to authenticated with check(updated_by=auth.uid() and public.current_role() in ('staff','admin'));
create policy "support_read_own" on public.complaint_support for select to authenticated using(user_id=auth.uid());
create policy "service_manages_support" on public.complaint_support for all to service_role using(true) with check(true);
create policy "notifications_owner_read" on public.notifications for select to authenticated using(user_id=auth.uid() or public.current_role()='admin');
create policy "notifications_owner_update" on public.notifications for update to authenticated using(user_id=auth.uid()) with check(user_id=auth.uid());
create policy "service_writes_notifications" on public.notifications for all to service_role using(true) with check(true);

-- Supabase Data API grants are needed in addition to RLS policies.
grant usage on schema public to authenticated, service_role;
grant select on public.profiles, public.departments, public.complaints, public.ai_analysis, public.complaint_updates, public.complaint_support, public.notifications, public.campus_points to authenticated;
grant insert, update, delete on public.departments to authenticated;
grant insert on public.complaint_updates to authenticated;
grant update on public.notifications to authenticated;
grant select, insert, update, delete on public.profiles, public.departments, public.complaints, public.ai_analysis, public.complaint_updates, public.complaint_support, public.notifications, public.campus_points to service_role;
grant usage, select on all sequences in schema public to service_role;
