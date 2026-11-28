from pathlib import Path
import sys
import tempfile
import time
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from flowctl.cli import (
    classify_flow_anomalies,
    compile_flows,
    parse_flow_yaml,
    run_validate,
    validate_flow_record,
)
from ledger.flow_chain import FlowAuditLedger
from scripts.doctor import run_doctor


class TestUnifiedFlowObservability(unittest.TestCase):
    def test_validate_and_reject_invalid_flows(self) -> None:
        valid = {
            "flow_id": "fl-1001",
            "cloud_provider": "aws",
            "region": "us-east-1",
            "src_ip": "10.0.1.10",
            "dst_ip": "198.51.100.20",
            "src_port": 51234,
            "dst_port": 443,
            "protocol": "TCP",
            "action": "ACCEPT",
            "bytes_transferred": 12500000,
            "packets_transferred": 9400,
            "window_seconds": 60,
        }
        ok, errs = validate_flow_record(valid)
        self.assertTrue(ok, errs)
        self.assertEqual(classify_flow_anomalies(valid), ["high_egress_volume"])

        bad = {
            "flow_id": "x",
            "cloud_provider": "oracle",
            "region": "u",
            "src_ip": "1.1",
            "dst_ip": "2.2",
            "src_port": 70000,
            "dst_port": -1,
            "protocol": "GRE",
            "action": "DROP",
            "bytes_transferred": -5,
            "packets_transferred": -1,
            "window_seconds": 0,
        }
        bad_ok, bad_errs = validate_flow_record(bad)
        self.assertFalse(bad_ok)
        self.assertGreaterEqual(len(bad_errs), 8)

    def test_compile_and_flow_ledger(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "flow-records").mkdir()
            (root / "flow-records" / "sample-aws.yaml").write_text(
                "flow_id: fl-2001\n"
                "cloud_provider: aws\n"
                "region: us-east-1\n"
                "src_ip: 10.1.1.5\n"
                "dst_ip: 198.51.100.8\n"
                "src_port: 49152\n"
                "dst_port: 443\n"
                "protocol: TCP\n"
                "action: REJECT\n"
                "bytes_transferred: 1500\n"
                "packets_transferred: 20\n"
                "window_seconds: 60\n",
                encoding="utf-8",
            )
            summary = compile_flows(root)
            self.assertEqual(summary["compiled_count"], 1)
            self.assertTrue(summary["chain_valid"])
            self.assertTrue((root / summary["records"][0]["record_json"]).exists())
            self.assertTrue((root / summary["unified_csv"]).exists())

    def test_doctor_and_validate_on_repo(self) -> None:
        root = Path(__file__).resolve().parents[1]
        self.assertEqual(run_doctor(root), 0)
        self.assertEqual(run_validate(root), 0)

    def test_yaml_parser_and_ledger_tamper_detection(self) -> None:
        parsed = parse_flow_yaml("enabled: true\nsrc_port: 443\nprotocol: TCP\n")
        self.assertEqual(parsed, {"enabled": True, "src_port": 443, "protocol": "TCP"})

        ledger = FlowAuditLedger()
        ledger.append("ingest", {"flow_id": "f1"})
        ledger.append("normalize", {"flow_id": "f2"})
        self.assertTrue(ledger.verify()[0])

        # Mutate first entry hash to verify chain tamper detection.
        ledger._entries[0] = ledger._entries[0].__class__(
            seq=1,
            prev_hash="0" * 64,
            operation="ingest",
            payload_json='{"flow_id":"f1"}',
            entry_hash="e" * 64,
        )
        ok, _ = ledger.verify()
        self.assertFalse(ok)

    def test_bench_flow_validation(self) -> None:
        sample = {
            "flow_id": "fl-3001",
            "cloud_provider": "gcp",
            "region": "us-central1",
            "src_ip": "10.30.1.10",
            "dst_ip": "192.0.2.10",
            "src_port": 50000,
            "dst_port": 8443,
            "protocol": "TCP",
            "action": "ACCEPT",
            "bytes_transferred": 5000,
            "packets_transferred": 50,
            "window_seconds": 60,
        }
        iters = 2000
        t0 = time.perf_counter()
        for _ in range(iters):
            ok, _ = validate_flow_record(sample)
            self.assertTrue(ok)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        print(f"BENCH validate_flow_record ({iters} ops): {elapsed_ms:.2f} ms ({(elapsed_ms / iters) * 1000:.2f} us/op)")


if __name__ == "__main__":
    unittest.main()
