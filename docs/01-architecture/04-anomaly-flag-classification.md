# Anomaly Flag Classification

Explains `rejected_flow` and `high_egress_volume` (`>= 10,000,000` bytes) flags in `classify_flow_anomalies`.

## Reference

- Flow record manifests live in `flow-records/*.yaml` and follow `schema/unified_flow_record.schema.json`.
- Defaults live in `config/flow_defaults.json`.
- Run `PYTHONPATH=src python3 -m flowctl.cli validate` and `python3 -m unittest discover -s tests -p "test_*.py" -v` after changes.
