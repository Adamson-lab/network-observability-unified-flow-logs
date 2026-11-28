import argparse
import csv
import json
from pathlib import Path
import sys
from typing import Any

from ledger.flow_chain import FlowAuditLedger

ALLOWED_PROVIDERS = {"aws", "azure", "gcp"}
ALLOWED_ACTIONS = {"ACCEPT", "REJECT"}
ALLOWED_PROTOCOLS = {"TCP", "UDP", "ICMP"}
HIGH_EGRESS_THRESHOLD_BYTES = 10_000_000
REQUIRED_KEYS = {
    "flow_id",
    "cloud_provider",
    "region",
    "src_ip",
    "dst_ip",
    "src_port",
    "dst_port",
    "protocol",
    "action",
    "bytes_transferred",
    "packets_transferred",
    "window_seconds",
}


def parse_flow_yaml(text: str) -> dict[str, Any]:
    parsed: dict[str, Any] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        k, v = line.split(":", 1)
        key = k.strip()
        val = v.strip().strip('"').strip("'")
        if val.lower() == "true":
            parsed[key] = True
        elif val.lower() == "false":
            parsed[key] = False
        else:
            try:
                parsed[key] = int(val)
            except ValueError:
                parsed[key] = val
    return parsed


def validate_flow_record(rec: dict[str, Any]) -> tuple[bool, list[str]]:
    errors: list[str] = []
    missing = sorted(REQUIRED_KEYS - set(rec.keys()))
    if missing:
        errors.append(f"missing required keys: {', '.join(missing)}")
        return False, errors

    extra = sorted(set(rec.keys()) - REQUIRED_KEYS)
    if extra:
        errors.append(f"unexpected keys: {', '.join(extra)}")

    if len(str(rec["flow_id"])) < 4:
        errors.append("flow_id must be at least 4 characters")

    provider = str(rec["cloud_provider"])
    if provider not in ALLOWED_PROVIDERS:
        errors.append(f"unsupported cloud_provider: {provider}")

    if len(str(rec["region"])) < 3:
        errors.append("region must be at least 3 characters")

    if len(str(rec["src_ip"])) < 7:
        errors.append("src_ip must be at least 7 characters")

    if len(str(rec["dst_ip"])) < 7:
        errors.append("dst_ip must be at least 7 characters")

    for port_field in ("src_port", "dst_port"):
        p = rec[port_field]
        if type(p) is not int or p < 0 or p > 65535:
            errors.append(f"{port_field} must be an integer between 0 and 65535")

    proto = str(rec["protocol"])
    if proto not in ALLOWED_PROTOCOLS:
        errors.append(f"unsupported protocol: {proto}")

    action = str(rec["action"])
    if action not in ALLOWED_ACTIONS:
        errors.append(f"unsupported action: {action}")

    for cnt_field in ("bytes_transferred", "packets_transferred"):
        c = rec[cnt_field]
        if type(c) is not int or c < 0:
            errors.append(f"{cnt_field} must be a non-negative integer")

    win = rec["window_seconds"]
    if type(win) is not int or win < 1 or win > 3600:
        errors.append("window_seconds must be an integer between 1 and 3600")

    return (len(errors) == 0), errors


def classify_flow_anomalies(rec: dict[str, Any]) -> list[str]:
    flags: list[str] = []
    if rec.get("action") == "REJECT":
        flags.append("rejected_flow")
    bytes_val = rec.get("bytes_transferred", 0)
    if type(bytes_val) is int and bytes_val >= HIGH_EGRESS_THRESHOLD_BYTES:
        flags.append("high_egress_volume")
    return flags


def load_flow_records(flow_dir: Path) -> list[tuple[str, dict[str, Any]]]:
    items: list[tuple[str, dict[str, Any]]] = []
    for p in sorted(flow_dir.glob("*.yaml")):
        items.append((p.stem, parse_flow_yaml(p.read_text(encoding="utf-8"))))
    return items


def compile_flows(root: Path) -> dict[str, Any]:
    flow_dir = root / "flow-records"
    gen_dir = root / "generated"
    unified_dir = gen_dir / "unified-reports"
    unified_dir.mkdir(parents=True, exist_ok=True)

    items = load_flow_records(flow_dir)
    if not items:
        raise ValueError("no flow record YAML files found in flow-records/")

    for name, rec in items:
        ok, errs = validate_flow_record(rec)
        if not ok:
            raise ValueError(f"flow record {name} invalid: {'; '.join(errs)}")

    ledger = FlowAuditLedger()
    compiled: list[dict[str, Any]] = []
    normalized_rows: list[dict[str, Any]] = []

    for name, rec in items:
        provider = rec["cloud_provider"]
        provider_dir = gen_dir / f"{provider}-vpc"
        provider_dir.mkdir(parents=True, exist_ok=True)

        flags = classify_flow_anomalies(rec)
        normalized = {
            "flow_id": rec["flow_id"],
            "cloud_provider": rec["cloud_provider"],
            "region": rec["region"],
            "src_ip": rec["src_ip"],
            "dst_ip": rec["dst_ip"],
            "src_port": rec["src_port"],
            "dst_port": rec["dst_port"],
            "protocol": rec["protocol"],
            "action": rec["action"],
            "bytes_transferred": rec["bytes_transferred"],
            "packets_transferred": rec["packets_transferred"],
            "window_seconds": rec["window_seconds"],
            "anomaly_flags": flags,
        }
        normalized_rows.append(normalized)

        out_path = provider_dir / f"{name}.json"
        out_path.write_text(json.dumps(normalized, indent=2, sort_keys=True) + "\n", encoding="utf-8")

        entry = ledger.append("normalized_flow_record", normalized)
        compiled.append({
            "name": name,
            "record_json": str(out_path.relative_to(root)),
            "flags": flags,
            "hash": entry.entry_hash,
        })

    csv_path = unified_dir / "unified-flows.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            "flow_id",
            "cloud_provider",
            "region",
            "src_ip",
            "dst_ip",
            "src_port",
            "dst_port",
            "protocol",
            "action",
            "bytes_transferred",
            "packets_transferred",
            "window_seconds",
            "anomaly_flags",
        ])
        for row in normalized_rows:
            writer.writerow([
                row["flow_id"],
                row["cloud_provider"],
                row["region"],
                row["src_ip"],
                row["dst_ip"],
                row["src_port"],
                row["dst_port"],
                row["protocol"],
                row["action"],
                row["bytes_transferred"],
                row["packets_transferred"],
                row["window_seconds"],
                "|".join(row["anomaly_flags"]),
            ])

    chain_ok, _ = ledger.verify()
    return {
        "compiled_count": len(compiled),
        "chain_valid": chain_ok,
        "unified_csv": str(csv_path.relative_to(root)),
        "records": compiled,
    }


def run_validate(root: Path) -> int:
    items = load_flow_records(root / "flow-records")
    if not items:
        print("x no flow record YAML files found in flow-records/")
        return 1
    failed = 0
    for name, rec in items:
        ok, errs = validate_flow_record(rec)
        if ok:
            flags = classify_flow_anomalies(rec)
            flag_str = ",".join(flags) if flags else "none"
            print(
                f"ok {name}: {rec['cloud_provider']}/{rec['region']} {rec['src_ip']}:{rec['src_port']} -> "
                f"{rec['dst_ip']}:{rec['dst_port']} ({rec['protocol']} {rec['action']} bytes={rec['bytes_transferred']} flags={flag_str})"
            )
        else:
            failed += 1
            print(f"x {name}: {'; '.join(errs)}")
    return 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="flowctl")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("validate")
    sub.add_parser("compile")
    args = parser.parse_args(argv)

    root = Path(__file__).resolve().parents[2]
    if args.cmd == "validate":
        return run_validate(root)
    if args.cmd == "compile":
        try:
            summary = compile_flows(root)
        except ValueError as exc:
            print(f"x {exc}")
            return 1
        print(json.dumps(summary, indent=2))
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
