import json
from pathlib import Path
import sys


def run_doctor(root: Path) -> int:
    failures: list[str] = []
    cfg_path = root / "config" / "flow_defaults.json"
    schema_path = root / "schema" / "unified_flow_record.schema.json"
    flow_dir = root / "flow-records"

    if not cfg_path.exists():
        failures.append("x missing config/flow_defaults.json")
    else:
        try:
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
            if cfg.get("allowed_providers") != ["aws", "azure", "gcp"]:
                failures.append("x allowed_providers must equal ['aws', 'azure', 'gcp'] in config/flow_defaults.json")
        except Exception as exc:
            failures.append(f"x invalid json in config/flow_defaults.json: {exc}")

    if not schema_path.exists():
        failures.append("x missing schema/unified_flow_record.schema.json")
    else:
        try:
            json.loads(schema_path.read_text(encoding="utf-8"))
        except Exception as exc:
            failures.append(f"x invalid json in schema/unified_flow_record.schema.json: {exc}")

    records = sorted(flow_dir.glob("*.yaml")) if flow_dir.exists() else []
    if not records:
        failures.append("x no YAML files found in flow-records/")

    if failures:
        for f in failures:
            print(f)
        return 1

    print(f"ok flow config, schema, and {len(records)} flow records verified")
    return 0


if __name__ == "__main__":
    repo_root = Path(__file__).resolve().parents[1]
    sys.exit(run_doctor(repo_root))
