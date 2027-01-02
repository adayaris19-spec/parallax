-- PARALLAX weekly email for visitors (Design's spec, Jan 2 2027). Run once in the SQL editor.
-- Undo: drop table if exists digest_signup_hits; drop table if exists digest_subscribers;
--
-- A visitor without an account can get the Monday email (the free version) by email address, with double opt-in:
-- the digest function's public "subscribe" action stores the address as pending and emails a confirmation link;
-- "confirm" marks it confirmed; only confirmed addresses get the Monday email; "unsubscribe" deletes the row.
-- Unconfirmed addresses are deleted 7 days after the confirmation email was sent; one that is still waiting for its email
-- (sending held) is kept until it goes out. Only the digest function (service role) reads or writes these tables: RLS is on and there are no
-- policies, so the site's public key can't see or change them.

create table if not exists digest_subscribers (
  email           text primary key check (email = lower(email) and length(email) between 6 and 254),
  status          text not null default 'pending' check (status in ('pending', 'confirmed')),
  token           uuid not null unique default gen_random_uuid(),   -- in the confirm and unsubscribe links
  source          text check (source is null or length(source) <= 40),  -- where they signed up: "feed", "reel", ...
  created_at      timestamptz not null default now(),
  confirm_sent_at timestamptz,
  confirmed_at    timestamptz,
  last_sent_at    timestamptz
);
alter table digest_subscribers enable row level security;
revoke all on digest_subscribers from anon, authenticated;

-- Rate limits for the public subscribe action: one row per call, keyed by a one-way hash of the caller's IP address
-- (salted, so it can't be looked up). Rows older than a day are deleted by the digest function.
create table if not exists digest_signup_hits (
  ip_hash text not null,
  at      timestamptz not null default now()
);
create index if not exists digest_signup_hits_ip_at on digest_signup_hits (ip_hash, at);
alter table digest_signup_hits enable row level security;
revoke all on digest_signup_hits from anon, authenticated;
