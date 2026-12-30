from fastapi import APIRouter

from app.api.routes import agents, analytics, approval, auth, integrations, llm, media, pipeline, settings, webhooks

api_router = APIRouter()
for module in (auth, settings, agents, llm, pipeline, media, approval, integrations, analytics, webhooks):
    api_router.include_router(module.router)
