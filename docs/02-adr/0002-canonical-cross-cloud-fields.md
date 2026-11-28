# ADR 0002: Canonical Cross-Cloud Fields

Standardizes `cloud_provider`, `region`, 5-tuple fields, `action`, byte/packet counts, and `window_seconds`.

## Reference

- Flow record manifests live in `flow-records/*.yaml` and follow `schema/unified_flow_record.schema.json`.
- Defaults live in `config/flow_defaults.json`.
- Run `PYTHONPATH=src python3 -m flowctl.cli validate` and `python3 -m unittest discover -s tests -p "test_*.py" -v` after changes.
