terraform {
  required_version = ">= 1.6.0"
}

module "ingest_aws" {
  source         = "../../modules/flow-ingestion-bus"
  cloud_provider = "aws"
  region         = "us-east-1"
}

module "lake_unified" {
  source        = "../../modules/flow-storage-lake"
  bucket_prefix = "unified-flow-logs"
}

module "alerts_unified" {
  source = "../../modules/flow-alerting-pipeline"
}

output "unified_flow_stack_summary" {
  value = "${module.ingest_aws.ingestion_bus_binding} | ${module.lake_unified.storage_lake_binding} | ${module.alerts_unified.alerting_pipeline_binding}"
}
