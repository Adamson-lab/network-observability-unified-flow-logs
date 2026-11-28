# Strict Field and Port Bounds

Explains validation of `0..65535` ports, `1..3600` window seconds, and non-negative byte/packet counts.

## Reference

- Flow record manifests live in `flow-records/*.yaml` and follow `schema/unified_flow_record.schema.json`.
- Defaults live in `config/flow_defaults.json`.
- Run `PYTHONPATH=src python3 -m flowctl.cli validate` and `python3 -m unittest discover -s tests -p "test_*.py" -v` after changes.
