-- Undo for qa-claim-fixes-2-2026-12-28.sql: puts the posts' text back exactly as it was.
begin;
update public.posts p set headline = b.headline, body = b.body, plain_headline = b.plain_headline, plain_body = b.plain_body
  from qa_backup.claim_posts2_20261228 b where p.id = b.id;
commit;
