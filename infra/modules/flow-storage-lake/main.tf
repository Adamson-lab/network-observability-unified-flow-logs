output "storage_lake_binding" {
  value = "${var.bucket_prefix}:retention=${var.retention_days}d"
}
