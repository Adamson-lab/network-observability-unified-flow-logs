# ADR 0005: SHA-256 Flow Audit Ledger

Chains every compiled flow record in `ledger/flow_chain.py` with SHA-256 hashes.

## Reference

- Flow record manifests live in `flow-records/*.yaml` and follow `schema/unified_flow_record.schema.json`.
- Defaults live in `config/flow_defaults.json`.
- Run `PYTHONPATH=src python3 -m flowctl.cli validate` and `python3 -m unittest discover -s tests -p "test_*.py" -v` after changes.
