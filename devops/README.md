# devops

Everything for running marketing-driver in Docker: on your own machine, and on the live server at **https://livetestingserver.com** (AWS EC2). Files are stored in AWS S3, and Redis runs the job queue and a cache.

| Path | What it is |
| --- | --- |
| `docker-compose.yml` | The whole app on your machine: `docker compose -f devops/docker-compose.yml up --build` |
| `docker-compose.prod.yml` | The live server: Caddy (HTTPS), frontend, API, worker, migrations, Postgres, Redis (queue), Redis (cache) |
| `docker/` | The two Dockerfiles (backend and frontend), used both locally and by GitHub Actions |
| `caddy/Caddyfile` | HTTPS for livetestingserver.com; `/api` goes to the backend, everything else to the dashboard |
| `env/production.env.example` | The deploy-only settings (domain, passwords, S3 bucket) and which ones are required |
| `scripts/` | `setup-ec2.sh` (once), `deploy.sh` (every deploy), `backup-db.sh` (nightly), `write_env.py` (builds the server's `.env`), `check_keys.py` (tests your keys) |
| `aws/` | The IAM policy for the server and the S3 lifecycle rule |
| `tests/` | Checks for `write_env.py` and `check_keys.py` (run by GitHub Actions) |
| `../.github/workflows/deploy.yml` | Tests, image builds and deploys |
| `../.github/workflows/check-keys.yml` | Tests all your API keys when you run it by hand (see "Check your keys") |

The two workflows are the only files outside this folder, because GitHub only reads workflows from `.github/workflows/`.

## How it fits together

```
You push to main
   │
GitHub Actions (.github/workflows/deploy.yml)
   1. Tests: backend, agents, frontend build, this folder's checks
   2. Builds the backend and frontend images → GitHub Container Registry (ghcr.io), tagged with the commit
   3. Builds the server's .env from your GitHub Secrets and Variables, copies it and this folder's files over SSH
   4. Runs scripts/deploy.sh on the server, then checks https://livetestingserver.com/health
   │
EC2 server, /opt/marketing-driver
   Caddy :443 (Let's Encrypt certificate, renews by itself)
     ├─ /api/* and /health → api (FastAPI, 2 processes)
     └─ everything else    → frontend (nginx serving the dashboard)
   worker (the 30 agents, posting, stats) ── redis (job queue: saved to disk, never drops jobs)
   api + worker ─────────────────────────── cache (Redis in memory: drops the least-used entries when full)
   postgres (data on the server's disk; nightly backup to S3)
   │
S3 bucket (private): videos, voiceovers, covers, database backups
   The server reaches it through its IAM role, so no AWS keys exist anywhere.
```

### Where your API keys live

- **In GitHub Secrets.** Only GitHub Actions can use them, and nobody can read them back once they're saved.
- **On the server, in one file:** `/opt/marketing-driver/.env`. Only the `ubuntu` user can read it. Each deploy writes it fresh from your secrets.
- **Never** in git, in the Docker images, or in the build logs (the logs list setting names, never values).

`scripts/write_env.py` only passes names that appear in `backend/.env.example` or `env/production.env.example`. So the deploy-only secrets (`EC2_SSH_KEY` and the like) never reach the server.

## Set up once

You'll need the AWS console (or AWS CLI), your domain's DNS settings, and the GitHub repository's settings. Keep everything in one AWS region; these steps use **Asia Pacific (Mumbai), `ap-south-1`**.

### 1. S3 bucket

1. Create a bucket in `ap-south-1`. The name must be unique across AWS, for example `marketing-driver-files-<your-name>`.
2. Leave **Block all public access** on. The dashboard and the platforms get short-lived signed links instead.
3. Leave default encryption on (SSE-S3).
4. Add the lifecycle rule. It deletes database backups after 30 days and cleans up failed uploads:
   ```bash
   aws s3api put-bucket-lifecycle-configuration --bucket YOUR-BUCKET-NAME \
     --lifecycle-configuration file://devops/aws/s3-lifecycle.json
   ```
   Or in the console: bucket → Management → Create lifecycle rule.

### 2. IAM role for the server

1. IAM → Roles → Create role → Trusted entity: **AWS service**, use case **EC2**. Skip the managed policies.
2. Name it `marketing-driver-ec2` and create it.
3. Open the role → Add permissions → **Create inline policy** → JSON. Paste `aws/ec2-s3-policy.json`, with `YOUR-BUCKET-NAME` replaced in both places.

The role can only read, write and delete files in that one bucket.

### 3. EC2 server

1. Launch an instance:
   - **Ubuntu Server 24.04 LTS** in `ap-south-1`.
   - **t3.medium** or bigger (2 vCPU, 4 GB RAM), because the worker renders videos with ffmpeg.
   - A **30 GB gp3** disk.
   - Your own key pair, so you can log in.
2. Security group, inbound:
   - **22** (SSH) from anywhere. GitHub Actions connects from changing addresses, and the server only accepts keys, never passwords.
   - **80** and **443** TCP from anywhere.
   - **443** UDP from anywhere (HTTP/3). Optional.
3. Advanced details → **IAM instance profile**: `marketing-driver-ec2`.
4. Advanced details → **Metadata**:
   - Version: **V2 only**.
   - **Response hop limit: 2**. Docker containers reach the IAM role one network hop further away than the server itself. With hop limit 1, S3 uploads fail with "Unable to locate credentials".

   For an instance you've already launched:
   ```bash
   aws ec2 modify-instance-metadata-options --instance-id i-XXXXXXXX \
     --http-tokens required --http-put-response-hop-limit 2 --http-endpoint enabled
   ```
5. EC2 → Elastic IPs → Allocate, then associate it with the instance, so the address never changes.

### 4. Domain

At your domain registrar or DNS host, add two records:

| Type | Name | Value |
| --- | --- | --- |
| A | `livetestingserver.com` (often written `@`) | the Elastic IP |
| A | `www` | the Elastic IP |

If you don't want `www`, skip that record and delete the `www.{$DOMAIN}` block in `caddy/Caddyfile`. Check that DNS works with `dig +short livetestingserver.com`: it should print the Elastic IP. Caddy can only get the certificate once this works.

### 5. Prepare the server

From the repo folder on your computer:
```bash
scp -i your-key.pem devops/scripts/setup-ec2.sh ubuntu@livetestingserver.com:~
ssh -i your-key.pem ubuntu@livetestingserver.com 'bash setup-ec2.sh'
```
This does five things:
- installs Docker
- adds 2 GB of swap
- creates `/opt/marketing-driver`
- turns on automatic security updates
- schedules the nightly backup

### 6. A deploy key for GitHub Actions

Make a key pair that's only for deploys:
```bash
ssh-keygen -t ed25519 -f deploy_key -N "" -C "github-actions-deploy"
cat deploy_key.pub | ssh -i your-key.pem ubuntu@livetestingserver.com 'cat >> ~/.ssh/authorized_keys'
ssh-keyscan -H livetestingserver.com > known_hosts.txt
```
`deploy_key` goes into the `EC2_SSH_KEY` secret and `known_hosts.txt` into `EC2_KNOWN_HOSTS`. After you've saved both, delete the files from your computer.

### 7. GitHub Secrets and Variables

In the repository: **Settings → Secrets and variables → Actions**. Use **Secrets** for anything private and **Variables** for plain settings. A secret wins if both exist.

**Secrets for the deploy:**

| Secret | Value |
| --- | --- |
| `EC2_HOST` | `livetestingserver.com` (or the Elastic IP) |
| `EC2_USER` | `ubuntu`. Optional; this is the default |
| `EC2_SSH_KEY` | The whole `deploy_key` file, including the BEGIN and END lines |
| `EC2_KNOWN_HOSTS` | The contents of `known_hosts.txt`. Without it, the deploy trusts whatever server answers and shows a warning |

**Secrets the app needs:**

| Secret | How to make it |
| --- | --- |
| `JWT_SECRET` | `openssl rand -hex 32` |
| `TOKEN_ENCRYPTION_KEY` | `python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`. Don't change it later: it encrypts the saved platform logins |
| `POSTGRES_PASSWORD` | `openssl rand -hex 24`. Don't change it after the first deploy: the database is created with it |

**Your API keys (Secrets).** Add the ones you have, using exactly these names:
- AI models: `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`, `PERPLEXITY_API_KEY`, `XAI_API_KEY`, `KLING_API_KEY`, `RUNWAYML_API_SECRET`
- Media: `HEYGEN_API_KEY`, `SYNC_API_KEY`, `ELEVENLABS_API_KEY`, `PEXELS_API_KEY`
- Platforms, as you set them up: `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_API_KEY`, `META_APP_ID`, `META_APP_SECRET`, `INSTAGRAM_APP_ID`, `INSTAGRAM_APP_SECRET`, `META_WEBHOOK_VERIFY_TOKEN`, `TIKTOK_CLIENT_KEY`, `TIKTOK_CLIENT_SECRET`, `REDDIT_CLIENT_ID`, `REDDIT_CLIENT_SECRET`

**Variables:**

| Variable | Value |
| --- | --- |
| `ACME_EMAIL` | Your email. Let's Encrypt writes to it if a certificate can't be renewed |
| `S3_BUCKET` | Your bucket's name |
| `S3_REGION` | `ap-south-1`. Optional; this is the default |
| `HEYGEN_AVATAR_ID` | Your HeyGen presenter |
| `DOMAIN` | Optional. Defaults to `livetestingserver.com` |

You can also set any other name from `backend/.env.example`, such as `GROK_MODEL`, `KLING_MODEL`, `ELEVENLABS_VOICE_ID` or `CACHE_TTL_HOURS`.

With the GitHub CLI it's quicker. Each command asks for the value, so it doesn't end up in your shell history:
```bash
gh secret set OPENAI_API_KEY
gh variable set S3_BUCKET --body marketing-driver-files-yourname
```

### 8. Check your keys

Before the first deploy, go to **Actions → Check API keys → Run workflow**. It tests every key with a small, safe request:
- one tiny message to each AI text model, costing well under one US cent in total
- look-ups for everything else
- an SSH login to the server with the deploy key

Nothing is posted, rendered or uploaded. When it finishes, open the run to see a table:

| Mark | Meaning |
| --- | --- |
| ✅ works | The key is good |
| ❌ failed | The key is wrong, or a model name, avatar ID or setting doesn't exist. The details say which. The run fails |
| 🟡 check | The key looks right, but something needs a look (for example, Reddit often blocks GitHub's machines, or the site isn't deployed yet) |
| ⚪ not set | You haven't added that secret. That's fine for anything you don't use |

Pick "ai", "media", "platforms" or "deploy" to test just one group. Run it again any time you add or change a key. To test the keys in your own `backend/.env` instead: `python devops/scripts/check_keys.py`.

### 9. First deploy

Push to `main`, or go to the **Actions** tab → **Test and deploy** → **Run workflow**. You'll see three jobs: Tests → Build images → Deploy to EC2. The first deploy takes a few minutes, because the server downloads the images and Caddy fetches the certificate.

Then open **https://livetestingserver.com** and create your account.

### 10. Platform logins

In each platform's developer console, set the login redirect URL to:
```
https://livetestingserver.com/api/integrations/<platform>/callback
```
`<platform>` is `youtube`, `instagram`, `facebook`, `tiktok` or `search_console`. Meta webhooks go to `https://livetestingserver.com/api/webhooks/meta`.

## Everyday

| To do this | Do this |
| --- | --- |
| Deploy | Push to `main` |
| Roll back | Actions → Test and deploy → Run workflow → enter the commit SHA of an earlier good build. Builds are listed in the Actions history, and on the server in `/opt/marketing-driver/deployed-tags.log` |
| Change a key | Update the GitHub Secret, then re-run the latest deploy (open it in Actions → Re-run all jobs). The API and worker restart with the new value |
| See what's running | `cd /opt/marketing-driver && docker compose -f docker-compose.prod.yml ps` |
| Watch the agents | `docker compose -f docker-compose.prod.yml logs -f worker` |
| Restart the API | `docker compose -f docker-compose.prod.yml restart api` |
| Back up now | `./scripts/backup-db.sh` (it also runs every night at 02:30 India time) |
| Clear the cache | `docker compose -f docker-compose.prod.yml exec cache redis-cli FLUSHALL` |

### The cache

Redis keeps recent research lookups so the same search isn't paid for twice:
- YouTube searches, Reddit posts and the research agents' answers are reused for 6 hours.
- Pexels footage searches are reused for 24 hours.
- Competitors' YouTube videos are reused for 1 hour, because 24h Watch measures how fast their views grow.

Change the 6 hours with the `CACHE_TTL_HOURS` variable, or set it to `0` to turn the cache off. The cache has its own Redis container, separate from the job queue. When it fills up (256 MB), it drops the least-used entries without touching queued jobs. If the cache stops working, lookups simply run normally.

If you change an agent's model on the Settings page, the change shows up once that agent's cached answer expires. To see it straight away, clear the cache.

### Restore a backup

```bash
cd /opt/marketing-driver
aws_cli() { docker run --rm -i -e AWS_DEFAULT_REGION=ap-south-1 amazon/aws-cli "$@"; }
aws_cli s3 ls s3://YOUR-BUCKET-NAME/backups/                # pick a file
docker compose -f docker-compose.prod.yml stop api worker
docker compose -f docker-compose.prod.yml exec -T postgres psql -U postgres \
  -c "DROP DATABASE marketing_driver" -c "CREATE DATABASE marketing_driver"
aws_cli s3 cp s3://YOUR-BUCKET-NAME/backups/FILE.sql.gz - | gunzip \
  | docker compose -f docker-compose.prod.yml exec -T postgres psql -U postgres -d marketing_driver
docker compose -f docker-compose.prod.yml start api worker
```

## If something's wrong

| What you see | What to check |
| --- | --- |
| The deploy stops with "X is required" | Add that GitHub Secret or Variable (step 7) |
| You're not sure a key is right | Run **Actions → Check API keys** (step 8) |
| `Permission denied (publickey)` | `deploy_key.pub` isn't in the server's `~/.ssh/authorized_keys`, or `EC2_USER` is wrong |
| The site doesn't load, or there's a certificate error | DNS doesn't point at the Elastic IP yet (`dig +short livetestingserver.com`). Run `docker compose -f docker-compose.prod.yml logs caddy`. After fixing DNS: `docker compose -f docker-compose.prod.yml restart caddy` |
| 502 Bad Gateway | The API isn't running: `docker compose -f docker-compose.prod.yml logs --tail=100 api` |
| S3 "AccessDenied" or "Unable to locate credentials" | Is the IAM role attached (step 3.3)? Is the metadata hop limit 2 (step 3.4)? Does the policy name your bucket? |
| The server is slow, or the worker restarts during renders | It's running out of memory. Move to a bigger instance (t3.large), or run fewer videos at once |

## Safety notes

- Postgres and both Redis containers have no public ports. Of the containers, only Caddy (80 and 443) faces the internet.
- The backend runs as a non-root user in its container. Its image holds code only, never a `.env` file.
- The server logs in to GitHub Container Registry only during a deploy, with that run's temporary token, and logs out again.
- For extra safety later, you can close port 22 and deploy through AWS Systems Manager instead of SSH.