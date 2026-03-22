# Waypoint Visibility Dashboard — Deployment Guide

## Prerequisites

Install these tools before following any steps below:

| Tool | Minimum Version | Install |
|------|----------------|---------|
| AWS CLI | 2.x | https://docs.aws.amazon.com/cli/latest/userguide/install-cliv2.html |
| Terraform | 1.5+ | https://developer.hashicorp.com/terraform/downloads |
| Docker | 24.x | https://docs.docker.com/get-docker/ |
| Node.js | 20.x | https://nodejs.org/en/download |
| Python | 3.11+ | https://www.python.org/downloads/ |

Configure the AWS CLI with credentials that have permission to create ECS, RDS, S3, CloudFront, IAM, and Secrets Manager resources:

```bash
aws configure
# AWS Access Key ID: <your key>
# AWS Secret Access Key: <your secret>
# Default region name: us-east-1
# Default output format: json
```

---

## Local Development Setup

1. Copy environment files:

```bash
cp .env.example .env.local
cp backend/.env.example backend/.env.local
cp frontend/.env.example frontend/.env.local
```

2. Edit `.env.local` and fill in a local JWT secret and your Anthropic API key. Leave DATABASE_URL and REDIS_URL pointing at the docker-compose containers.

3. Start the local stack:

```bash
docker compose up --build
```

This starts PostgreSQL 15, Redis 7, and the FastAPI backend with hot-reload. The backend is available at http://localhost:8000.

4. Run database migrations:

```bash
cd backend
alembic upgrade head
```

5. Start the frontend dev server (in a separate terminal):

```bash
cd frontend
npm install
npm run dev
```

The frontend is available at http://localhost:5173. It proxies API calls to the backend via Vite's dev server proxy.

---

## Terraform Setup

### First-Time Initialization

1. Copy the example variable file:

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars
```

2. Edit `terraform.tfvars` with real values for your AWS account (VPC ID, subnet IDs, ECR repository URL).

3. Create an S3 bucket and DynamoDB table for Terraform remote state (one-time setup per environment):

```bash
# Replace <env> with dev, staging, or prod
aws s3 mb s3://waypoint-tfstate-<env> --region us-east-1
aws s3api put-bucket-versioning \
  --bucket waypoint-tfstate-<env> \
  --versioning-configuration Status=Enabled
aws dynamodb create-table \
  --table-name waypoint-tfstate-lock-<env> \
  --attribute-definitions AttributeName=LockID,AttributeType=S \
  --key-schema AttributeName=LockID,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST \
  --region us-east-1
```

4. Create a `backend-<env>.hcl` file (not committed to git):

```hcl
bucket         = "waypoint-tfstate-<env>"
key            = "waypoint/terraform.tfstate"
region         = "us-east-1"
dynamodb_table = "waypoint-tfstate-lock-<env>"
encrypt        = true
```

5. Initialize Terraform:

```bash
terraform init -backend-config=backend-<env>.hcl
```

### Apply Infrastructure

```bash
# Preview changes
terraform plan -var-file=terraform.tfvars

# Apply
terraform apply -var-file=terraform.tfvars
```

Terraform will output `alb_dns_name`, `cloudfront_distribution_domain`, `rds_endpoint`, `ecs_cluster_name`, and `s3_bucket_name` after a successful apply.

### Secrets Manager Setup

After the first `terraform apply`, create the required secrets in AWS Secrets Manager. These are referenced by the ECS task definition and are never stored in Terraform state or environment files.

```bash
ENV=dev   # or staging / prod

# Database URL (constructed from the RDS endpoint output)
aws secretsmanager create-secret \
  --name "waypoint/${ENV}/db-url" \
  --secret-string "postgresql://waypoint_admin:<password>@<rds_endpoint>:5432/waypoint_db"

# JWT signing key (generate a cryptographically random 64-byte key)
aws secretsmanager create-secret \
  --name "waypoint/${ENV}/jwt-secret" \
  --secret-string "$(openssl rand -hex 64)"

# Anthropic API key
aws secretsmanager create-secret \
  --name "waypoint/${ENV}/anthropic-api-key" \
  --secret-string "sk-ant-..."

# SAML IdP certificate (PEM-encoded public cert from Okta or Azure AD)
aws secretsmanager create-secret \
  --name "waypoint/${ENV}/saml-idp-cert" \
  --secret-string "$(cat /path/to/idp.crt)"

# SES SMTP credentials
aws secretsmanager create-secret \
  --name "waypoint/${ENV}/ses-smtp-username" \
  --secret-string "<ses_smtp_username>"

aws secretsmanager create-secret \
  --name "waypoint/${ENV}/ses-smtp-password" \
  --secret-string "<ses_smtp_password>"
```

---

## CI/CD Pipeline Overview

### ci.yml — Continuous Integration

Triggers on every push to `main` and every pull request targeting `main`.

| Job | What it does |
|-----|-------------|
| `backend-test` | Installs Python deps, runs ruff lint, mypy type check, and pytest (80%+ coverage required) |
| `frontend-test` | Installs Node deps, runs tsc type check, eslint, and vitest |
| `build` | Builds both Docker images using layer cache (runs only on push to main, not PRs) |

Pull requests are blocked from merging if either test job fails. Branch protection rules must be configured in the GitHub repository settings to enforce this.

### deploy.yml — Deployment Pipeline

Triggered manually via `workflow_dispatch` with an `environment` input (`staging` or `production`).

| Job | What it does |
|-----|-------------|
| `build-push` | Builds and pushes backend + frontend Docker images to ECR, tagged with the Git SHA |
| `deploy-backend` | Downloads the current ECS task definition, updates the container image, registers the new revision, and deploys it |
| `deploy-frontend` | Builds the frontend bundle, syncs it to S3 (hashed assets with long TTL, HTML with no-cache), then invalidates the CloudFront distribution |

#### Required GitHub Secrets (per environment)

Configure these in GitHub Settings > Environments > `staging` / `production`:

| Secret | Description |
|--------|-------------|
| `AWS_ACCESS_KEY_ID` | IAM user with ECR push and ECS deploy permissions |
| `AWS_SECRET_ACCESS_KEY` | Corresponding secret |
| `VITE_API_BASE_URL` | Full URL of the backend API (e.g., `https://api.waypoint.swa.com/api/v1`) |
| `CLOUDFRONT_DISTRIBUTION_ID` | From Terraform output `cloudfront_distribution_id` |

---

## Manual Deployment Steps

Use these steps if GitHub Actions is unavailable.

### Manual Backend Deployment

```bash
# 1. Authenticate to ECR
aws ecr get-login-password --region us-east-1 | \
  docker login --username AWS --password-stdin \
  <account_id>.dkr.ecr.us-east-1.amazonaws.com

# 2. Build and push the backend image
IMAGE_TAG=$(git rev-parse --short HEAD)
ECR_URL=<account_id>.dkr.ecr.us-east-1.amazonaws.com/waypoint-backend

docker build -t ${ECR_URL}:${IMAGE_TAG} ./backend
docker push ${ECR_URL}:${IMAGE_TAG}

# 3. Force ECS to pull the new image
# (The task definition already references :latest or update it manually)
ENV=dev   # or prod
aws ecs update-service \
  --cluster waypoint-${ENV}-cluster \
  --service waypoint-${ENV}-backend \
  --force-new-deployment \
  --region us-east-1
```

### Manual Frontend Deployment

```bash
ENV=dev   # or prod
BUCKET=waypoint-${ENV}-frontend-assets
DISTRIBUTION_ID=<cloudfront_distribution_id>

# Build the frontend
cd frontend
VITE_API_BASE_URL=https://api.waypoint.swa.com/api/v1 npm run build

# Sync assets (immutable, long TTL)
aws s3 sync dist/assets s3://${BUCKET}/assets \
  --cache-control "public,max-age=31536000,immutable" --delete

# Sync HTML (no-cache)
aws s3 sync dist s3://${BUCKET} \
  --exclude "assets/*" \
  --cache-control "no-cache,no-store,must-revalidate" --delete

# Invalidate CloudFront
aws cloudfront create-invalidation \
  --distribution-id ${DISTRIBUTION_ID} \
  --paths "/*"
```

---

## Rollback Procedures

### Backend Rollback

ECS keeps previous task definition revisions. To roll back to the last known-good revision:

```bash
ENV=dev   # or prod

# List recent task definition revisions
aws ecs list-task-definitions \
  --family-prefix waypoint-${ENV}-backend \
  --sort DESC \
  --query 'taskDefinitionArns[:5]'

# Roll back to a specific revision (e.g., revision 42)
aws ecs update-service \
  --cluster waypoint-${ENV}-cluster \
  --service waypoint-${ENV}-backend \
  --task-definition waypoint-${ENV}-backend:42 \
  --region us-east-1

# Wait for the service to stabilize
aws ecs wait services-stable \
  --cluster waypoint-${ENV}-cluster \
  --services waypoint-${ENV}-backend \
  --region us-east-1
```

### Frontend Rollback

S3 bucket versioning is enabled. To restore a previous version of a file:

```bash
BUCKET=waypoint-prod-frontend-assets

# List versions of index.html
aws s3api list-object-versions \
  --bucket ${BUCKET} \
  --prefix index.html \
  --query 'Versions[*].{VersionId:VersionId,LastModified:LastModified}'

# Restore a specific version
aws s3api copy-object \
  --bucket ${BUCKET} \
  --copy-source "${BUCKET}/index.html?versionId=<version_id>" \
  --key index.html \
  --cache-control "no-cache,no-store,must-revalidate"

# Invalidate CloudFront after restore
aws cloudfront create-invalidation \
  --distribution-id <distribution_id> \
  --paths "/index.html"
```

For a full frontend rollback (all files), re-run the deploy workflow targeting the previous Git SHA by checking out that commit and running the deployment steps manually.

### Database Rollback (Alembic)

```bash
cd backend

# Check current migration head
alembic current

# Roll back one revision
alembic downgrade -1

# Roll back to a specific revision
alembic downgrade <revision_id>
```

Always snapshot the RDS instance before running a downgrade in production:

```bash
aws rds create-db-snapshot \
  --db-instance-identifier waypoint-prod-postgres \
  --db-snapshot-identifier waypoint-prod-pre-rollback-$(date +%Y%m%d%H%M%S)
```
