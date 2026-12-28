
import logging

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.connection import get_db

from app.models.user import User
from app.models.document import Document
from app.models.domain import Task

from app.schemas.dashboard import DashboardSummaryResponse


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/dashboard",
    tags=["Dashboard"],
)


@router.get(
    "/summary",
    response_model=DashboardSummaryResponse,
)
def get_dashboard_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retorna os indicadores gerais do usuário autenticado."""

    try:
        now = datetime.now(timezone.utc)

        # ==========================================
        # 1. INDICADORES DE DOCUMENTOS
        # ==========================================

        total_documents = db.scalar(
            select(func.count(Document.id)).where(
                Document.user_id == current_user.id
            )
        ) or 0

        completed_documents = db.scalar(
            select(func.count(Document.id)).where(
                Document.user_id == current_user.id,
                Document.processing_status == "completed",
            )
        ) or 0

        pending_documents = db.scalar(
            select(func.count(Document.id)).where(
                Document.user_id == current_user.id,
                Document.processing_status == "pending",
            )
        ) or 0

        processing_documents = db.scalar(
            select(func.count(Document.id)).where(
                Document.user_id == current_user.id,
                Document.processing_status == "processing",
            )
        ) or 0

        error_documents = db.scalar(
            select(func.count(Document.id)).where(
                Document.user_id == current_user.id,
                Document.processing_status == "error",
            )
        ) or 0

        # ==========================================
        # 2. INDICADORES DE TAREFAS
        # ==========================================

        pending_tasks = db.scalar(
            select(func.count(Task.id)).where(
                Task.user_id == current_user.id,
                Task.status == "pending",
            )
        ) or 0

        completed_tasks = db.scalar(
            select(func.count(Task.id)).where(
                Task.user_id == current_user.id,
                Task.status == "completed",
            )
        ) or 0

        overdue_tasks = db.scalar(
            select(func.count(Task.id)).where(
                Task.user_id == current_user.id,
                Task.status == "pending",
                Task.due_date < now,
            )
        ) or 0

        # ==========================================
        # 3. DOCUMENTOS RECENTES
        # ==========================================

        recent_documents = db.scalars(
            select(Document)
            .where(
                Document.user_id == current_user.id
            )
            .order_by(Document.created_at.desc())
            .limit(5)
        ).all()

        # ==========================================
        # 4. PRÓXIMAS TAREFAS COM PRAZO
        # ==========================================

        upcoming_rows = db.execute(
            select(
                Task,
                Document.title.label("document_title"),
            )
            .join(
                Document,
                Task.document_id == Document.id,
            )
            .where(
                Task.user_id == current_user.id,
                Document.user_id == current_user.id,
                Task.status == "pending",
                Task.due_date.is_not(None),
                Task.due_date >= now,
            )
            .order_by(Task.due_date.asc())
            .limit(5)
        ).all()

        upcoming_tasks = [
            {
                "id": task.id,
                "document_id": task.document_id,
                "document_title": document_title,
                "title": task.title,
                "description": task.description,
                "due_date": task.due_date,
                "source_page": task.source_page,
                "status": task.status,
                "created_at": task.created_at,
            }
            for task, document_title in upcoming_rows
        ]

        # ==========================================
        # 5. RESPOSTA FINAL
        # ==========================================

        return {
            "stats": {
                "total_documents": total_documents,
                "completed_documents": completed_documents,
                "pending_documents": pending_documents,
                "processing_documents": processing_documents,
                "error_documents": error_documents,
                "pending_tasks": pending_tasks,
                "completed_tasks": completed_tasks,
                "overdue_tasks": overdue_tasks,
            },
            "recent_documents": recent_documents,
            "upcoming_tasks": upcoming_tasks,
            "generated_at": now,
        }

    except SQLAlchemyError as error:
        logger.exception(
            "Erro ao consultar dashboard do usuário %s",
            current_user.id,
        )

        raise HTTPException(
            status_code=503,
            detail="Não foi possível carregar o dashboard.",
        ) from error
