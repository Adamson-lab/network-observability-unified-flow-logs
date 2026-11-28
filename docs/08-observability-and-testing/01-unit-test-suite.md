# Unit Test Suite

Covers `validate_flow_record`, `classify_flow_anomalies`, `compile_flows`, `FlowAuditLedger`, and `run_doctor` in `tests/test_flowctl.py`.

## Reference

- Flow record manifests live in `flow-records/*.yaml` and follow `schema/unified_flow_record.schema.json`.
- Defaults live in `config/flow_defaults.json`.
- Run `PYTHONPATH=src python3 -m flowctl.cli validate` and `python3 -m unittest discover -s tests -p "test_*.py" -v` after changes.
