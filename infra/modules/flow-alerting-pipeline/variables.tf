variable "high_egress_bytes_threshold" {
  type        = number
  description = "Byte threshold used to flag high-egress flows"
  default     = 10000000
}
