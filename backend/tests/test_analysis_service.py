from app.schemas.analysis import DocumentAnalysisResult, ImportantDate
from app.services.analysis_service import (
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    MAX_BATCH_CHARS,
    build_document_chunks,
    create_batches,
    merge_analyses,
)


def pagina(numero, texto):
    return {"page_number": numero, "text": texto, "character_count": len(texto)}


def test_trechos_nunca_cruzam_paginas():
    paginas = [pagina(1, "a" * 4000), pagina(2, "b" * 100)]
    trechos = build_document_chunks(paginas)
    assert all(t["page_start"] == t["page_end"] for t in trechos)
    assert {t["page_start"] for t in trechos} == {1, 2}
    assert all(len(t["content"]) <= CHUNK_SIZE for t in trechos)


def test_trechos_tem_sobreposicao():
    texto = "".join(str(i % 10) for i in range(3200))
    trechos = build_document_chunks([pagina(1, texto)])
    assert trechos[0]["content"][-CHUNK_OVERLAP:] == trechos[1]["content"][:CHUNK_OVERLAP]


def test_paginas_vazias_sao_ignoradas():
    assert build_document_chunks([pagina(1, "   "), pagina(2, "")]) == []


def test_lotes_respeitam_o_limite():
    paginas = [pagina(i, "x" * 20_000) for i in range(1, 6)]
    lotes = create_batches(paginas)
    assert len(lotes) > 1
    for lote in lotes:
        assert sum(len(p["text"]) for p in lote) <= MAX_BATCH_CHARS


def test_merge_remove_duplicatas():
    data = ImportantDate(event="Prova", date="20/02/2027", source_page=2)
    a = DocumentAnalysisResult(summary="Parte 1", important_dates=[data])
    b = DocumentAnalysisResult(summary="Parte 2", important_dates=[data])
    unido = merge_analyses([a, b])
    assert len(unido.important_dates) == 1
    assert "Parte 1" in unido.summary and "Parte 2" in unido.summary
