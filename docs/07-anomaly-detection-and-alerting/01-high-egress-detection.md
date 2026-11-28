# High-Egress Detection

Explains `HIGH_EGRESS_THRESHOLD_BYTES` (`10,000,000` bytes) and the `high_egress_volume` flag.

## Reference

- Flow record manifests live in `flow-records/*.yaml` and follow `schema/unified_flow_record.schema.json`.
- Defaults live in `config/flow_defaults.json`.
- Run `PYTHONPATH=src python3 -m flowctl.cli validate` and `python3 -m unittest discover -s tests -p "test_*.py" -v` after changes.
