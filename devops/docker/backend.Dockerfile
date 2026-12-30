# The backend image: API, worker, the 30 agents and the database migrations.
# Build context: backend/. Extra build contexts: ai-agents=ai-agents/, database=database/.
# (devops/docker-compose.yml and the GitHub Actions workflow pass these for you.)
FROM python:3.13-slim

# ffmpeg renders the videos. fonts-liberation gives the captions a font (it stands in for Arial).
RUN apt-get update \
 && apt-get install -y --no-install-recommends ffmpeg fonts-liberation \
 && rm -rf /var/lib/apt/lists/*

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

# Same layout as the repo: the backend finds ../ai-agents and ../database from here.
WORKDIR /app/backend
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Only code is copied, so backend/.env (your keys) can never end up in the image.
COPY app ./app
COPY --from=ai-agents . /app/ai-agents
COPY --from=database . /app/database

RUN useradd --create-home --uid 1000 app && mkdir -p /data/media && chown app /data/media
USER app

EXPOSE 8000
# --proxy-headers: trust Caddy's X-Forwarded-* headers (only Caddy can reach this port).
# WEB_CONCURRENCY sets how many API processes run (production sets 2).
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*"]
