from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from .. import settings_store

router = APIRouter(prefix="/api/settings", tags=["settings"])


class SettingsPatch(BaseModel):
    provider: str | None = None
    model: str | None = None
    models: dict[str, str] | None = None
    api_key: str | None = None
    max_tokens: int | None = None
    batching: bool | None = None
    system_prompt: str | None = None


@router.get("")
def get_settings() -> dict:
    return settings_store.public_view()


@router.put("")
def update_settings(patch: SettingsPatch) -> dict:
    # Ignore empty api_key so a blank field doesn't wipe a saved key.
    data = patch.model_dump(exclude_none=True)
    if data.get("api_key") == "":
        data.pop("api_key", None)
    settings_store.save(data)
    return settings_store.public_view()
