# ─────────────────────────────────────────────
# RDS Subnet Group
# ─────────────────────────────────────────────

resource "aws_db_subnet_group" "main" {
  name        = "${local.name_prefix}-db-subnet-group"
  description = "Private subnets for Waypoint RDS instance"
  subnet_ids  = var.private_subnet_ids

  tags = merge(local.common_tags, { Name = "${local.name_prefix}-db-subnet-group" })
}

# ─────────────────────────────────────────────
# RDS Parameter Group (PostgreSQL 15 tuning)
# ─────────────────────────────────────────────

resource "aws_db_parameter_group" "postgres15" {
  name        = "${local.name_prefix}-postgres15"
  family      = "postgres15"
  description = "Waypoint custom parameter group for PostgreSQL 15"

  # Log slow queries to CloudWatch for performance observability
  parameter {
    name  = "log_min_duration_statement"
    value = "1000" # ms; log queries taking longer than 1 second
  }

  parameter {
    name  = "log_connections"
    value = "1"
  }

  parameter {
    name  = "log_disconnections"
    value = "1"
  }

  tags = local.common_tags
}

# ─────────────────────────────────────────────
# RDS Instance
# ─────────────────────────────────────────────

resource "aws_db_instance" "postgres" {
  identifier = "${local.name_prefix}-postgres"

  # Engine
  engine         = "postgres"
  engine_version = "15"
  instance_class = var.db_instance_class

  # Storage — gp3 is cheaper than gp2 and includes free throughput/IOPS
  allocated_storage     = 20
  max_allocated_storage = 100 # autoscaling ceiling
  storage_type          = "gp3"

  # Encryption at rest with AES-256 via AWS-managed key
  storage_encrypted = true
  kms_key_id        = null # null → uses the default aws/rds KMS key (AES-256)

  # Database credentials — password is sourced from Secrets Manager at deploy time
  db_name  = var.db_name
  username = var.db_username
  # Password is managed outside Terraform and rotated via Secrets Manager.
  # Set manage_master_user_password = true to delegate password to RDS/Secrets Manager.
  manage_master_user_password = true

  # Network
  db_subnet_group_name   = aws_db_subnet_group.main.name
  vpc_security_group_ids = [aws_security_group.rds.id]
  publicly_accessible    = false

  # Parameter group
  parameter_group_name = aws_db_parameter_group.postgres15.name

  # Backup
  backup_retention_period = 7
  backup_window           = "03:00-04:00" # UTC; low-traffic window
  maintenance_window      = "sun:04:00-sun:05:00"

  # Multi-AZ is enabled in production for automatic failover; skipped in dev to reduce cost
  multi_az = var.environment == "prod"

  # Prevent accidental deletion in production
  deletion_protection = var.environment == "prod"

  # Final snapshot before destroy (skipped in dev to allow clean teardown)
  skip_final_snapshot       = var.environment != "prod"
  final_snapshot_identifier = var.environment == "prod" ? "${local.name_prefix}-postgres-final-${formatdate("YYYYMMDDhhmmss", timestamp())}" : null

  # Performance Insights for query-level observability in production
  performance_insights_enabled          = var.environment == "prod"
  performance_insights_retention_period = var.environment == "prod" ? 7 : null

  tags = merge(local.common_tags, { Name = "${local.name_prefix}-postgres" })
}
