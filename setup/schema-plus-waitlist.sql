-- PARALLAX Plus waitlist (the owner, Jan 2 2027: Plus is a waitlist until the business is registered). Run once.
--
-- 1. The switch. site_config is public to read (the site shows the waitlist while it's off) and nobody but the service
--    role can write it (RLS: a SELECT policy only). A missing row counts as off, in the site and in the billing function.
--    Switch payments on later with:   update site_config set value = 'on' where key = 'plus_checkout';
insert into site_config (key, value) values ('plus_checkout', 'off') on conflict (key) do nothing;
-- The same for backing a team (fund's "back" action: payments to teams, with Parallax's 5% fee, is business income).
insert into site_config (key, value) values ('fund_checkout', 'off') on conflict (key) do nothing;
-- Both on at once, when the business is registered:
--   update site_config set value = 'on' where key in ('plus_checkout', 'fund_checkout');

-- 2. The waitlist lives in digest_subscribers (setup/schema-digest-subscribers.sql), one row per address, with the same
--    double opt-in and delete-on-unsubscribe. What an address gets is two flags, each set only by confirming:
--      weekly          the Monday email
--      plus_waitlist   on the Plus waitlist (one email when Plus opens; nothing else)
--    and what it asked for and hasn't confirmed yet (add_weekly, add_waitlist). Asking for something new on a confirmed
--    address sends a new confirmation, so nobody can add someone else's address to a list. add_weekly defaults to true
--    so a sign-up from the weekly form (which doesn't say) asks for the weekly email, as before.
alter table digest_subscribers add column if not exists weekly        boolean not null default false;
alter table digest_subscribers add column if not exists plus_waitlist boolean not null default false;
alter table digest_subscribers add column if not exists add_weekly    boolean not null default true;
alter table digest_subscribers add column if not exists add_waitlist  boolean not null default false;
alter table digest_subscribers add column if not exists asked_at      timestamptz;  -- when the open request was made
-- Rows from before this file: confirmed ones had the weekly email; pending ones asked for it.
update digest_subscribers set weekly = true, add_weekly = false where status = 'confirmed' and not weekly and add_weekly;
-- Undo: alter table digest_subscribers drop column if exists weekly, drop column if exists plus_waitlist,
--   drop column if exists add_weekly, drop column if exists add_waitlist, drop column if exists asked_at;
--   delete from site_config where key in ('plus_checkout', 'fund_checkout');
