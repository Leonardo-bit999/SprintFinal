
import logging
import uuid

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.connection import get_db

from app.models.user import User
from app.models.document import Document
from app.models.domain import DocumentAnalysis, Task

from app.schemas.tasks import (
    TaskResponse,
    TaskStatusUpdate,
    TaskGenerationResponse,
)

from app.services.task_service import (
    build_task_candidates,
    task_identity,
)


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/tasks",
    tags=["Tasks"],
)


@router.post(
    "/documents/{document_id}/generate",
    response_model=TaskGenerationResponse,
)
def generate_document_tasks(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Gera tarefas utilizando a análise já armazenada."""

    document = db.scalar(
        select(Document).where(
            Document.id == document_id,
            Document.user_id == current_user.id,
        )
    )

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Documento não encontrado.",
        )

    if document.processing_status != "completed":
        raise HTTPException(
            status_code=409,
            detail="O edital ainda não foi processado.",
        )

    analysis = db.scalar(
        select(DocumentAnalysis).where(
            DocumentAnalysis.document_id == document.id,
            DocumentAnalysis.analysis_status == "completed",
        )
    )

    if analysis is None or not analysis.extracted_data:
        raise HTTPException(
            status_code=409,
            detail="A análise do edital não está disponível.",
        )

    try:
        # Converte os dados extraídos em candidatos a tarefas.
        candidates = build_task_candidates(
            analysis.extracted_data
        )

        # Recupera tarefas que já existem para esse edital.
        existing_tasks = db.scalars(
            select(Task).where(
                Task.document_id == document.id,
                Task.user_id == current_user.id,
            )
        ).all()

        existing_keys = {
            task_identity(
                task.title,
                task.due_date,
                task.source_page,
            )
            for task in existing_tasks
        }

        new_tasks = []

        for candidate in candidates:
            key = task_identity(
                candidate["title"],
                candidate["due_date"],
                candidate["source_page"],
            )

            if key in existing_keys:
                continue

            new_tasks.append(
                Task(
                    user_id=current_user.id,
                    document_id=document.id,
                    title=candidate["title"],
                    description=candidate["description"],
                    due_date=candidate["due_date"],
                    source_page=candidate["source_page"],
                    status="pending",
                )
            )

            existing_keys.add(key)

        if new_tasks:
            db.add_all(new_tasks)
            db.commit()

        # Retorna todas as tarefas, inclusive as anteriores.
        tasks = db.scalars(
            select(Task)
            .where(
                Task.document_id == document.id,
                Task.user_id == current_user.id,
            )
            .order_by(
                Task.due_date.asc().nulls_last(),
                Task.created_at.asc(),
            )
        ).all()

        return {
            "document_id": document.id,
            "created_count": len(new_tasks),
            "total_count": len(tasks),
            "tasks": tasks,
            "message": (
                "Checklist gerado com sucesso."
                if new_tasks
                else "Nenhuma tarefa nova foi necessária."
            ),
        }

    except SQLAlchemyError as error:
        db.rollback()

        logger.exception(
            "Erro ao gerar tarefas do documento %s",
            document_id,
        )

        raise HTTPException(
            status_code=503,
            detail="Não foi possível salvar as tarefas.",
        ) from error

    except Exception as error:
        db.rollback()

        logger.exception(
            "Erro inesperado ao gerar tarefas do documento %s",
            document_id,
        )

        raise HTTPException(
            status_code=500,
            detail="Erro interno ao gerar o checklist.",
        ) from error


@router.get(
    "/documents/{document_id}",
    response_model=list[TaskResponse],
)
def list_document_tasks(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Lista as tarefas de um edital do usuário."""

    document = db.scalar(
        select(Document).where(
            Document.id == document_id,
            Document.user_id == current_user.id,
        )
    )

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Documento não encontrado.",
        )

    tasks = db.scalars(
        select(Task)
        .where(
            Task.document_id == document.id,
            Task.user_id == current_user.id,
        )
        .order_by(
            Task.due_date.asc().nulls_last(),
            Task.created_at.asc(),
        )
    ).all()

    return tasks


@router.delete(
    "/{task_id}",
    status_code=204,
)
def delete_task(
    task_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Descarta uma tarefa do checklist."""

    task = db.scalar(
        select(Task).where(
            Task.id == task_id,
            Task.user_id == current_user.id,
        )
    )

    if task is None:
        raise HTTPException(
            status_code=404,
            detail="Tarefa não encontrada.",
        )

    try:
        db.delete(task)
        db.commit()

    except SQLAlchemyError as error:
        db.rollback()

        logger.exception("Erro ao excluir tarefa %s", task_id)

        raise HTTPException(
            status_code=503,
            detail="Não foi possível excluir a tarefa.",
        ) from error


@router.patch(
    "/{task_id}",
    response_model=TaskResponse,
)
def update_task_status(
    task_id: uuid.UUID,
    payload: TaskStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Atualiza o status de uma tarefa do usuário."""

    task = db.scalar(
        select(Task).where(
            Task.id == task_id,
            Task.user_id == current_user.id,
        )
    )

    if task is None:
        raise HTTPException(
            status_code=404,
            detail="Tarefa não encontrada.",
        )

    try:
        task.status = payload.status
        task.updated_at = datetime.now(timezone.utc)

        db.commit()
        db.refresh(task)

        return task

    except SQLAlchemyError as error:
        db.rollback()

        logger.exception(
            "Erro ao atualizar tarefa %s",
            task_id,
        )

        raise HTTPException(
            status_code=503,
            detail="Não foi possível atualizar a tarefa.",
        ) from error
