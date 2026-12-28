"""Processamento de um edital em segundo plano.

A análise (Gemini) e os embeddings levam minutos. Por isso a rota
POST /documents/{id}/analyze apenas agenda este trabalho e responde na
hora; o frontend acompanha o andamento consultando GET /documents/{id}.
"""

import logging
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.connection import SessionLocal
from app.models.document import Document
from app.models.domain import DocumentAnalysis, DocumentChunk
from app.schemas.analysis import DocumentAnalysisResult
from app.services.analysis_service import (
    GeminiAnalysisError,
    analyze_edital,
    build_document_chunks,
)
from app.services.embedding_service import (
    EmbeddingServiceError,
    embed_texts,
)
from app.services.pdf_service import PDFProcessingError, extract_pdf_pages
from app.services.storage_service import read_pdf

logger = logging.getLogger(__name__)

# Um documento "processing" há mais tempo que isto é considerado travado
# (por exemplo, o servidor reiniciou no meio do trabalho) e pode ser
# processado de novo.
STALE_PROCESSING_AFTER = timedelta(minutes=20)


def is_stale_processing(document: Document) -> bool:
    """Indica se um documento ficou preso em 'processing'."""

    if document.processing_status != "processing":
        return False

    updated_at = document.updated_at

    if updated_at.tzinfo is None:
        updated_at = updated_at.replace(tzinfo=timezone.utc)

    return datetime.now(timezone.utc) - updated_at > STALE_PROCESSING_AFTER


def _save_analysis(
    db: Session,
    document: Document,
    analysis: DocumentAnalysis | None,
    result: DocumentAnalysisResult,
) -> None:
    """Grava a análise antes dos embeddings, para nunca perdê-la."""

    extracted_data = result.model_dump(mode="json")

    if analysis is None:
        db.add(
            DocumentAnalysis(
                document_id=document.id,
                summary=result.summary,
                extracted_data=extracted_data,
                analysis_status="completed",
                model_used=settings.gemini_model,
            )
        )
    else:
        analysis.summary = result.summary
        analysis.extracted_data = extracted_data
        analysis.analysis_status = "completed"
        analysis.model_used = settings.gemini_model

    db.commit()


def _set_status(db: Session, document_id: uuid.UUID, status: str) -> None:
    """Atualiza o status em uma transação limpa (após erros)."""

    db.rollback()

    document = db.get(Document, document_id)

    if document is not None:
        document.processing_status = status
        db.commit()


def process_document(document_id: uuid.UUID) -> None:
    """Executa a análise e os embeddings de um documento.

    Abre a própria sessão, porque roda depois que a resposta HTTP foi
    enviada (a sessão da requisição já está fechada nesse ponto).

    Reaproveita o que já existe: se a análise está salva, não chama o
    Gemini; se os trechos já têm embedding, não os gera de novo. Assim,
    repetir a operação depois de uma falha não gasta cota à toa.
    """

    with SessionLocal() as db:
        try:
            document = db.get(Document, document_id)

            if document is None:
                logger.warning(
                    "Documento %s não existe mais; nada a processar.",
                    document_id,
                )
                return

            pages = extract_pdf_pages(read_pdf(document.storage_path))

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
                logger.info(
                    "Reutilizando análise salva do documento %s",
                    document_id,
                )
            else:
                logger.info(
                    "Analisando o documento %s com o Gemini",
                    document_id,
                )
                result = analyze_edital(pages)
                _save_analysis(db, document, analysis, result)

            chunks = build_document_chunks(pages)

            embedded_count = db.scalar(
                select(func.count())
                .select_from(DocumentChunk)
                .where(
                    DocumentChunk.document_id == document.id,
                    DocumentChunk.embedding.is_not(None),
                )
            )

            if embedded_count == len(chunks):
                logger.info(
                    "Embeddings já existem para o documento %s",
                    document_id,
                )
            else:
                embeddings = embed_texts(
                    [chunk["content"] for chunk in chunks],
                    task_type="RETRIEVAL_DOCUMENT",
                )

                if len(embeddings) != len(chunks):
                    raise EmbeddingServiceError(
                        "A quantidade de embeddings não corresponde "
                        "à quantidade de trechos do documento."
                    )

                # Só troca os trechos depois de ter todos os embeddings.
                db.execute(
                    delete(DocumentChunk).where(
                        DocumentChunk.document_id == document.id
                    )
                )
                db.add_all(
                    DocumentChunk(
                        document_id=document.id,
                        chunk_index=index,
                        content=chunk["content"],
                        page_start=chunk["page_start"],
                        page_end=chunk["page_end"],
                        embedding=embeddings[index],
                    )
                    for index, chunk in enumerate(chunks)
                )

            document.processing_status = "completed"
            db.commit()

            logger.info("Documento %s processado.", document_id)

        except (
            GeminiAnalysisError,
            PDFProcessingError,
            EmbeddingServiceError,
        ) as error:
            logger.warning(
                "Falha ao processar o documento %s: %s",
                document_id,
                error,
            )
            _set_status(db, document_id, "error")

        except Exception:
            logger.exception(
                "Erro inesperado ao processar o documento %s",
                document_id,
            )
            _set_status(db, document_id, "error")
