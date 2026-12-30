-- Undo schema-library-anchors.sql.
drop table if exists field_holds;
alter table nodes drop column if exists query_strict;
alter table goals drop column if exists query_exclude;
alter table goals drop column if exists query_anchor;
