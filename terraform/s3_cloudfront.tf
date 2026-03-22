# ─────────────────────────────────────────────
# S3 Bucket — Frontend Static Assets
# ─────────────────────────────────────────────

resource "aws_s3_bucket" "frontend" {
  bucket = "${local.name_prefix}-frontend-assets"

  tags = merge(local.common_tags, { Name = "${local.name_prefix}-frontend-assets" })
}

# Block all public access — CloudFront uses OAC, not bucket policies with public URLs
resource "aws_s3_bucket_public_access_block" "frontend" {
  bucket = aws_s3_bucket.frontend.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# Encrypt objects at rest
resource "aws_s3_bucket_server_side_encryption_configuration" "frontend" {
  bucket = aws_s3_bucket.frontend.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

# Versioning — lets us roll back frontend deployments without a re-upload
resource "aws_s3_bucket_versioning" "frontend" {
  bucket = aws_s3_bucket.frontend.id

  versioning_configuration {
    status = "Enabled"
  }
}

# ─────────────────────────────────────────────
# Origin Access Control (OAC)
# OAC is the successor to OAI and signs requests from CloudFront to S3
# ─────────────────────────────────────────────

resource "aws_cloudfront_origin_access_control" "frontend" {
  name                              = "${local.name_prefix}-frontend-oac"
  description                       = "OAC for Waypoint ${var.environment} frontend S3 bucket"
  origin_access_control_origin_type = "s3"
  signing_behavior                  = "always"
  signing_protocol                  = "sigv4"
}

# S3 bucket policy — allow CloudFront OAC to GetObject, deny everything else
data "aws_iam_policy_document" "frontend_s3" {
  statement {
    sid    = "AllowCloudFrontOAC"
    effect = "Allow"

    principals {
      type        = "Service"
      identifiers = ["cloudfront.amazonaws.com"]
    }

    actions   = ["s3:GetObject"]
    resources = ["${aws_s3_bucket.frontend.arn}/*"]

    condition {
      test     = "StringEquals"
      variable = "AWS:SourceArn"
      values   = [aws_cloudfront_distribution.frontend.arn]
    }
  }
}

resource "aws_s3_bucket_policy" "frontend" {
  bucket = aws_s3_bucket.frontend.id
  policy = data.aws_iam_policy_document.frontend_s3.json

  depends_on = [aws_s3_bucket_public_access_block.frontend]
}

# ─────────────────────────────────────────────
# CloudFront Distribution
# ─────────────────────────────────────────────

resource "aws_cloudfront_distribution" "frontend" {
  enabled             = true
  is_ipv6_enabled     = true
  comment             = "Waypoint ${var.environment} frontend"
  default_root_object = "index.html"
  price_class         = "PriceClass_100" # US, Canada, Europe — lowest cost for SWA internal tool

  # Custom domain alias when provided; otherwise the default CloudFront domain is used
  aliases = var.domain_name != "" ? [var.domain_name] : []

  origin {
    domain_name              = aws_s3_bucket.frontend.bucket_regional_domain_name
    origin_id                = "S3-${aws_s3_bucket.frontend.id}"
    origin_access_control_id = aws_cloudfront_origin_access_control.frontend.id
  }

  default_cache_behavior {
    target_origin_id       = "S3-${aws_s3_bucket.frontend.id}"
    viewer_protocol_policy = "redirect-to-https"
    allowed_methods        = ["GET", "HEAD", "OPTIONS"]
    cached_methods         = ["GET", "HEAD"]
    compress               = true

    # Use CachingOptimized managed policy — appropriate for immutable static assets
    cache_policy_id = "658327ea-f89d-4fab-a63d-7e88639e58f6"

    # TLS 1.2 minimum enforced via viewer certificate below
  }

  # SPA routing: 404s from S3 (missing files) → serve index.html so React Router handles the path
  custom_error_response {
    error_code            = 404
    response_page_path    = "/index.html"
    response_code         = 200
    error_caching_min_ttl = 300
  }

  # Also handle 403 (S3 returns 403 for missing keys with OAC) → index.html
  custom_error_response {
    error_code            = 403
    response_page_path    = "/index.html"
    response_code         = 200
    error_caching_min_ttl = 300
  }

  viewer_certificate {
    # When a custom domain is provided, use the ACM certificate for it.
    # Otherwise fall back to the default CloudFront certificate.
    acm_certificate_arn      = var.domain_name != "" ? data.aws_acm_certificate.cloudfront[0].arn : null
    cloudfront_default_certificate = var.domain_name == ""
    ssl_support_method       = var.domain_name != "" ? "sni-only" : null
    minimum_protocol_version = var.domain_name != "" ? "TLSv1.2_2021" : "TLSv1"
  }

  restrictions {
    geo_restriction {
      restriction_type = "none"
    }
  }

  tags = local.common_tags
}

# ACM certificate for CloudFront — must be in us-east-1 regardless of the stack region
# Only provisioned when a custom domain is specified
data "aws_acm_certificate" "cloudfront" {
  count    = var.domain_name != "" ? 1 : 0
  provider = aws.us_east_1

  domain      = var.domain_name
  statuses    = ["ISSUED"]
  most_recent = true
}

# CloudFront certificates must always be in us-east-1
provider "aws" {
  alias  = "us_east_1"
  region = "us-east-1"
}
