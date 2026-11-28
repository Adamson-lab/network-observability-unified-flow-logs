# Doctor Script Checks

Documents `scripts/doctor.py` verification of `config/flow_defaults.json`, `schema/unified_flow_record.schema.json`, and `flow-records/*.yaml`.

## Reference

- Flow record manifests live in `flow-records/*.yaml` and follow `schema/unified_flow_record.schema.json`.
- Defaults live in `config/flow_defaults.json`.
- Run `PYTHONPATH=src python3 -m flowctl.cli validate` and `python3 -m unittest discover -s tests -p "test_*.py" -v` after changes.
