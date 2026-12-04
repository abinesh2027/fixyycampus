insert into public.departments(name,description) values
('Electrical','Campus wiring, lighting, power and electrical fixtures.'),
('IT Support','Campus network, classroom technology and computing services.'),
('Plumbing','Water supply, drainage, taps and washroom fixtures.'),
('Housekeeping','Cleaning, waste management and pest concerns.'),
('Civil Maintenance','Buildings, doors, windows, furniture and structural upkeep.')
on conflict(name) do update set description=excluded.description,active=true;
-- Promote trusted staff/admin accounts explicitly after registration:
-- update public.profiles set role='admin' where email='admin@your-campus.edu';
-- update public.profiles set role='staff', department_id=(select id from public.departments where name='Electrical') where email='staff@your-campus.edu';
