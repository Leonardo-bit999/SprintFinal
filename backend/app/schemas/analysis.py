from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

class RequirementItem(BaseModel):
    description: str = Field(
        description="Descrição do requisito identificado."
    )
    category: str = Field(
        description="Categoria: requisito, documento, pagamento ou outro."
    )
    source_page: int | None = Field(
        default=None,
        description="Número da página onde a informação aparece."
    )

class ImportantDate(BaseModel):
    event: str = Field(
        description="Evento relacionado à data."
    )
    date: str | None = Field(
        default=None,
        description="Data conforme apresentada no edital."
    )
    details: str | None = None
    source_page: int | None = None

class StageItem(BaseModel):
    name: str
    description: str
    deadline: str | None = None
    source_page: int | None = None

class DocumentAnalysisResult(BaseModel):
    document_title: str | None = None

    summary: str = Field(
        description="Resumo geral do edital."
    )

    objective: str | None = None

    eligibility_criteria: list[str] = Field(
        default_factory=list
    )

    required_documents: list[RequirementItem] = Field(
        default_factory=list
    )

    important_dates: list[ImportantDate] = Field(
        default_factory=list
    )

    stages: list[StageItem] = Field(
        default_factory=list
    )

    important_information: list[str] = Field(
        default_factory=list
    )


class DocumentAnalysisResponse(BaseModel):
    """Análise salva de um documento, como o frontend a recebe."""

    document_id: UUID
    model_used: str | None
    created_at: datetime
    analysis: DocumentAnalysisResult