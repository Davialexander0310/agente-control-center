from datetime import datetime, timezone
from typing import Literal
from pydantic import BaseModel, Field

TaskAction = Literal["open_notepad"]


class TaskCreate(BaseModel):
    action: TaskAction
    requested_by: str = Field(default="ACC", min_length=1, max_length=120)


class TaskResult(BaseModel):
    agent_id: str = Field(..., min_length=1, max_length=128)
    status: Literal["completed", "failed"]
    output: str = Field(default="", max_length=4000)
    error: str | None = Field(default=None, max_length=2000)
    finished_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
