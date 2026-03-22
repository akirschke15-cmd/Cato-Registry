terraform {
  required_version = ">= 1.5"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = ">= 5.0"
    }
  }

  # Remote state — configure bucket and key per environment before init
  backend "s3" {
    # Values are supplied via -backend-config flags or a backend config file:
    #   terraform init -backend-config=backend-dev.hcl
    #
    # backend-dev.hcl example:
    #   bucket         = "waypoint-tfstate-dev"
    #   key            = "waypoint/terraform.tfstate"
    #   region         = "us-east-1"
    #   dynamodb_table = "waypoint-tfstate-lock-dev"
    #   encrypt        = true
  }
}

provider "aws" {
  region = var.aws_region

  default_tags {
    tags = {
      Project     = "Waypoint"
      ManagedBy   = "Terraform"
      Environment = var.environment
    }
  }
}
