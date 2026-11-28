# Five-Tuple and Protocol Rules

Documents `src_ip`, `dst_ip`, `src_port`, `dst_port`, and `TCP`/`UDP`/`ICMP` validation.

## Reference

- Flow record manifests live in `flow-records/*.yaml` and follow `schema/unified_flow_record.schema.json`.
- Defaults live in `config/flow_defaults.json`.
- Run `PYTHONPATH=src python3 -m flowctl.cli validate` and `python3 -m unittest discover -s tests -p "test_*.py" -v` after changes.
