variable "cloud_provider" {
  type        = string
  description = "Cloud provider identifier (aws, azure, gcp)"
}

variable "region" {
  type        = string
  description = "Primary cloud region for flow log ingestion"
}
