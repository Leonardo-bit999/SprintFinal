
import logging
import uuid

from datetime import datetime, timezone

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.connection import get_db

from app.models.user import User
from app.models.document import Document
from app.models.domain import Conversation, Message

from app.schemas.chat import (
    ChatConversationResponse,
    ChatMessageRequest,
    ChatMessageResponse,
    ChatSendResponse,
)

from app.services.retrieval_service import (
    retrieve_relevant_chunks,
    RetrievalServiceError,
)

from app.services.chat_service import (
    generate_chat_answer,
    ChatServiceError,
)


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/chat",
    tags=["Chat"],
)


def get_owned_conversation(
    db: Session,
    conversation_id: uuid.UUID,
    user_id: uuid.UUID,
):
    """Busca uma conversa pertencente ao usuário autenticado."""

    conversation = db.scalar(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.user_id == user_id,
        )
    )

    if conversation is None:
        raise HTTPException(
            status_code=404,
            detail="Conversa não encontrada.",
        )

    return conversation


def serialize_message(message: Message) -> dict:
    """Converte uma mensagem do banco para o formato da API."""

    stored_sources = message.sources or {}

    if isinstance(stored_sources, dict):
        sources = stored_sources.get("items", [])
        insufficient_context = stored_sources.get(
            "insufficient_context",
            False,
        )
    else:
        sources = stored_sources
        insufficient_context = False

    return {
        "id": message.id,
        "role": message.role,
        "content": message.content,
        "sources": sources,
        "insufficient_context": insufficient_context,
        "created_at": message.created_at,
    }


@router.post(
    "/documents/{document_id}/conversations",
    response_model=ChatConversationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_conversation(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Cria uma conversa vinculada a um edital."""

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

    conversation = Conversation(
        user_id=current_user.id,
        document_id=document.id,
        title="Nova conversa",
    )

    try:
        db.add(conversation)
        db.commit()
        db.refresh(conversation)

        return conversation

    except SQLAlchemyError as error:
        db.rollback()

        logger.exception(
            "Erro ao criar conversa para o documento %s",
            document_id,
        )

        raise HTTPException(
            status_code=503,
            detail="Não foi possível criar a conversa.",
        ) from error


@router.get(
    "/documents/{document_id}/conversations",
    response_model=list[ChatConversationResponse],
)
def list_conversations(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Lista as conversas do usuário para determinado edital."""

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

    conversations = db.scalars(
        select(Conversation)
        .where(
            Conversation.document_id == document_id,
            Conversation.user_id == current_user.id,
        )
        .order_by(Conversation.updated_at.desc())
    ).all()

    return conversations


@router.post(
    "/conversations/{conversation_id}/messages",
    response_model=ChatSendResponse,
)
def send_message(
    conversation_id: uuid.UUID,
    payload: ChatMessageRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Recebe uma pergunta, executa o RAG e salva a resposta."""

    question = payload.content.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="A mensagem não pode estar vazia.",
        )

    conversation = get_owned_conversation(
        db,
        conversation_id,
        current_user.id,
    )

    # Confere também a propriedade do documento.
    document = db.scalar(
        select(Document).where(
            Document.id == conversation.document_id,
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
            detail="O edital não está disponível para consulta.",
        )

    try:
        # Recupera as últimas seis mensagens anteriores.
        previous_messages = db.scalars(
            select(Message)
            .where(
                Message.conversation_id == conversation.id
            )
            .order_by(Message.created_at.desc())
            .limit(6)
        ).all()

        previous_messages.reverse()

        history = [
            {
                "role": message.role,
                "content": message.content,
            }
            for message in previous_messages
        ]

        # Primeira etapa: recuperação semântica.
        retrieved_chunks = retrieve_relevant_chunks(
            db=db,
            document_id=document.id,
            question=question,
            top_k=payload.top_k,
        )

        # Segunda etapa: geração da resposta.
        answer_result = generate_chat_answer(
            question=question,
            retrieved_chunks=retrieved_chunks,
            history=history,
        )

        # Prepara as duas mensagens.
        user_message = Message(
            conversation_id=conversation.id,
            role="user",
            content=question,
        )

        assistant_message = Message(
            conversation_id=conversation.id,
            role="assistant",
            content=answer_result["answer"],
            sources={
                "items": answer_result["sources"],
                "insufficient_context": (
                    answer_result["insufficient_context"]
                ),
            },
        )

        # Define o título com a primeira pergunta.
        if conversation.title == "Nova conversa":
            conversation.title = question[:255]

        conversation.updated_at = datetime.now(timezone.utc)

        db.add_all([
            user_message,
            assistant_message,
        ])

        db.commit()

        db.refresh(user_message)
        db.refresh(assistant_message)

        return {
            "conversation_id": conversation.id,
            "user_message": serialize_message(user_message),
            "assistant_message": serialize_message(assistant_message),
        }

    except RetrievalServiceError as error:
        db.rollback()

        logger.warning(
            "Erro na recuperação semântica: %s",
            error,
        )

        raise HTTPException(
            status_code=503,
            detail=str(error),
        ) from error

    except ChatServiceError as error:
        db.rollback()

        logger.warning(
            "Erro na geração da resposta: %s",
            error,
        )

        raise HTTPException(
            status_code=502,
            detail=str(error),
        ) from error

    except SQLAlchemyError as error:
        db.rollback()

        logger.exception(
            "Erro no banco ao salvar mensagem da conversa %s",
            conversation_id,
        )

        raise HTTPException(
            status_code=503,
            detail="Não foi possível salvar as mensagens.",
        ) from error

    except Exception as error:
        db.rollback()

        logger.exception(
            "Erro inesperado na conversa %s",
            conversation_id,
        )

        raise HTTPException(
            status_code=500,
            detail="Não foi possível processar a mensagem.",
        ) from error


@router.get(
    "/conversations/{conversation_id}/messages",
    response_model=list[ChatMessageResponse],
)
def get_conversation_messages(
    conversation_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Recupera o histórico de mensagens de uma conversa."""

    conversation = get_owned_conversation(
        db,
        conversation_id,
        current_user.id,
    )

    messages = db.scalars(
        select(Message)
        .where(
            Message.conversation_id == conversation.id
        )
        .order_by(Message.created_at.asc())
    ).all()

    return [
        serialize_message(message)
        for message in messages
    ]
