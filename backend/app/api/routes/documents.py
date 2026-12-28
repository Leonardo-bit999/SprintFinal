import logging
import uuid
from typing import Annotated

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    HTTPException,
    UploadFile,
    status,
)
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.connection import get_db
from app.models.document import Document
from app.models.domain import DocumentAnalysis
from app.models.user import User
from app.schemas.analysis import DocumentAnalysisResponse
from app.services.pdf_service import (
    MAX_PDF_SIZE,
    PDFProcessingError,
    extract_pdf_pages,
)
from app.services.processing_service import (
    is_stale_processing,
    process_document,
)
from app.services.storage_service import delete_pdf, save_pdf

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/documents",
    tags=["Documents"]
)


def serialize_document(document: Document) -> dict:
    """Formato de documento usado por todas as rotas."""

    return {
        "id": str(document.id),
        "title": document.title,
        "original_filename": document.original_filename,
        "file_size": document.file_size,
        "page_count": document.page_count,
        "processing_status": document.processing_status,
        "created_at": document.created_at.isoformat(),
    }


def get_owned_document(
    db: Session,
    document_id: uuid.UUID,
    user: User,
) -> Document:
    """Busca um documento do usuário; 404 se não existir ou for de outro."""

    document = db.scalar(
        select(Document).where(
            Document.id == document_id,
            Document.user_id == user.id,
        )
    )

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Documento não encontrado.",
        )

    return document


@router.post("/preview")
async def preview_document(
    file: Annotated[UploadFile, File()],
    current_user: User = Depends(get_current_user),
):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Envie um arquivo com extensão PDF."
        )

    try:
        pdf_bytes = await file.read(MAX_PDF_SIZE + 1)

        pages = extract_pdf_pages(pdf_bytes)

        return {
            "filename": file.filename,
            "page_count": len(pages),
            "total_characters": sum(
                page["character_count"] for page in pages
            ),
            "pages": [
                {
                    "page_number": page["page_number"],
                    "character_count": page["character_count"],
                    "preview": page["text"][:500]
                }
                for page in pages
            ],
            "message": "PDF processado com sucesso."
        }

    except PDFProcessingError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        ) from error

    finally:
        await file.close()

@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: Annotated[UploadFile, File()],
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Envie um arquivo com extensão PDF.",
        )

    filename = file.filename.replace("\\", "/").rsplit("/", 1)[-1]

    if len(filename) > 255:
        raise HTTPException(
            status_code=400,
            detail="O nome do arquivo ultrapassa 255 caracteres.",
        )

    pdf_bytes = await file.read(MAX_PDF_SIZE + 1)

    try:
        # Valida o arquivo e extrai o texto para verificar as páginas.
        pages = extract_pdf_pages(pdf_bytes)

        document_id = uuid.uuid4()

        # A chave é gerada pelo backend, nunca pelo usuário.
        storage_key = f"{current_user.id}/{document_id}.pdf"

        # Primeiro armazenamos o arquivo.
        save_pdf(storage_key, pdf_bytes)

        # Depois registramos seus metadados no PostgreSQL.
        document = Document(
            id=document_id,
            user_id=current_user.id,
            title=filename.rsplit(".", 1)[0][:255],
            original_filename=filename,
            storage_path=storage_key,
            file_size=len(pdf_bytes),
            page_count=len(pages),
            processing_status="pending",
        )

        db.add(document)
        db.commit()
        db.refresh(document)

        return {
            **serialize_document(document),
            "message": "Documento enviado e armazenado com sucesso.",
        }

    except PDFProcessingError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        ) from error

    except Exception as error:
        db.rollback()

        # Evita deixar um arquivo órfão caso a gravação no banco falhe.
        if "storage_key" in locals():
            try:
                delete_pdf(storage_key)
            except Exception:
                pass

        if isinstance(error, SQLAlchemyError):
            raise HTTPException(
                status_code=503,
                detail="Não foi possível registrar o documento no banco.",
            ) from error

        raise HTTPException(
            status_code=503,
            detail="Não foi possível armazenar o documento.",
        ) from error

    finally:
        await file.close()

@router.get("/")
def list_documents(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    documents = db.scalars(
        select(Document)
        .where(Document.user_id == current_user.id)
        .order_by(Document.created_at.desc())
    ).all()

    return [serialize_document(document) for document in documents]


@router.get("/{document_id}")
def get_document(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Dados e status de um documento (usado para acompanhar a análise)."""

    return serialize_document(
        get_owned_document(db, document_id, current_user)
    )


@router.get(
    "/{document_id}/analysis",
    response_model=DocumentAnalysisResponse,
)
def get_document_analysis(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Devolve a análise já salva, sem chamar a IA."""

    document = get_owned_document(db, document_id, current_user)

    analysis = db.scalar(
        select(DocumentAnalysis).where(
            DocumentAnalysis.document_id == document.id,
            DocumentAnalysis.analysis_status == "completed",
        )
    )

    if analysis is None or not analysis.extracted_data:
        raise HTTPException(
            status_code=404,
            detail="Este documento ainda não foi analisado.",
        )

    return {
        "document_id": document.id,
        "model_used": analysis.model_used,
        "created_at": analysis.created_at,
        "analysis": analysis.extracted_data,
    }


@router.post(
    "/{document_id}/analyze",
    status_code=status.HTTP_202_ACCEPTED,
)
def analyze_document(
    document_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Agenda a análise e responde na hora.

    O processamento leva minutos. Consulte GET /documents/{id} até o
    campo processing_status virar "completed" ou "error".
    """

    document = get_owned_document(db, document_id, current_user)

    if (
        document.processing_status == "processing"
        and not is_stale_processing(document)
    ):
        raise HTTPException(
            status_code=409,
            detail="Este documento já está sendo analisado.",
        )

    document.processing_status = "processing"
    db.commit()

    background_tasks.add_task(process_document, document.id)

    return {
        "document_id": str(document.id),
        "processing_status": "processing",
        "message": (
            "Análise iniciada. Acompanhe o andamento pelo status "
            "do documento."
        ),
    }


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Exclui o documento e tudo que depende dele (direito de exclusão)."""

    document = get_owned_document(db, document_id, current_user)

    if (
        document.processing_status == "processing"
        and not is_stale_processing(document)
    ):
        raise HTTPException(
            status_code=409,
            detail="Aguarde o fim da análise para excluir o documento.",
        )

    storage_key = document.storage_path

    try:
        # Análise, trechos, conversas e tarefas saem em cascata (FK).
        db.delete(document)
        db.commit()

    except SQLAlchemyError as error:
        db.rollback()
        logger.exception("Erro ao excluir o documento %s", document_id)

        raise HTTPException(
            status_code=503,
            detail="Não foi possível excluir o documento.",
        ) from error

    # Só apaga o PDF depois de o banco confirmar a exclusão.
    try:
        delete_pdf(storage_key)
    except Exception:
        logger.warning(
            "O PDF %s não pôde ser removido do armazenamento.",
            storage_key,
        )
