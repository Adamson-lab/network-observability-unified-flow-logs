variable "bucket_prefix" {
  type        = string
  description = "Prefix for normalized flow record lake objects"
}

variable "retention_days" {
  type        = number
  description = "Retention window in days for normalized flow records"
  default     = 90
}
