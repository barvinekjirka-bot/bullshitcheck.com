# Sample data templates

Use these headers as canonical templates for upload.

Setup (one-time):

- `setup_skus.csv`: sku, description, family, campaign_group, allergen_group, uom
- `setup_lines.csv`: line, description, default_available_hours_per_week
- `setup_rates.csv`: sku, line, rate_per_hour
- `setup_bom.csv`: fg_sku, component_sku, usage_per_fg

Optional setup modules:

- `setup_changeovers.csv`: line, from_family, to_family, setup_hours
- `setup_campaign_rules.csv`: campaign_group, line, rule_type, value, valid_from_week, valid_to_week
- `setup_time_windows.csv`: scope, sku_or_family, allowed_from_week, allowed_to_week, line, valid_from_week, valid_to_week
- `setup_shared_resources.csv`: resource, week, available_hours
- `setup_resource_usage.csv`: sku, resource, hours_per_unit, hours_per_batch, batch_size, valid_from_week, valid_to_week
- `setup_parameters.csv`: sku, moq_qty, pack_size, safety_days, lead_time_days
- `setup_frozen.csv`: scope, week, sku, line, is_frozen

Weekly run:

- `run_demand.csv`: week, sku, location, qty, priority
- `run_inventory.csv`: sku, location, on_hand_qty, expiry
- `run_inbound.csv`: week, sku, location, qty
- `run_production_plan.csv`: week, sku, line, qty (optional)
