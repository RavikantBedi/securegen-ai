create table if not exists users(
 id uuid primary key default gen_random_uuid(), email text not null unique, password_hash text not null,
 role text not null default 'user' check(role in ('admin','user')), created_at timestamptz default now());
create table if not exists sessions(
 digest text primary key, owner uuid not null references users, expires timestamptz not null);
create index if not exists session_expiry on sessions(expires);
create table if not exists jobs(
 id uuid primary key default gen_random_uuid(), owner uuid not null references users,
 idem uuid not null, fingerprint text not null, request_id text not null,
 title text not null, description text not null, settings jsonb not null, image bytea,
 mode text not null,
 status text not null default 'queued' check(status in ('queued','processing','review','succeeded','failed','retrying')),
 stage text not null default 'queued', attempts int not null default 0 check(attempts>=0),
 tries int not null default 0, published_at timestamptz, lease timestamptz,
 created_at timestamptz not null default now(),started_at timestamptz,finished_at timestamptz,
 error text, result text, script jsonb, approved boolean not null default false,
 video bytea, fault boolean not null default false,
 unique(owner,idem),unique(owner,id), check((status in ('failed','succeeded'))=(finished_at is not null)));
-- Replace the v2 check inside the migration transaction, preserving existing jobs.
alter table jobs drop constraint if exists jobs_mode_check;
alter table jobs add constraint jobs_mode_check check(mode in ('simulation','ai','template'));
create index if not exists waiting_media on jobs(mode,created_at) where finished_at is null;
create index if not exists by_owner on jobs(owner,created_at desc);
create index if not exists outbox on jobs(status,published_at);
create table if not exists ledger(
 id bigint generated always as identity primary key, owner uuid not null references users,
 job_id uuid, kind text not null check(kind in ('grant','reserve','release','consume')),
 amount int not null check(amount>0), created_at timestamptz not null default now(),
 foreign key(owner,job_id) references jobs(owner,id),
 check((kind='grant')=(job_id is null)),check(kind='grant' or amount=1));
create unique index if not exists grant_once on ledger(owner) where kind='grant';
create unique index if not exists hold_once on ledger(job_id) where kind='reserve';
create unique index if not exists settle_once on ledger(job_id) where kind in ('consume','release');
create index if not exists ledger_owner on ledger(owner,id desc);
create or replace view balances as
 select owner, sum(case kind when 'grant' then amount else 0 end) funded,
 sum(case kind when 'reserve' then -1 when 'release' then 1 when 'grant' then amount else 0 end) available,
 sum(case kind when 'reserve' then 1 when 'release' then -1 when 'consume' then -1 else 0 end) reserved,
 sum(case kind when 'consume' then 1 else 0 end) consumed from ledger group by owner;
create table if not exists events(
 id bigint generated always as identity primary key,job_id uuid not null references jobs,
 stage text not null,attempt int not null, created_at timestamptz default now());
create index if not exists event_job on events(job_id,id);
create table if not exists security(
 id bigint generated always as identity primary key,event text not null, request_id text not null,created_at timestamptz default now());
create or replace function check_job() returns trigger language plpgsql security definer set search_path=pg_catalog,public,pg_temp as $$
begin
 if tg_op='INSERT' then
   if new.status <> 'queued' then raise exception 'Invalid initial state'; end if;
   insert into ledger(owner,kind,job_id,amount) values(new.owner,'reserve',new.id,1);
 elsif new.owner<>old.owner or new.id<>old.id then
   raise exception 'Cannot change ownership';
 elsif new.status<>old.status and new.status in ('succeeded','failed') then
   if new.status='succeeded' and new.mode <> 'simulation' and coalesce(octet_length(new.video),0)=0 then
     raise exception 'Missing video at settlement';
   end if;
   insert into ledger(owner,kind,job_id,amount)
   values(new.owner,case when new.status='succeeded' then 'consume' else 'release' end,new.id,1);
 end if;
 if tg_op='UPDATE' and new.status<>old.status and not (
 (old.status in ('queued','retrying') and new.status in ('processing','failed')) or
 (old.status='processing' and new.status in ('retrying','failed','succeeded','review')) or
 (old.status='review' and new.status in ('queued','failed'))) then
 raise exception 'Invalid transition';
 end if;
 if tg_op='INSERT' or old.stage is distinct from new.stage then
 insert into events(job_id,stage,attempt) values(new.id,new.stage,new.attempts);
 end if;
 return new;
end $$;
create or replace trigger state_guard after insert or update on jobs for each row execute function check_job();
create or replace function guard_ledger() returns trigger language plpgsql as $$
begin
 perform 1 from users where id=new.owner for update;
 if new.kind='reserve' and coalesce((select available from balances where owner=new.owner),0)<1 then
 raise exception 'Insufficient funds'; end if;
 if new.kind in ('consume','release') and not exists(
 select 1 from jobs j join ledger l on l.job_id=j.id
 where j.id=new.job_id and l.kind='reserve' and j.status=case when new.kind='consume' then 'succeeded' else 'failed' end
 ) then raise exception 'Invalid settlement'; end if;
 return new;
end $$;
create or replace trigger ledger_guard before insert on ledger for each row execute function guard_ledger();
create or replace function initial_grant() returns trigger language plpgsql security definer set search_path=pg_catalog,public,pg_temp as $$
begin
 insert into ledger(owner,kind,amount) values(new.id,'grant',10);
 return new;
end $$;
create or replace trigger on_register after insert on users for each row execute function initial_grant();
create or replace function lock_account(account uuid) returns void language sql security definer set search_path=pg_catalog,public,pg_temp as $$
 select 1 from users where id=account for no key update;
$$;
revoke all on function lock_account(uuid),initial_grant(),check_job() from public;
grant execute on function lock_account(uuid) to securegen_app;
revoke create on schema public from public;
grant usage on schema public to securegen_app;
grant select on users,jobs,sessions,ledger,events,security,balances to securegen_app;
revoke update(email) on users from securegen_app;
revoke insert on ledger,events from securegen_app;
grant insert(email,password_hash) on users to securegen_app;
grant insert,delete on sessions to securegen_app;
grant insert,update on jobs to securegen_app;
grant insert on security to securegen_app;
create table if not exists revisions(
 job_id uuid primary key references jobs,script jsonb not null,created_at timestamptz default now());
grant insert on revisions to securegen_app;
