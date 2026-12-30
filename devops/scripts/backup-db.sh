#!/usr/bin/env bash
# Dumps the Postgres database and uploads it to s3://$S3_BUCKET/backups/.
# setup-ec2.sh runs it every night. It uses the official AWS CLI image with the EC2
# instance's IAM role, so no AWS keys are stored on the server. S3 deletes backups after
# 30 days (devops/aws/s3-lifecycle.json).
# Run it by hand any time: ./scripts/backup-db.sh
set -euo pipefail
cd "$(dirname "$0")/.."

setting() { grep -E "^$1=" .env | cut -d= -f2- | tr -d "'"; }
bucket=$(setting S3_BUCKET)
region=$(setting S3_REGION)
region=${region:-ap-south-1}
[ -n "$bucket" ] || { echo "S3_BUCKET isn't set in .env"; exit 1; }

name="backups/marketing_driver-$(date -u +%Y-%m-%d-%H%M).sql.gz"
docker compose -f docker-compose.prod.yml exec -T postgres pg_dump -U postgres --no-owner marketing_driver \
  | gzip \
  | docker run --rm -i -e AWS_DEFAULT_REGION="$region" amazon/aws-cli \
      s3 cp - "s3://${bucket}/${name}" --sse AES256 --only-show-errors
echo "$(date -u '+%Y-%m-%d %H:%M') saved s3://${bucket}/${name}"
