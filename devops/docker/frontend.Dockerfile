# The frontend image: builds the dashboard, then serves it with nginx.
# Build context: frontend/. VITE_API_URL is where the browser finds the API
# (production: https://livetestingserver.com, which Caddy sends on to the API).
FROM node:24-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
# Only the source is copied, so a node_modules from your own machine can't break the build.
COPY index.html vite.config.js ./
COPY public ./public
COPY src ./src
ARG VITE_API_URL=http://localhost:8000
RUN npm run build

FROM nginx:stable-alpine
COPY --from=build /app/dist /usr/share/nginx/html
# Every page address goes to index.html, so refreshing /pipeline/... works.
# index.html is never cached (so a new deploy shows up at once); hashed assets are cached for a year.
COPY <<'NGINX' /etc/nginx/conf.d/default.conf
server {
  listen 80;
  root /usr/share/nginx/html;
  location / {
    try_files $uri /index.html;
  }
  location = /index.html {
    add_header Cache-Control "no-cache";
  }
  location /assets/ {
    add_header Cache-Control "public, max-age=31536000, immutable";
  }
}
NGINX
