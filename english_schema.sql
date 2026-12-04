create table if not exists public.english_study_logs (
    id uuid primary key default gen_random_uuid(),
    session_id text not null,
    level text not null,
    activity text not null,
    topic text not null,
    answer text not null,
    created_at timestamptz not null default now()
);

create index if not exists english_study_logs_session_created_idx
    on public.english_study_logs (session_id, created_at desc);

alter table public.english_study_logs enable row level security;

-- The demo uses a random session identifier and the public anonymous key.
-- Replace these policies with Supabase Auth policies for a multi-user deployment.
drop policy if exists "Allow demo insert" on public.english_study_logs;
create policy "Allow demo insert"
on public.english_study_logs
for insert
to anon
with check (session_id is not null);

drop policy if exists "Allow demo read" on public.english_study_logs;
create policy "Allow demo read"
on public.english_study_logs
for select
to anon
using (session_id is not null);
