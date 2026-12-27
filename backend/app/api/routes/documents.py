import uuid
import logging

logger = logging.getLogger(__name__)

from typing import Annotated
from app.core.config import settings

from fastapi import (
    APIRouter,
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
from app.models.user import User

from app.services.pdf_service import (
    MAX_PDF_SIZE,
    PDFProcessingError,
    extract_pdf_pages,
)

from app.services.storage_service import (
    save_pdf,
    delete_pdf,
)

from sqlalchemy import delete

from app.models.domain import DocumentAnalysis, DocumentChunk

from app.services.storage_service import read_pdf

from app.services.analysis_service import (
    analyze_edital,
    build_document_chunks,
    GeminiAnalysisError,
)

from app.services.embedding_service import (
    embed_texts,
    EmbeddingServiceError,
)

from app.schemas.analysis import DocumentAnalysisResult

router = APIRouter(
    prefix="/documents",
    tags=["Documents"]
)


@router.post("/preview")
async def preview_document(
    file: Annotated[UploadFile, File()]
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
            "id": str(document.id),
            "title": document.title,
            "original_filename": document.original_filename,
            "file_size": document.file_size,
            "page_count": document.page_count,
            "processing_status": document.processing_status,
            "created_at": document.created_at.isoformat(),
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

    return [
        {
            "id": str(document.id),
            "title": document.title,
            "original_filename": document.original_filename,
            "file_size": document.file_size,
            "page_count": document.page_count,
            "processing_status": document.processing_status,
            "created_at": document.created_at.isoformat(),
        }
        for document in documents
    ]

@router.post("/{document_id}/analyze")
def analyze_document(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Busca somente documentos pertencentes ao usuário autenticado.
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

    try:
        document.processing_status = "processing"
        db.commit()

        # Recupera o arquivo armazenado.
        pdf_bytes = read_pdf(document.storage_path)

        # Extrai novamente o texto e preserva as páginas.
        pages = extract_pdf_pages(pdf_bytes)

        # Verifica se já existe uma análise concluída.
        analysis = db.scalar(
            select(DocumentAnalysis).where(
                DocumentAnalysis.document_id == document.id
            )
        )

        if (
            analysis is not None
            and analysis.analysis_status == "completed"
            and analysis.extracted_data
        ):
            # Reaproveita a análise salva, evitando nova chamada ao Gemini.
            logger.info(
                "Reutilizando análise existente do documento %s",
                document_id,
            )

            analysis_result = DocumentAnalysisResult.model_validate(
                analysis.extracted_data
            )

        else:
            # Ainda não existe análise concluída: chama o Gemini.
            logger.info(
                "Iniciando análise com Gemini para o documento %s",
                document_id,
            )

            analysis_result = analyze_edital(pages)

            extracted_data = analysis_result.model_dump(mode="json")

            # Salva a análise ANTES de gerar os embeddings.
            if analysis is None:
                analysis = DocumentAnalysis(
                    document_id=document.id,
                    summary=analysis_result.summary,
                    extracted_data=extracted_data,
                    analysis_status="completed",
                    model_used=settings.gemini_model,
                )

                db.add(analysis)

            else:
                analysis.summary = analysis_result.summary
                analysis.extracted_data = extracted_data
                analysis.analysis_status = "completed"
                analysis.model_used = settings.gemini_model

            db.commit()

            logger.info(
                "Análise textual salva para o documento %s",
                document_id,
            )

        # Divide o texto para utilização futura pelo RAG.
        chunks = build_document_chunks(pages)

        # Gera os embeddings.
        chunk_embeddings = embed_texts(
            [chunk["content"] for chunk in chunks],
            task_type="RETRIEVAL_DOCUMENT",
        )

        if len(chunk_embeddings) != len(chunks):
            raise EmbeddingServiceError(
                "A quantidade de embeddings não corresponde "
                "à quantidade de trechos do documento."
            )

        # Atualiza os trechos somente depois de gerar todos os embeddings.
        db.execute(
            delete(DocumentChunk).where(
                DocumentChunk.document_id == document.id
            )
        )

        db.add_all([
            DocumentChunk(
                document_id=document.id,
                chunk_index=index,
                content=chunk["content"],
                page_start=chunk["page_start"],
                page_end=chunk["page_end"],
                embedding=chunk_embeddings[index],
            )
            for index, chunk in enumerate(chunks)
        ])

        # Marca o documento como concluído.
        document.processing_status = "completed"

        db.commit()

        return {
            "document_id": str(document.id),
            "processing_status": document.processing_status,
            "analysis": analysis_result.model_dump(mode="json"),
            "chunks_created": len(chunks),
            "message": "Edital analisado com sucesso.",
        }

    except GeminiAnalysisError as error:
        db.rollback()

        document.processing_status = "error"
        db.commit()

        raise HTTPException(
            status_code=502,
            detail=str(error),
        ) from error

    except PDFProcessingError as error:
        db.rollback()

        document.processing_status = "error"
        db.commit()

        raise HTTPException(
            status_code=422,
            detail=str(error),
        ) from error

    except EmbeddingServiceError as error:
        db.rollback()

        # A análise textual já foi salva e será preservada.
        document.processing_status = "error"
        db.commit()

        logger.warning(
            "Falha nos embeddings do documento %s: %s",
            document_id,
            error,
        )

        raise HTTPException(
            status_code=503,
            detail=str(error),
        ) from error

    except Exception as error:
        logger.exception(
            "Erro inesperado ao analisar documento %s",
            document_id,
        )

        db.rollback()

        document.processing_status = "error"
        db.commit()

        raise HTTPException(
            status_code=500,
            detail="Erro interno ao processar o edital.",
        ) from error
