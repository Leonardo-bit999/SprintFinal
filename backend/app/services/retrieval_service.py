
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.domain import DocumentChunk
from app.services.embedding_service import (
    embed_texts,
    EmbeddingServiceError,
)


DEFAULT_TOP_K = 5
MAX_TOP_K = 20


class RetrievalServiceError(Exception):
    pass


def retrieve_relevant_chunks(
    db: Session,
    document_id: uuid.UUID,
    question: str,
    top_k: int = DEFAULT_TOP_K,
) -> list[dict]:
    """
    Busca os trechos mais relevantes de um edital
    utilizando embeddings e distância de cosseno.
    """

    question = question.strip()

    if not question:
        raise RetrievalServiceError(
            "A pergunta não pode estar vazia."
        )

    if not 1 <= top_k <= MAX_TOP_K:
        raise RetrievalServiceError(
            f"O número de resultados deve estar entre 1 e {MAX_TOP_K}."
        )

    try:
        # Transforma a pergunta em um vetor de embedding.
        query_embeddings = embed_texts(
            [question],
            task_type="RETRIEVAL_QUERY",
        )

        if not query_embeddings:
            raise RetrievalServiceError(
                "Não foi possível gerar o embedding da pergunta."
            )

        query_embedding = query_embeddings[0]

        # Calcula a distância de cosseno entre a pergunta
        # e os embeddings armazenados no PostgreSQL.
        distance = DocumentChunk.embedding.cosine_distance(
            query_embedding
        )

        statement = (
            select(
                DocumentChunk,
                distance.label("distance"),
            )
            .where(
                DocumentChunk.document_id == document_id,
                DocumentChunk.embedding.is_not(None),
            )
            .order_by(distance)
            .limit(top_k)
        )

        results = db.execute(statement).all()

        # Organiza os resultados para utilização pelo chat.
        return [
            {
                "chunk_id": str(chunk.id),
                "content": chunk.content,
                "page_start": chunk.page_start,
                "page_end": chunk.page_end,
                "distance": float(chunk_distance),
            }
            for chunk, chunk_distance in results
        ]

    except EmbeddingServiceError as error:
        raise RetrievalServiceError(
            "Não foi possível gerar o embedding da pergunta."
        ) from error
