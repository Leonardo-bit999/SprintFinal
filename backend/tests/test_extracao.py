from app.services.extracao import Verificador, extrair_edital
from tests.conftest import PAGINAS_EXEMPLO, GeradorSimulado, autenticar, enviar_pdf

PAGINAS = ["\n".join(linhas) for linhas in PAGINAS_EXEMPLO]


def test_verificador_tolera_hifen_acento_e_espacos():
    v = Verificador(PAGINAS)
    assert v.localizar("ATÉ 18 DE FEVEREIRO DE 2026", 2) == (True, 2)        # hífen de fim de linha, caixa alta
    assert v.localizar("até 15 de   fevereiro de 2026", 2) == (True, 2)       # espaços extras


def test_verificador_corrige_pagina_errada():
    v = Verificador(PAGINAS)
    assert v.localizar("A prova objetiva será aplicada em 08 de março de 2026", 3) == (True, 4)


def test_verificador_reprova_trecho_inventado_ou_curto():
    v = Verificador(PAGINAS)
    assert v.localizar("O resultado preliminar será divulgado em 30 de março", 4) == (False, None)
    assert v.localizar("ok", 1) == (False, None)                              # curto demais
    assert v.localizar("qualquer coisa longa o bastante", 99) == (False, None)  # página inexistente


def test_extrair_edital_marca_itens_e_calcula_estatisticas(gerador):
    dados = extrair_edital(PAGINAS, gerador)
    por_nome = {p["descricao"]: p for p in dados["prazos"]}
    assert por_nome["Fim das inscrições"]["verificado"]
    assert por_nome["Pagamento da taxa"]["verificado"]
    assert por_nome["Prova objetiva"]["pagina_real"] == 4          # página corrigida
    assert not por_nome["Resultado preliminar"]["verificado"]      # inventado
    assert all(d["verificado"] for d in dados["disciplinas"])
    est = dados["estatisticas"]
    assert est["itens"] == 10 and est["verificados"] == 9 and est["percentual_verificado"] == 90


def test_endpoint_extrair_salva_e_nao_repete_a_chamada(client, gerador):
    h = autenticar(client)
    doc_id = enviar_pdf(client, h).json()["id"]
    assert client.get(f"/documents/{doc_id}/extracao", headers=h).status_code == 404   # ainda não analisado

    primeira = client.post(f"/documents/{doc_id}/extrair", headers=h)
    segunda = client.post(f"/documents/{doc_id}/extrair", headers=h)
    assert primeira.status_code == 200 and segunda.json() == primeira.json()
    assert gerador.chamadas == 1                                   # a 2ª veio do banco (economiza cota)

    assert client.get(f"/documents/{doc_id}/extracao", headers=h).json()["titulo"] == "Edital nº 001/2026"
    assert client.get(f"/documents/{doc_id}", headers=h).json()["tem_extracao"] is True

    client.post(f"/documents/{doc_id}/extrair?refazer=true", headers=h)
    assert gerador.chamadas == 2


def test_ia_indisponivel_vira_503(client):
    from app.main import app
    from backend.app.api.routes.documents import get_gerador
    from app.services.gemini import IAIndisponivel

    def quebrado(*args, **kwargs):
        raise IAIndisponivel("sem chave")

    app.dependency_overrides[get_gerador] = lambda: quebrado
    h = autenticar(client)
    doc_id = enviar_pdf(client, h).json()["id"]
    resp = client.post(f"/documents/{doc_id}/extrair", headers=h)
    assert resp.status_code == 503
    assert client.get(f"/documents/{doc_id}", headers=h).json()["tem_extracao"] is False
