
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ChatConversationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    document_id: UUID
    title: str
    created_at: datetime
    updated_at: datetime


class ChatMessageRequest(BaseModel):
    content: str = Field(
        min_length=1,
        max_length=10000,
    )

    top_k: int = Field(
        default=5,
        ge=1,
        le=10,
    )


class ChatSourceResponse(BaseModel):
    chunk_id: str
    page_start: int
    page_end: int
    excerpt: str


class ChatMessageResponse(BaseModel):
    id: UUID
    role: Literal["user", "assistant"]
    content: str
    sources: list[ChatSourceResponse] = Field(
        default_factory=list
    )
    insufficient_context: bool = False
    created_at: datetime


class ChatSendResponse(BaseModel):
    conversation_id: UUID
    user_message: ChatMessageResponse
    assistant_message: ChatMessageResponse


class ChatCitation(BaseModel):
    source_number: int = Field(
        description=(
            "Número da fonte utilizada na resposta. "
            "Deve corresponder a uma das fontes fornecidas."
        )
    )


class ChatGenerationResult(BaseModel):
    answer: str = Field(
        description="Resposta ao usuário em português brasileiro."
    )

    citations: list[ChatCitation] = Field(
        default_factory=list,
        description=(
            "Fontes utilizadas para fundamentar a resposta."
        ),
    )

    insufficient_context: bool = Field(
        default=False,
        description=(
            "Indica se as fontes recuperadas são insuficientes "
            "para responder à pergunta."
        ),
    )
