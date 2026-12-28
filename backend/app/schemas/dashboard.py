
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class DashboardStats(BaseModel):
    total_documents: int
    completed_documents: int
    pending_documents: int
    processing_documents: int
    error_documents: int

    pending_tasks: int
    completed_tasks: int
    overdue_tasks: int


class DashboardDocumentItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    original_filename: str
    page_count: int
    processing_status: str
    created_at: datetime


class DashboardTaskItem(BaseModel):
    id: UUID
    document_id: UUID
    document_title: str
    title: str
    description: str | None
    due_date: datetime
    source_page: int | None
    status: Literal["pending", "completed"]
    created_at: datetime


class DashboardSummaryResponse(BaseModel):
    stats: DashboardStats
    recent_documents: list[DashboardDocumentItem]
    upcoming_tasks: list[DashboardTaskItem]
    generated_at: datetime
