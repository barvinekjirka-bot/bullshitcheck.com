# Sample data templates

Use these headers as canonical templates for upload:

- `demand.csv`: week, sku, location, qty, priority
- `production_plan.csv`: week, sku, line, qty
- `inventory.csv`: sku, location, on_hand_qty, expiry
- `inbound.csv`: week, sku, location, qty
- `bom.csv`: fg_sku, component_sku, usage_per_fg
- `capacities.csv`: week, line, available_hours
- `rates.csv`: sku, line, rate_per_hour, family
- `family_map.csv`: sku, family, campaign_group, allergen_group
- `setup_matrix.csv`: line, from_family, to_family, setup_hours, cleaning_type, valid_from_week, valid_to_week
- `campaign_rules.csv`: campaign_group, line, rule_type, value, valid_from_week, valid_to_week
- `time_windows.csv`: scope, sku_or_family, allowed_from_week, allowed_to_week, line, valid_from_week, valid_to_week
- `resources.csv`: resource, week, available_hours
- `sku_resource_usage.csv`: sku, resource, hours_per_unit, hours_per_batch, batch_size, valid_from_week, valid_to_week
- `frozen.csv`: scope, week, sku, line, is_frozen
- `parameters.csv`: sku, moq_qty, pack_size, safety_days, lead_time_days
