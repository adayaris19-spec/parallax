-- Undo setup/schema-your-parallax.sql. Deletes self-recorded gifts and the private references.
drop function if exists my_giving();
drop function if exists my_giving_ref();
drop table if exists my_gifts;
drop index if exists donations_user_ref;
alter table donations drop column if exists user_ref;
drop table if exists giving_refs;
notify pgrst, 'reload schema';
