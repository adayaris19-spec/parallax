-- Undo for schema-cost-scope.sql (deploy the previous costs function first).
alter table node_costs drop column if exists research_low, drop column if exists research_high,
  drop column if exists deploy_low, drop column if exists deploy_high, drop column if exists yearly_low,
  drop column if exists yearly_high, drop column if exists overlap_keys, drop column if exists sourced,
  drop column if exists scoped_at, drop column if exists est_status, drop column if exists not_costed;
