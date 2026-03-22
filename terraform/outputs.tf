output "alb_dns_name" {
  description = "DNS name of the Application Load Balancer. Point your API subdomain CNAME here."
  value       = aws_lb.backend.dns_name
}

output "cloudfront_distribution_domain" {
  description = "Default CloudFront domain for the frontend. Point your app domain CNAME here if not using a custom alias."
  value       = aws_cloudfront_distribution.frontend.domain_name
}

output "cloudfront_distribution_id" {
  description = "CloudFront distribution ID. Required for cache invalidation during frontend deployments."
  value       = aws_cloudfront_distribution.frontend.id
}

output "rds_endpoint" {
  description = "RDS PostgreSQL endpoint (host:port). Used to build DATABASE_URL."
  value       = aws_db_instance.postgres.endpoint
  sensitive   = true
}

output "rds_identifier" {
  description = "RDS instance identifier. Use this with the AWS CLI for snapshots and describe operations."
  value       = aws_db_instance.postgres.identifier
}

output "ecs_cluster_name" {
  description = "ECS cluster name. Required for ECS CLI commands and CloudWatch dashboards."
  value       = aws_ecs_cluster.main.name
}

output "ecs_service_name" {
  description = "ECS service name. Required for force-new-deployment commands during manual rollbacks."
  value       = aws_ecs_service.backend.name
}

output "s3_bucket_name" {
  description = "S3 bucket name for frontend static assets. Required for deployment sync commands."
  value       = aws_s3_bucket.frontend.id
}

output "cloudwatch_log_group" {
  description = "CloudWatch log group name for the backend ECS tasks."
  value       = aws_cloudwatch_log_group.backend.name
}

output "ecs_task_role_arn" {
  description = "ARN of the ECS task role. Reference when granting additional cross-service permissions."
  value       = aws_iam_role.ecs_task.arn
}

output "ecs_execution_role_arn" {
  description = "ARN of the ECS task execution role."
  value       = aws_iam_role.ecs_execution.arn
}
