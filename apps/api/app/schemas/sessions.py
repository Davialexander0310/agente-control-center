from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


SessionStatus = Literal["active", "idle", "completed", "unknown"]


class SessionUsage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    input_tokens: int | None = Field(default=None, ge=0)
    output_tokens: int | None = Field(default=None, ge=0)
    reasoning_tokens: int | None = Field(default=None, ge=0)
    cache_read_tokens: int | None = Field(default=None, ge=0)
    cache_write_tokens: int | None = Field(default=None, ge=0)


class SessionUpsert(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: str = Field(..., min_length=2, max_length=40, pattern=r"^[a-z][a-z0-9_-]*$")
    external_session_id: str = Field(..., min_length=1, max_length=255)
    agent_id: str = Field(..., min_length=1, max_length=128)
    agent_name: str = Field(..., min_length=1, max_length=200)
    display_name: str | None = Field(default=None, max_length=160)
    project_name: str | None = Field(default=None, max_length=160)
    model: str | None = Field(default=None, max_length=120)
    status: SessionStatus | None = None
    started_at: datetime | None = None
    last_activity_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    ended_at: datetime | None = None
    usage: SessionUsage | None = None
