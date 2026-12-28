
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class TaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    document_id: UUID
    title: str
    description: str | None
    due_date: datetime | None
    source_page: int | None
    status: Literal["pending", "completed"]
    created_at: datetime
    updated_at: datetime


class TaskStatusUpdate(BaseModel):
    status: Literal["pending", "completed"]


class TaskGenerationResponse(BaseModel):
    document_id: UUID
    created_count: int
    total_count: int
    tasks: list[TaskResponse]
    message: str
