variable "environment" {
  description = "Deployment environment: dev, staging, or prod"
  type        = string

  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "environment must be one of: dev, staging, prod"
  }
}

variable "aws_region" {
  description = "AWS region for all resources"
  type        = string
  default     = "us-east-1"
}

variable "vpc_id" {
  description = "VPC ID where ECS, RDS, and ElastiCache resources will be deployed"
  type        = string
}

variable "private_subnet_ids" {
  description = "List of private subnet IDs for ECS tasks, RDS, and ElastiCache (must span >= 2 AZs)"
  type        = list(string)
}

variable "public_subnet_ids" {
  description = "List of public subnet IDs for the Application Load Balancer (must span >= 2 AZs)"
  type        = list(string)
}

variable "db_instance_class" {
  description = "RDS instance class. Use db.t3.micro for dev/staging and db.t3.medium for prod"
  type        = string
  default     = "db.t3.micro"

  validation {
    condition     = startswith(var.db_instance_class, "db.")
    error_message = "db_instance_class must be a valid RDS instance class starting with 'db.'"
  }
}

variable "db_name" {
  description = "PostgreSQL database name"
  type        = string
  default     = "waypoint_db"
}

variable "db_username" {
  description = "PostgreSQL master username"
  type        = string
  default     = "waypoint_admin"
  sensitive   = true
}

variable "ecs_cpu" {
  description = "ECS task CPU units (256, 512, 1024, 2048, or 4096)"
  type        = number
  default     = 512

  validation {
    condition     = contains([256, 512, 1024, 2048, 4096], var.ecs_cpu)
    error_message = "ecs_cpu must be one of: 256, 512, 1024, 2048, 4096"
  }
}

variable "ecs_memory" {
  description = "ECS task memory in MiB (must be compatible with ecs_cpu)"
  type        = number
  default     = 1024
}

variable "domain_name" {
  description = "Optional custom domain name for CloudFront (e.g., waypoint.swa.com). Leave empty to use the default CloudFront domain"
  type        = string
  default     = ""
}

variable "container_image_tag" {
  description = "Docker image tag to deploy to ECS. Typically the Git SHA or a semantic version"
  type        = string
  default     = "latest"
}

variable "ecr_repository_url" {
  description = "ECR repository URL for the backend Docker image (e.g., 123456789.dkr.ecr.us-east-1.amazonaws.com/waypoint-backend)"
  type        = string
}
