-- Auto-set an initial target completion time from AI-assigned priority.
create or replace function public.set_complaint_expected_completion()
returns trigger
language plpgsql
set search_path = public
as $$
begin
  if new.expected_completion_at is null then
    new.expected_completion_at := coalesce(new.created_at, now()) + case new.priority::text
      when 'High' then interval '4 hours'
      when 'Medium' then interval '24 hours'
      else interval '72 hours'
    end;
  end if;
  return new;
end;
$$;

drop trigger if exists complaints_auto_expected_completion on public.complaints;
create trigger complaints_auto_expected_completion
before insert on public.complaints
for each row execute function public.set_complaint_expected_completion();

update public.complaints
set expected_completion_at = created_at + case priority::text
  when 'High' then interval '4 hours'
  when 'Medium' then interval '24 hours'
  else interval '72 hours'
end
where expected_completion_at is null;
