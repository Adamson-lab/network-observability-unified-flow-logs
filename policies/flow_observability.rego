package flow.observability

import rego.v1

default allow_record := false

allow_record if {
	input.cloud_provider in {"aws", "azure", "gcp"}
	input.protocol in {"TCP", "UDP", "ICMP"}
	input.action in {"ACCEPT", "REJECT"}
	input.src_port >= 0
	input.src_port <= 65535
	input.dst_port >= 0
	input.dst_port <= 65535
	input.bytes_transferred >= 0
	input.packets_transferred >= 0
	input.window_seconds >= 1
	input.window_seconds <= 3600
}
