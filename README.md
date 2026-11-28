# Network Observability with Flow Logs Unified in One Pipeline

Unified multi-cloud network flow log validation, anomaly flagging (`rejected_flow` and `high_egress_volume`), Rego policy rules, Terraform module skeletons, SHA-256 audit chaining, and deterministic JSON and CSV compilation across AWS, Azure, and GCP flow logs.

Built and tested on Python 3.11+ (3.12 in container).

## 1. Executive summary

Analyzing network traffic across AWS VPC Flow Logs, Azure NSG Flow Logs, and GCP VPC Flow Logs is slow and error-prone when each cloud uses different layouts and ad-hoc scripts. This repository defines normalized flow records in `flow-records/*.yaml`, validates schema, cloud providers (`aws`, `azure`, `gcp`), protocols (`TCP`, `UDP`, `ICMP`), actions (`ACCEPT`, `REJECT`), port ranges (`0..65535`), counters, and observation windows via `flowctl`, and compiles provider-scoped JSON files plus `generated/unified-reports/unified-flows.csv`.

It separates flow validation, anomaly flagging, and artifact compilation from live cloud telemetry APIs so engineers can test and review pipeline changes locally without cloud credentials.

## 2. Business context

| Item | Statement |
| --- | --- |
| Problem | Fragmented cloud flow log formats, inconsistent threshold checks, and manual CSV/JSON compilation across AWS, Azure, and GCP |
| Stakeholders | Cloud network and security engineers, infrastructure architects, SOC and operations reviewers |
| Drivers | Consistent cross-cloud flow validation, clear high-egress and rejected-flow flags, reproducible JSON and CSV exports |
| Constraints | Local validation and unit tests run without cloud accounts or live flow streams; `terraform`/`tofu` and `opa` are optional |
| Validation scope | Flow record validation, anomaly classification, negative tests, JSON/CSV compilation, doctor checks, and unit tests run directly in this repo |

## 3. Architecture at a glance

### Unified Flow Observability Topology

```mermaid
flowchart TB
    subgraph Sources["Multi-Cloud Flow Sources"]
        AWS["AWS VPC Flow Logs (us-east-1)"]
        Azure["Azure NSG Flow Logs (westeurope)"]
        GCP["GCP VPC Flow Logs (us-central1)"]
    end

    subgraph Pipeline["Unified Flow Validator and Normalizer"]
        Records["flow-records/*.yaml"]
        CLI["flowctl.cli"]
        Ledger["FlowAuditLedger"]
        Records --> CLI
        CLI --> Ledger
    end

    subgraph Outputs["Normalized JSON and CSV Exports"]
        ProviderJson["generated/<provider>-vpc/*.json"]
        UnifiedCsv["generated/unified-reports/unified-flows.csv"]
        CLI --> ProviderJson
        CLI --> UnifiedCsv
    end

    AWS --> Records
    Azure --> Records
    GCP --> Records
```

### Flow Validation and Compilation Sequence

```mermaid
sequenceDiagram
    autonumber
    participant Eng as Engineer or CI
    participant CLI as flowctl.cli
    participant Ledger as FlowAuditLedger
    participant Gen as generated/

    Eng->>CLI: validate flow-records/*.yaml
    alt Invalid provider, protocol, action, port, or byte/window bounds
        CLI-->>Eng: exit 1 with validation errors
    else Valid unified flow records
        CLI->>Gen: write sorted provider JSON & unified-flows.csv
        CLI->>Ledger: append(normalized_flow_record)
        Ledger-->>CLI: verified entry_hash
        CLI-->>Eng: exit 0 with compilation summary
    end
```

### Flow Record Lifecycle

```mermaid
stateDiagram-v2
    [*] --> Ingested
    Ingested --> Validated: validate_flow_record() ok
    Ingested --> Rejected: schema or range check fails
    Validated --> Normalized: compile_flows() writes JSON & CSV
    Normalized --> Audited: FlowAuditLedger.verify() ok
    Rejected --> [*]
    Audited --> [*]
```

### Flow Normalization Pipeline

```mermaid
flowchart LR
    Yaml["flow-records/*.yaml"] --> Parser["parse_flow_yaml"]
    Parser --> Validator["validate_flow_record"]
    Validator --> Anomaly["classify_flow_anomalies"]
    Anomaly --> Compiler["compile_flows"]
    Compiler --> ProvJson["generated/<provider>-vpc/*.json"]
    Compiler --> Csv["generated/unified-reports/unified-flows.csv"]
    Compiler --> Ledger["FlowAuditLedger"]
```

### Governance and IaC Boundaries

```mermaid
flowchart TB
    subgraph GovernancePlane["Config, Schema, and Policy"]
        Cfg["config/flow_defaults.json"]
        Schema["schema/unified_flow_record.schema.json"]
        Doc["scripts/doctor.py"]
        Rego["policies/flow_observability.rego"]
    end

    subgraph TerraformPlane["Terraform Modules and Stack"]
        IngMod["infra/modules/flow-ingestion-bus"]
        LakeMod["infra/modules/flow-storage-lake"]
        AlertMod["infra/modules/flow-alerting-pipeline"]
        Stack["infra/stacks/unified-flow-observability"]
        IngMod --> Stack
        LakeMod --> Stack
        AlertMod --> Stack
    end

    Doc --> Cfg
    Doc --> Schema
    Rego -.->|"Policy rule reference"| AlertMod
```

All 25 Mermaid diagram sources (5 core diagrams plus 20 additional diagrams) are stored under `diagrams/` (`diagrams/core/`, `diagrams/ingestion/`, `diagrams/normalization-and-enrichment/`, and `diagrams/detection-and-storage/`).

## 4. Key design decisions

| Decision | Choice | Rejected alternative |
| --- | --- | --- |
| Canonical input format | Normalized YAML records under `flow-records/*.yaml` | Separate cloud-specific scripts per provider |
| Anomaly classification | Flag `REJECT` (`rejected_flow`) and `bytes_transferred >= 10,000,000` (`high_egress_volume`) | Unflagged raw byte dumps requiring manual scanning |
| Dual output format | Write per-provider `.json` files plus `generated/unified-reports/unified-flows.csv` | JSON-only or CSV-only output |
| Integrity tracking | Append SHA-256 chained entries via `FlowAuditLedger` | Unchained log output without tamper verification |

## 5. Scope

- In scope: YAML flow record parsing, schema/provider/protocol/action/port/counter/window validation, `rejected_flow` and `high_egress_volume` classification, negative tests, provider JSON and `unified-flows.csv` compilation, SHA-256 audit ledger verification, collector metadata under `collectors/`, pipeline template under `pipeline-templates/`, Rego policy file, Terraform module/stack skeletons, 25 Mermaid diagram files under `diagrams/`, and 48 Markdown files under `docs/`.
- Out of scope: live AWS/Azure/GCP flow log ingestion, live SIEM or lakehouse provisioning, or automated production Terraform apply.
- Assumptions: `flow-records/*.yaml` files use flat `key: value` lines and conform to `schema/unified_flow_record.schema.json`.

## 6. Technology stack and why

| Component | Choice | Why |
| --- | --- | --- |
| Validator and normalizer | Python 3.11+ (`flowctl`) | Uses Python standard library (`csv`, `json`, `hashlib`, `unittest`) with zero required third-party packages |
| Policy rules | Open Policy Agent Rego (`policies/flow_observability.rego`) | Expresses flow record validation rules alongside code |
| IaC and templates | Terraform HCL (`infra/*`) and JSON template (`pipeline-templates/*`) | Organizes ingestion, storage lake, and alerting module structure cleanly |
| Diagrams and docs | 25 Mermaid `.mmd` files and 48 Markdown files under `docs/` | Documents ingestion, schema, normalization, anomaly flagging, security, operations, and testing in depth |

## 7. Quick start (no cloud accounts or live flow streams needed)

```bash
git clone https://github.com/Adamson-lab/network-observability-unified-flow-logs && cd network-observability-unified-flow-logs
PYTHONPATH=src python3 -m flowctl.cli validate
PYTHONPATH=src python3 -m flowctl.cli compile
python3 scripts/doctor.py
python3 -m unittest discover -s tests -p "test_*.py" -v
```

Optional tooling: `terraform`/`tofu` and `opa` are not required to run the commands above.

## 8. Repository map

| Path | Content |
| --- | --- |
| `flow-records/` | Normalized cross-cloud flow log records (`*.yaml`) |
| `collectors/` | Collector metadata for AWS VPC, Azure NSG, and GCP VPC flow logs |
| `schema/`, `config/` | Unified flow JSON Schema and defaults (`flow_defaults.json`) |
| `src/flowctl/` | YAML parser, flow validator, anomaly classifier, and JSON/CSV compiler |
| `ledger/` | SHA-256 hash-chained audit log (`FlowAuditLedger`) |
| `generated/` | Normalized `.json` records by provider and `unified-reports/unified-flows.csv` |
| `pipeline-templates/` | Flow summary JSON template (`unified-flow-summary.json.tmpl`) |
| `infra/modules/`, `infra/stacks/` | Terraform modules (`flow-ingestion-bus`, `flow-storage-lake`, `flow-alerting-pipeline`) and stack |
| `policies/` | Rego policy rules (`policies/flow_observability.rego`) |
| `scripts/` | Doctor check (`scripts/doctor.py`) and evidence collector (`scripts/collect_evidence.py`) |
| `diagrams/`, `docs/` | 25 Mermaid `.mmd` diagrams across 4 subdirs and 48 docs across 8 subdirs |
| `tests/`, `benchmarks/` | Unit, negative validation, ledger tamper, determinism, and benchmark tests |

## 9. Non-functional targets

| Quality | Target | Evidence |
| --- | --- | --- |
| Schema and bounds safety | Reject invalid providers, protocols, actions, out-of-range ports/windows, or negative counters | `test_validate_and_reject_invalid_flows` |
| Anomaly detection | Flag `REJECT` and `bytes_transferred >= 10,000,000` flows consistently | `test_validate_and_reject_invalid_flows` and `test_compile_and_flow_ledger` |
| Tamper detection | Mutating a chained entry fails `verify()` | `test_yaml_parser_and_ledger_tamper_detection` |
| Zero cloud dependency at test time | Full test suite runs locally without cloud accounts or live flow streams | `python3 -m unittest discover -s tests -p "test_*.py" -v` |

## 10. Cost, security, operations, testing

- Architecture docs: `docs/01-architecture/`
- Architecture decision records: `docs/02-adr/`
- Operations runbooks: `docs/03-operations/`
- Security and threat model docs: `docs/04-security/`
- Flow log formats and schemas docs: `docs/05-flow-log-formats-and-schemas/`
- Normalization and enrichment docs: `docs/06-normalization-and-enrichment/`
- Anomaly detection and alerting docs: `docs/07-anomaly-detection-and-alerting/`
- Observability and testing docs: `docs/08-observability-and-testing/`

## 11. Validation status (read this)

| Check | Status | Notes |
| --- | --- | --- |
| Flow record validation, anomaly flags, and negative cases | Tested | Verified via `PYTHONPATH=src python3 -m flowctl.cli validate` and `tests/test_flowctl.py` |
| Provider JSON and `unified-flows.csv` compilation | Tested | Verified via `PYTHONPATH=src python3 -m flowctl.cli compile` |
| Hash ledger tamper detection | Tested | Verified via `tests/test_flowctl.py` |
| Live `terraform validate` / `tofu validate` with providers | Not run here | Requires `terraform` or `tofu` binary and provider plugins |
| Live `opa eval` | Not run here | Requires `opa` binary in PATH |
| Live AWS/Azure/GCP flow log ingestion | Not done | Out of scope for local validation harness |

## 12. Trade-offs and known limitations

- `parse_flow_yaml` parses flat `key: value` lines and does not parse nested YAML lists or multi-line blocks.
- `FlowAuditLedger` validates entries in memory during compilation and does not persist chain state to an external store.
- `infra/modules/*` and `pipeline-templates/*` provide module and template skeletons without calling live cloud APIs.
- `policies/flow_observability.rego` defines Rego rules alongside the Python validator rather than invoking an external OPA binary in unit tests.

## 13. Roadmap

- Add optional `terraform` / `tofu` and `opa` checks when those binaries are installed.
- Add IPv4/IPv6 address format checks in `validate_flow_record`.

## 14. Contributing and contact

- See `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, and `SECURITY.md`.
- Contact: `favouradamson803@gmail.com`.

## 15. License

MIT.
