#!/usr/bin/env bash
# One-time setup for a fresh Ubuntu 24.04 EC2 server. Run it as the ubuntu user:
#   bash setup-ec2.sh
# It installs Docker, adds 2 GB of swap, creates /opt/marketing-driver, turns on automatic
# security updates, and schedules the nightly database backup to S3. Safe to run twice.
set -euo pipefail
APP_DIR=/opt/marketing-driver

echo "==> Docker Engine and the Compose plugin (Docker's official install script)"
if ! command -v docker >/dev/null 2>&1; then
  curl -fsSL https://get.docker.com | sudo sh
fi
sudo usermod -aG docker "$USER"
sudo systemctl enable --now docker

echo "==> 2 GB swap, so a big video render can't run the server out of memory"
if ! grep -q /swapfile <<< "$(sudo swapon --show)"; then
  sudo fallocate -l 2G /swapfile
  sudo chmod 600 /swapfile
  sudo mkswap /swapfile >/dev/null
  sudo swapon /swapfile
  grep -q "^/swapfile" /etc/fstab || echo "/swapfile none swap sw 0 0" | sudo tee -a /etc/fstab >/dev/null
fi

echo "==> App folder: ${APP_DIR}"
sudo mkdir -p "${APP_DIR}/caddy" "${APP_DIR}/scripts"
sudo chown -R "$USER:$USER" "${APP_DIR}"

echo "==> Automatic security updates"
sudo apt-get update -qq
sudo apt-get install -y -qq unattended-upgrades >/dev/null
sudo dpkg-reconfigure -f noninteractive unattended-upgrades

echo "==> Nightly database backup to S3 at 02:30 India time (21:00 UTC)"
( crontab -l 2>/dev/null | grep -v backup-db.sh || true
  echo "0 21 * * * ${APP_DIR}/scripts/backup-db.sh >> ${APP_DIR}/backup.log 2>&1" ) | crontab -

echo
echo "Done. Log out and back in once, so your user can run docker without sudo."
echo "Then push to main (or run the workflow in GitHub) to deploy."
