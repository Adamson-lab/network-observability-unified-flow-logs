# Reviewing Rejected Flows

How to filter and audit flows tagged with `rejected_flow` (`action: REJECT`).

## Reference

- Flow record manifests live in `flow-records/*.yaml` and follow `schema/unified_flow_record.schema.json`.
- Defaults live in `config/flow_defaults.json`.
- Run `PYTHONPATH=src python3 -m flowctl.cli validate` and `python3 -m unittest discover -s tests -p "test_*.py" -v` after changes.
