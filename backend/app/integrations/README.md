# integrations

Every outside platform or tool, one class each. Names match what agents list in their `connect.py` (e.g. `social.youtube`, `media.voice`).

| File | What it does |
| --- | --- |
| `base.py` | Shared types: `OAuthToken`, `PublishRequest`, `PublishResult`, errors, and the `Integration` / `SocialPlatform` base classes |
| `registry.py` | All 18 integrations by name. Short names work too (`youtube`, `shopify`) |

| Group | Built | Planned |
| --- | --- | --- |
| `social/` | YouTube, Instagram, TikTok, Facebook Pages | X, LinkedIn, Pinterest |
| `commerce/` | Shopify, WooCommerce | |
| `google/` | Search Console (+ shared Google login) | Google Trends |
| `sources/` | Reddit | |
| `media/` | Voice (ElevenLabs, OpenAI backup), AI avatar (HeyGen), lip sync (Sync), stock footage (Pexels), transcription (OpenAI) | |
| `storage/` | S3 / R2 / MinIO | |

## How accounts connect

- `oauth2`: the user clicks Connect, logs in on the platform, and comes back to `/api/integrations/{name}/callback`. The token is encrypted and saved per workspace, and refreshed automatically when it expires.
- `credentials`: the user types in keys (Shopify, WooCommerce), which are saved encrypted.
- `app`: keys set once in `.env` for the whole app (Reddit, ElevenLabs, HeyGen, Sync, Pexels, S3).

Planned integrations exist as files so the structure is complete. Calling them returns HTTP 501 "not built yet".
