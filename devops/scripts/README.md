# scripts

| Script | Where it runs | What it does |
| --- | --- | --- |
| `setup-ec2.sh` | On a fresh server, once | Installs Docker, adds 2 GB swap, creates `/opt/marketing-driver`, turns on automatic security updates, schedules the nightly backup |
| `write_env.py` | In GitHub Actions | Builds the server's `.env` from GitHub Secrets and Variables, for the names listed in `backend/.env.example` and `../env/production.env.example`. It checks required values and passwords, and writes the file readable by its owner only |
| `deploy.sh` | On the server, every deploy | Pulls the new images, starts the databases, runs migrations, updates every service, waits until the API answers, and removes images older than a week. Safe to run again by hand |
| `check_keys.py` | In GitHub Actions (or on your machine) | Tests every AI and platform key with a small, safe request and shows a table: works, failed, check, or not set. Run it from the Actions tab ("Check API keys") |
| `backup-db.sh` | On the server, every night | Dumps Postgres and uploads it to `s3://<bucket>/backups/`, using the server's IAM role (no AWS keys) |

GitHub Actions copies `deploy.sh` and `backup-db.sh` to `/opt/marketing-driver/scripts/` on every deploy.