-- ProductLens AI 2.0: saved research and share links.
-- Run once in the Supabase SQL editor (Dashboard > SQL Editor > New query), or with the Supabase CLI.
--
-- Access model: browsers never read or write these tables directly. Row level security is ON with NO policies,
-- and the anon and authenticated roles have no privileges, so the public Data API returns nothing.
-- Only the ProductLens server reads and writes, with the secret key (service_role), after it has checked the
-- visitor's sign-in token; every query it makes is scoped to that visitor's user id.

create table if not exists public.research (
  id          uuid primary key default gen_random_uuid(),
  user_id     uuid not null references auth.users (id) on delete cascade,
  kind        text not null check (kind in ('draft', 'brief')),
  title       text not null check (char_length(title) between 1 and 200),
  status      text not null check (status in ('draft', 'needs_review', 'finalized')),
  request     jsonb,
  brief       jsonb,
  example_id  text check (example_id is null or char_length(example_id) <= 80),
  created_at  timestamptz not null default now(),
  updated_at  timestamptz not null default now(),
  constraint research_payload check (
    (kind = 'draft' and request is not null and brief is null) or
    (kind = 'brief' and brief is not null)
  ),
  constraint research_brief_size check (brief is null or pg_column_size(brief) < 600000),
  constraint research_request_size check (request is null or pg_column_size(request) < 8000)
);

create index if not exists research_user_updated on public.research (user_id, updated_at desc);

create table if not exists public.shares (
  token        text primary key check (char_length(token) between 24 and 64),
  research_id  uuid not null references public.research (id) on delete cascade,
  user_id      uuid not null references auth.users (id) on delete cascade,
  created_at   timestamptz not null default now(),
  revoked_at   timestamptz
);

create index if not exists shares_research on public.shares (research_id);
create index if not exists shares_user on public.shares (user_id);

alter table public.research enable row level security;
alter table public.shares enable row level security;

revoke all on table public.research from anon, authenticated;
revoke all on table public.shares from anon, authenticated;
grant select, insert, update, delete on table public.research to service_role;
grant select, insert, update, delete on table public.shares to service_role;

-- Keep updated_at honest even if a caller forgets to set it.
create or replace function public.productlens_touch() returns trigger
language plpgsql set search_path = '' as $$
begin
  new.updated_at := now();
  return new;
end $$;

drop trigger if exists research_touch on public.research;
create trigger research_touch before update on public.research
  for each row execute function public.productlens_touch();
