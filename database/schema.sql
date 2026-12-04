-- Apply in Supabase SQL editor. Includes pgvector similarity support.
create extension if not exists pgcrypto;
create extension if not exists vector;

create type public.user_role as enum ('student','admin','staff');
create type public.complaint_priority as enum ('Low','Medium','High');
create type public.complaint_status as enum ('Submitted','Assigned','In Progress','Resolved');
create type public.complaint_category as enum ('Electrical','IT Support','Plumbing','Housekeeping','Civil Maintenance','Other');

create table public.departments (
 id uuid primary key default gen_random_uuid(), name text not null unique check (char_length(name) between 2 and 80),
 description text not null default '', active boolean not null default true, created_at timestamptz not null default now()
);
create table public.profiles (
 id uuid primary key references auth.users(id) on delete cascade, full_name text not null check (char_length(full_name) between 2 and 100),
 email text not null unique, role public.user_role not null default 'student', department_id uuid references public.departments(id) on delete set null,
 created_at timestamptz not null default now()
);
create table public.campus_points (id uuid primary key default gen_random_uuid(), name text not null unique check(char_length(name) between 2 and 100), location text not null check(char_length(location) between 2 and 200), active boolean not null default true, created_at timestamptz not null default now());
create table public.complaints (
 id uuid primary key default gen_random_uuid(), ticket_number text not null unique, user_id uuid not null references public.profiles(id),
 title text not null check(char_length(title) between 3 and 120), description text not null check(char_length(description) between 8 and 3000),
 category public.complaint_category not null default 'Other', priority public.complaint_priority not null default 'Medium',
 status public.complaint_status not null default 'Submitted', department_id uuid references public.departments(id) on delete set null,
 assigned_worker_id uuid references public.profiles(id) on delete set null, expected_completion_at timestamptz,
 location text not null check(char_length(location) between 2 and 200), image_url text, ai_summary text,
 is_anonymous boolean not null default false, resolution_verified boolean not null default false,
 duplicate_of uuid references public.complaints(id) on delete set null, campus_point_id uuid references public.campus_points(id) on delete set null,
 embedding vector(1536), created_at timestamptz not null default now(), updated_at timestamptz not null default now()
);
create index complaints_user_idx on public.complaints(user_id, created_at desc);
create index complaints_department_idx on public.complaints(department_id, status, created_at desc);
create index complaints_assigned_worker_idx on public.complaints(assigned_worker_id, expected_completion_at) where assigned_worker_id is not null;
create index complaints_status_idx on public.complaints(status, priority);
create index complaints_duplicate_of_idx on public.complaints(duplicate_of) where duplicate_of is not null;
create index complaints_embedding_idx on public.complaints using hnsw (embedding vector_cosine_ops);
create table public.ai_analysis (
 id uuid primary key default gen_random_uuid(), complaint_id uuid not null unique references public.complaints(id) on delete cascade,
 category public.complaint_category not null, priority public.complaint_priority not null, confidence numeric(4,3) not null check(confidence between 0 and 1),
 summary text not null, department text not null, recommended_action text not null, needs_human_review boolean not null default false,
 duplicate_candidates jsonb not null default '[]'::jsonb, model_name text not null, created_at timestamptz not null default now()
);
create table public.complaint_updates (
 id uuid primary key default gen_random_uuid(), complaint_id uuid not null references public.complaints(id) on delete cascade,
 updated_by uuid not null references public.profiles(id), old_status public.complaint_status, new_status public.complaint_status,
 comment text not null default '', proof_image_url text, created_at timestamptz not null default now()
);
create index complaint_updates_history_idx on public.complaint_updates(complaint_id, created_at);
create table public.complaint_support (
 complaint_id uuid not null references public.complaints(id) on delete cascade,
 user_id uuid not null references public.profiles(id) on delete cascade,
 created_at timestamptz not null default now(),
 primary key (complaint_id,user_id)
);
create index complaint_support_issue_idx on public.complaint_support(complaint_id, created_at desc);
create table public.notifications (
 id uuid primary key default gen_random_uuid(), user_id uuid not null references public.profiles(id) on delete cascade,
 complaint_id uuid references public.complaints(id) on delete set null, message text not null check(char_length(message) between 1 and 1000),
 is_read boolean not null default false, created_at timestamptz not null default now()
);
create index notifications_user_idx on public.notifications(user_id, is_read, created_at desc);

-- Authenticated users are always created as students. Admin promotion is a trusted SQL/admin operation.
create or replace function public.handle_new_user() returns trigger language plpgsql security definer set search_path=public as $$
begin insert into public.profiles(id,full_name,email,role) values(new.id,coalesce(new.raw_user_meta_data->>'full_name','Campus user'),new.email,'student'); return new; end $$;
create trigger on_auth_user_created after insert on auth.users for each row execute procedure public.handle_new_user();

create or replace function public.touch_updated_at() returns trigger language plpgsql as $$ begin new.updated_at=now(); return new; end $$;

create trigger complaints_updated_at before update on public.complaints for each row execute procedure public.touch_updated_at();
create or replace function public.set_complaint_expected_completion() returns trigger language plpgsql set search_path=public as $$
begin
 if new.expected_completion_at is null then
  new.expected_completion_at := coalesce(new.created_at,now()) + case new.priority::text when 'High' then interval '4 hours' when 'Medium' then interval '24 hours' else interval '72 hours' end;
 end if;
 return new;
end $$;
create trigger complaints_auto_expected_completion before insert on public.complaints for each row execute function public.set_complaint_expected_completion();


-- Optional PostgreSQL trigram duplicate helper (works without an embedding provider).
create extension if not exists pg_trgm;
create or replace function public.find_similar_complaints(query_text text, match_count int default 5)
returns table(id uuid,ticket_number text,title text,similarity real) language sql stable security invoker set search_path=public as $$
 select c.id,c.ticket_number,c.title,similarity(c.title||' '||c.description,query_text) as similarity
 from public.complaints c where c.status <> 'Resolved' and similarity(c.title||' '||c.description,query_text)>0.12
 order by similarity desc limit greatest(1,least(match_count,10)); $$;
