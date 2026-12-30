"""All backend settings, read from environment variables or backend/.env.

Every field maps to an UPPER_CASE env var with the same name
(for example `openai_api_key` -> OPENAI_API_KEY). See backend/.env.example.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- App -------------------------------------------------------------
    app_name: str = "marketing-driver"
    environment: str = "development"  # development | production
    api_prefix: str = "/api"
    cors_origins: list[str] = ["http://localhost:5173"]
    public_base_url: str = "http://localhost:8000"  # used to build OAuth redirect URIs
    frontend_url: str = "http://localhost:5173"
    log_level: str = "INFO"

    # --- Security --------------------------------------------------------
    jwt_secret: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24
    token_encryption_key: str = ""  # Fernet key that encrypts saved platform tokens
    internal_api_key: str = ""  # ai-agents send this in X-Internal-Key to call /api/llm

    # --- Data and jobs ---------------------------------------------------
    store_backend: str = "memory"  # memory now; postgres once database/ is built
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/marketing_driver"
    redis_url: str = "redis://localhost:6379/0"  # the job queue
    cache_url: str = ""  # Redis for the cache (production: its own Redis); empty = in memory
    cache_ttl_hours: float = 6  # how long research lookups are reused; 0 turns caching off
    queue_enabled: bool = False  # False = run background jobs inside the API process
    ai_agents_path: str = "../ai-agents"
    ai_agents_media_dir: str = ""  # where agents save files when S3 isn't set (default: system temp folder)

    # --- LLM: text -------------------------------------------------------
    openai_api_key: str = ""
    openai_model: str = "gpt-6-sol"
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-5-6"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.8-flash"
    perplexity_api_key: str = ""
    perplexity_preset: str = "fast"  # Agent API preset; used when no model is set
    perplexity_model: str = ""  # optional, e.g. "perplexity/sonar"
    xai_api_key: str = ""
    grok_model: str = "grok-4.7"
    xai_base_url: str = "https://api.grok.com/v1"
    grok_search: str = "x,web"  # live search Grok may use by default: x, web, both, or empty for none

    # --- LLM: image ------------------------------------------------------
    openai_image_model: str = "gpt-image-2.6-sunburst"
    gemini_image_model: str = "gemini-3.1-flash-image"

    # --- LLM: video ------------------------------------------------------
    runwayml_api_secret: str = ""
    runway_model: str = "gen4.5"
    veo_model: str = ""  # required for Veo, see llm/providers/video/README.md
    google_cloud_project: str = ""  # set these two to call Veo through Vertex AI
    google_cloud_location: str = "us-central1"
    kling_api_key: str = ""
    kling_model: str = "kling-4.0"  # also kling-4.0-flash (faster, 720p) or kling-4.5-preview
    kling_base_url: str = "https://api-singapore.klingai.com"  # Kling's global endpoint
    kling_resolution: str = "1080p"  # 720p, 1080p or 4k

    # --- LLM: shared -----------------------------------------------------
    llm_timeout_seconds: float = 120.0
    llm_prices_file: str = ""  # optional JSON price table for cost estimates

    # --- Integrations: Google (YouTube, Search Console) ------------------
    google_client_id: str = ""
    google_client_secret: str = ""
    google_api_key: str = ""  # for public YouTube search without a user login

    # --- Integrations: Meta (Instagram, Facebook) ------------------------
    meta_app_id: str = ""
    meta_app_secret: str = ""
    instagram_app_id: str = ""
    instagram_app_secret: str = ""
    meta_graph_version: str = "v24.0"
    meta_webhook_verify_token: str = ""

    # --- Integrations: other platforms -----------------------------------
    tiktok_client_key: str = ""
    tiktok_client_secret: str = ""
    reddit_client_id: str = ""
    reddit_client_secret: str = ""
    reddit_user_agent: str = "marketing-driver/0.1"
    shopify_api_version: str = "2025-10"

    # --- Integrations: media ---------------------------------------------
    elevenlabs_api_key: str = ""
    elevenlabs_voice_id: str = ""
    elevenlabs_model: str = "eleven_multilingual_v2"
    openai_voice: str = "marin"  # backup voice when ElevenLabs isn't set up or fails
    openai_voice_model: str = "gpt-realtime-2.1-mini"
    heygen_api_key: str = ""
    heygen_avatar_id: str = ""  # default presenter; a brand profile's avatar_id wins
    heygen_engine: str = ""  # blank = HeyGen's default; or avatar_iv, heygen-avatar-6, heygen-avatar-6-turbo
    heygen_resolution: str = "1080p"  # 720p, 1080p or 4k
    sync_api_key: str = ""
    sync_model: str = "sync-3"
    sync_mode: str = "bounce"  # when video and voice lengths differ: bounce, loop, trim, cut_off, silence, remap
    pexels_api_key: str = ""
    openai_transcribe_model: str = ""  # required for captions; must support word timestamps

    # --- Storage ---------------------------------------------------------
    s3_bucket: str = ""
    s3_region: str = "ap-south-1"
    s3_endpoint_url: str = ""  # set for Cloudflare R2, MinIO, etc.
    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
