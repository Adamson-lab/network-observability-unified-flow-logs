output "alerting_pipeline_binding" {
  value = "high-egress-threshold=${var.high_egress_bytes_threshold}"
}
