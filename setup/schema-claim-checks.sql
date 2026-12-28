-- One-off claim audit of existing posts (QA audit, Dec 28). The pulse function's {"action":"claim_audit"}
-- writes one row per checked post here and never touches posts; a reviewed SQL file applies the fixes.
-- Private: RLS on and no policies, so only the service role (the functions) can read or write it.
create table if not exists post_claim_checks (
  post_id bigint primary key,
  result text not null,          -- ok | fixed | drop | no_abstract | error
  headline text,                 -- the checker's narrowed text when result = fixed
  body text,
  note text,
  abstracts int,
  checked_at timestamptz not null default now()
);
alter table post_claim_checks enable row level security;
revoke all on post_claim_checks from anon, authenticated;
