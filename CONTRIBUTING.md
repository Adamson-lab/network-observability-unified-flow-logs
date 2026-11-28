# Contributing

1. Add or update flow record manifests under `flow-records/*.yaml`.
2. Ensure all required fields and port/counter/window bounds match `schema/unified_flow_record.schema.json`.
3. Run `PYTHONPATH=src python3 -m flowctl.cli validate`, `PYTHONPATH=src python3 -m flowctl.cli compile`, and `python3 -m unittest discover -s tests -p "test_*.py" -v` before opening a pull request.
