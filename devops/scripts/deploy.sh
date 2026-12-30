#!/usr/bin/env bash
# Runs on the EC2 server, after GitHub Actions has copied the files and the new .env
# to /opt/marketing-driver and logged in to GitHub Container Registry.
#   1. pull the images for IMAGE_TAG (from .env)
#   2. start the databases and wait until they're healthy
#   3. run the database migrations
#   4. start or update every service
#   5. wait until the API answers, then remove images older than a week
# Safe to run again by hand: ./scripts/deploy.sh
set -euo pipefail
cd "$(dirname "$0")/.."

compose() { docker compose -f docker-compose.prod.yml "$@"; }

tag=$(grep -E "^IMAGE_TAG=" .env | cut -d= -f2- | tr -d "'")
echo "==> Deploying ${tag}"

compose pull --quiet
compose up -d --wait postgres redis cache
compose run --rm migrate
compose up -d --remove-orphans

echo "==> Waiting for the API"
for attempt in $(seq 1 40); do
  if compose exec -T api python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)" >/dev/null 2>&1; then
    echo "==> API is up"
    break
  fi
  if [ "$attempt" -eq 40 ]; then
    echo "!! The API didn't come up. Its last log lines:"
    compose logs --tail=80 api
    exit 1
  fi
  sleep 3
done

echo "${tag}" >> deployed-tags.log
docker image prune -af --filter "until=168h" >/dev/null || true
compose ps
