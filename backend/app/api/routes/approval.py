"""Approval Desk: approve, reject, or ask for changes before anything is posted."""

from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.api.deps import current_user, get_services
from app.services import approval_service
from app.services.container import Services

router = APIRouter(prefix="/approval", tags=["approval"])


class ReasonIn(BaseModel):
    reason: str = Field(min_length=1, max_length=2000)


class NotesIn(BaseModel):
    notes: str = Field(min_length=1, max_length=4000)


@router.get("/queue")
async def queue(services: Services = Depends(get_services), user: dict = Depends(current_user)) -> list[dict[str, Any]]:
    return await approval_service.queue(services, user["workspace_id"])


@router.post("/{job_id}/approve")
async def approve(job_id: str, services: Services = Depends(get_services), user: dict = Depends(current_user)) -> dict[str, Any]:
    return await approval_service.approve(services, user["workspace_id"], job_id, user["id"])


@router.post("/{job_id}/reject")
async def reject(job_id: str, body: ReasonIn, services: Services = Depends(get_services), user: dict = Depends(current_user)) -> dict[str, Any]:
    return await approval_service.reject(services, user["workspace_id"], job_id, user["id"], body.reason)


@router.post("/{job_id}/changes")
async def request_changes(
    job_id: str, body: NotesIn, services: Services = Depends(get_services), user: dict = Depends(current_user)
) -> dict[str, Any]:
    return await approval_service.request_changes(services, user["workspace_id"], job_id, user["id"], body.notes)
