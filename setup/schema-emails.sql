-- PARALLAX emails (owner, Dec 26; docs/emails/README.md). The weekly email goes to every account
-- (free and Plus); goal update alerts by email are a Plus perk, opt-in, at most one a day.
-- Both are sent by the digest function; until a sending domain is set (EMAIL_DOMAIN secret) it sends
-- only to the owner's contact address.

alter table email_prefs add column if not exists alerts boolean not null default false; -- Plus: email alerts for followed goals
alter table email_prefs add column if not exists alerts_sent_at timestamptz;

-- Daily alert roundup, 17:07 UTC (18:07 UTC+1). The function skips anyone already emailed in the last 20 hours.
select cron.unschedule('parallax-alert-emails') where exists (select 1 from cron.job where jobname = 'parallax-alert-emails');
select cron.schedule('parallax-alert-emails', '7 17 * * *',
  replace((select command from cron.job where jobname = 'parallax-digest'), '"action":"send"', '"action":"alerts"'));
notify pgrst, 'reload schema';
