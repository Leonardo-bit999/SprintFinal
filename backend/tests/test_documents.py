from tests.conftest import PAGINAS_EXEMPLO, autenticar, enviar_pdf, gerar_pdf


def test_upload_extrai_texto_por_pagina(client):
    h = autenticar(client)
    resp = enviar_pdf(client, h)
    assert resp.status_code == 201
    doc = resp.json()
    assert doc["status"] == "concluido" and doc["total_paginas"] == 4 and doc["tem_extracao"] is False

    pagina = client.get(f"/documents/{doc['id']}/paginas/2", headers=h).json()
    assert "15 de fevereiro de 2026" in pagina["texto"]
    assert client.get(f"/documents/{doc['id']}/paginas/99", headers=h).status_code == 404


def test_rejeita_arquivo_que_nao_e_pdf(client):
    h = autenticar(client)
    resp = enviar_pdf(client, h, conteudo=b"isto nao e um pdf", nome="falso.pdf")
    assert resp.status_code == 400


def test_rejeita_pdf_corrompido(client):
    h = autenticar(client)
    resp = enviar_pdf(client, h, conteudo=b"%PDF-1.4 lixo lixo lixo")
    assert resp.status_code == 422


def test_rejeita_arquivo_grande_demais(client, monkeypatch):
    from app.config import get_settings
    monkeypatch.setattr(get_settings(), "max_upload_mb", 0)      # qualquer arquivo passa do limite
    h = autenticar(client)
    assert enviar_pdf(client, h).status_code == 413


def test_pdf_sem_texto_vira_status_erro(client):
    h = autenticar(client)
    vazio = gerar_pdf([[], [], []])                              # páginas sem nenhum texto
    doc = enviar_pdf(client, h, conteudo=vazio).json()
    assert doc["status"] == "erro" and "sem texto" in doc["erro"]
    assert client.post(f"/documents/{doc['id']}/extrair", headers=h).status_code == 409


def test_listar_e_excluir(client):
    h = autenticar(client)
    id1 = enviar_pdf(client, h, nome="a.pdf").json()["id"]
    id2 = enviar_pdf(client, h, nome="b.pdf").json()["id"]
    lista = client.get("/documents", headers=h).json()
    assert [d["id"] for d in lista] == [id2, id1]                # mais novo primeiro

    assert client.delete(f"/documents/{id1}", headers=h).status_code == 204
    assert client.get(f"/documents/{id1}", headers=h).status_code == 404
    assert client.get(f"/documents/{id1}/paginas/1", headers=h).status_code == 404


def test_isolamento_entre_usuarios(client):
    ana = autenticar(client, "ana@exemplo.com", nome="Ana")
    bia = autenticar(client, "bia@exemplo.com", nome="Bia")
    doc_id = enviar_pdf(client, ana).json()["id"]
    client.post(f"/documents/{doc_id}/extrair", headers=ana)

    # Bia não vê, não lê, não analisa e não apaga o documento da Ana
    assert client.get("/documents", headers=bia).json() == []
    for metodo, rota in [
        ("get", f"/documents/{doc_id}"),
        ("get", f"/documents/{doc_id}/paginas/1"),
        ("get", f"/documents/{doc_id}/extracao"),
        ("post", f"/documents/{doc_id}/extrair"),
        ("delete", f"/documents/{doc_id}"),
    ]:
        assert getattr(client, metodo)(rota, headers=bia).status_code == 404, rota

    # e o documento continua intacto para a dona
    assert client.get(f"/documents/{doc_id}", headers=ana).status_code == 200


def test_nome_do_arquivo_e_higienizado(client):
    h = autenticar(client)
    doc = enviar_pdf(client, h, nome="../../etc/passwd.pdf").json()
    assert doc["nome_arquivo"] == "passwd.pdf"
