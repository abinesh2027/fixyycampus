-- Preserve campus complaint and resolution history when a student deletes their account.
alter table public.complaints alter column user_id drop not null;
alter table public.complaints drop constraint if exists complaints_user_id_fkey;
alter table public.complaints add constraint complaints_user_id_fkey
  foreign key (user_id) references public.profiles(id) on delete set null;

-- Keep staff activity history, while clearing the deleted profile reference.
alter table public.complaint_updates alter column updated_by drop not null;
alter table public.complaint_updates drop constraint if exists complaint_updates_updated_by_fkey;
alter table public.complaint_updates add constraint complaint_updates_updated_by_fkey
  foreign key (updated_by) references public.profiles(id) on delete set null;
