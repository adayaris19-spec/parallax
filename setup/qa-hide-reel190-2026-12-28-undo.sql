-- Undo for qa-hide-reel190-2026-12-28.sql: puts reel 190 back exactly.
begin;
update public.reels r set scenes = b.scenes, render = b.render, title = b.title, score = b.score, mood = b.mood
  from qa_backup.reel190_20261228 b where r.id = b.id;
commit;
