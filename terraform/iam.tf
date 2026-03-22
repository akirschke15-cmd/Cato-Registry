# ─────────────────────────────────────────────
# ECS Task Execution Role
# Used by the ECS control plane to pull images from ECR and write logs to CloudWatch.
# The task itself does NOT use this role at runtime.
# ─────────────────────────────────────────────

data "aws_iam_policy_document" "ecs_execution_assume" {
  statement {
    sid     = "AllowECSTasksToAssume"
    effect  = "Allow"
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["ecs-tasks.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "ecs_execution" {
  name               = "${local.name_prefix}-ecs-execution-role"
  assume_role_policy = data.aws_iam_policy_document.ecs_execution_assume.json
  description        = "ECS task execution role: ECR pull + CloudWatch log write"

  tags = local.common_tags
}

# AWS-managed policy covers ECR auth, image pull, and basic CloudWatch log creation
resource "aws_iam_role_policy_attachment" "ecs_execution_managed" {
  role       = aws_iam_role.ecs_execution.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
}

# Additional policy: allow the execution role to fetch secrets from Secrets Manager
# so task definitions can reference secret ARNs without embedding credentials
data "aws_iam_policy_document" "ecs_execution_secrets" {
  statement {
    sid    = "ReadWaypointSecrets"
    effect = "Allow"

    actions = [
      "secretsmanager:GetSecretValue",
    ]

    # Scope to Waypoint secrets only — not the entire account
    resources = [
      "arn:aws:secretsmanager:${var.aws_region}:${data.aws_caller_identity.current.account_id}:secret:waypoint/${var.environment}/*"
    ]
  }

  statement {
    sid    = "DecryptSecretsKMS"
    effect = "Allow"

    actions = [
      "kms:Decrypt",
    ]

    # Allow decryption of the default aws/secretsmanager key
    resources = ["*"]

    condition {
      test     = "StringEquals"
      variable = "kms:ViaService"
      values   = ["secretsmanager.${var.aws_region}.amazonaws.com"]
    }
  }
}

resource "aws_iam_role_policy" "ecs_execution_secrets" {
  name   = "${local.name_prefix}-ecs-execution-secrets"
  role   = aws_iam_role.ecs_execution.id
  policy = data.aws_iam_policy_document.ecs_execution_secrets.json
}

# ─────────────────────────────────────────────
# ECS Task Role
# Assigned to the running container. Grants only the permissions the
# application code needs at runtime — Secrets Manager, SES, and S3.
# ─────────────────────────────────────────────

data "aws_iam_policy_document" "ecs_task_assume" {
  statement {
    sid     = "AllowECSTasksToAssume"
    effect  = "Allow"
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["ecs-tasks.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "ecs_task" {
  name               = "${local.name_prefix}-ecs-task-role"
  assume_role_policy = data.aws_iam_policy_document.ecs_task_assume.json
  description        = "ECS task role: runtime permissions for Waypoint backend container"

  tags = local.common_tags
}

data "aws_iam_policy_document" "ecs_task_permissions" {
  # Secrets Manager — read Waypoint secrets at runtime (e.g., SAML cert, Slack webhook)
  statement {
    sid    = "ReadWaypointSecrets"
    effect = "Allow"

    actions = [
      "secretsmanager:GetSecretValue",
      "secretsmanager:DescribeSecret",
    ]

    resources = [
      "arn:aws:secretsmanager:${var.aws_region}:${data.aws_caller_identity.current.account_id}:secret:waypoint/${var.environment}/*"
    ]
  }

  # SES — send transactional and alert emails
  statement {
    sid    = "SendSESEmails"
    effect = "Allow"

    actions = [
      "ses:SendEmail",
      "ses:SendRawEmail",
      "ses:SendTemplatedEmail",
    ]

    # SES resources are not ARN-scoped the same way; restrict by condition below
    resources = ["*"]

    condition {
      test     = "StringEquals"
      variable = "ses:FromAddress"
      values   = ["waypoint-alerts@swa.com"]
    }
  }

  # S3 — read frontend assets if the backend ever needs to serve signed URLs
  # (e.g., for downloadable report exports)
  statement {
    sid    = "ReadFrontendS3"
    effect = "Allow"

    actions = [
      "s3:GetObject",
      "s3:ListBucket",
    ]

    resources = [
      aws_s3_bucket.frontend.arn,
      "${aws_s3_bucket.frontend.arn}/*",
    ]
  }

  # CloudWatch — write structured application metrics
  statement {
    sid    = "WriteCloudWatchMetrics"
    effect = "Allow"

    actions = [
      "cloudwatch:PutMetricData",
    ]

    resources = ["*"]

    condition {
      test     = "StringEquals"
      variable = "cloudwatch:namespace"
      values   = ["Waypoint/${var.environment}"]
    }
  }

  # KMS — decrypt secrets fetched at runtime
  statement {
    sid    = "DecryptSecretsKMS"
    effect = "Allow"

    actions = ["kms:Decrypt"]

    resources = ["*"]

    condition {
      test     = "StringEquals"
      variable = "kms:ViaService"
      values   = ["secretsmanager.${var.aws_region}.amazonaws.com"]
    }
  }
}

resource "aws_iam_role_policy" "ecs_task_permissions" {
  name   = "${local.name_prefix}-ecs-task-permissions"
  role   = aws_iam_role.ecs_task.id
  policy = data.aws_iam_policy_document.ecs_task_permissions.json
}
