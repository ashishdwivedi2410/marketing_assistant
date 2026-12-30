# caddy

`Caddyfile` puts HTTPS in front of the app on the live server:

- `https://livetestingserver.com/api/*` and `/health` go to the API
- everything else goes to the dashboard
- `www.livetestingserver.com` sends people to the main address
- security headers on every response

Caddy gets the certificate from Let's Encrypt the first time someone visits, and renews it by itself. That only works once the domain's DNS points at the server. The certificates live in the `caddy_data` volume, so keep that volume when you rebuild.

`DOMAIN` and `ACME_EMAIL` come from the server's `.env`.
