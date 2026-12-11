"""Testes do CRUD: registros manuais, somente leitura dos importados, update_many e exclusões bloqueadas.

Usam os dados fictícios de tests/conftest.py (origem "camara"). Os registros criados aqui
(origem "manual") são apagados ao fim de cada teste, para não alterar os outros testes.
"""
import pytest

COLECOES = ["partidos", "deputados", "despesas", "proposicoes", "eventos"]


@pytest.fixture(autouse=True)
def limpar_registros_manuais(banco):
    yield
    for nome in COLECOES:
        banco[nome].delete_many({"origem": "manual"})


def criar_partido(cliente, sigla="ZZZ"):
    r = cliente.post("/partidos/", json={"sigla": sigla, "nome": "Partido de Teste"})
    assert r.status_code == 201
    return r.json()["_id"]


def criar_deputado(cliente, partido_id, nome="Deputado de Teste", sigla="ZZZ"):
    r = cliente.post("/deputados/", json={"nome": nome, "uf": "ce", "partido_id": partido_id,
                                          "sigla_partido": sigla})
    assert r.status_code == 201
    return r.json()["_id"]


def test_criar_registro_manual(cliente):
    partido = criar_partido(cliente)
    r = cliente.get(f"/partidos/{partido}")
    assert r.status_code == 200
    assert partido.startswith("manual_partido_")
    assert r.json()["origem"] == "manual"
    assert r.json()["sigla"] == "ZZZ"


def test_registro_manual_pode_ser_alterado_e_apagado(cliente):
    deputado = criar_deputado(cliente, criar_partido(cliente))
    r = cliente.put(f"/deputados/{deputado}", json={"escolaridade": "Superior"})
    assert r.status_code == 200
    assert r.json()["escolaridade"] == "Superior"
    assert cliente.delete(f"/deputados/{deputado}").status_code == 204
    assert cliente.get(f"/deputados/{deputado}").status_code == 404


def test_dados_importados_sao_somente_leitura(cliente, banco):
    # Um registro de cada coleção, todos com origem "camara".
    importados = {
        "partidos": ("camara_partido_1", {"nome": "Novo nome"}),
        "deputados": ("camara_deputado_1", {"nome": "Novo nome"}),
        "despesas": ("camara_despesa_1", {"mes": 5}),
        "proposicoes": ("camara_proposicao_1", {"ementa": "Nova ementa"}),
        "eventos": ("camara_evento_1", {"tipo": "Novo tipo"}),
    }
    for colecao, (id_, alteracao) in importados.items():
        antes = banco[colecao].find_one({"_id": id_})
        assert cliente.put(f"/{colecao}/{id_}", json=alteracao).status_code == 403
        assert cliente.delete(f"/{colecao}/{id_}").status_code == 403
        assert banco[colecao].find_one({"_id": id_}) == antes  # nada mudou no banco


def test_alterar_inexistente_e_id_invalido(cliente):
    assert cliente.put("/deputados/manual_deputado_naoexiste", json={"nome": "Fulano"}).status_code == 404
    assert cliente.delete("/deputados/manual_deputado_naoexiste").status_code == 404
    assert cliente.put("/deputados/abc", json={"nome": "Fulano"}).status_code == 400


def test_atualizacao_sem_campos_devolve_400(cliente):
    deputado = criar_deputado(cliente, criar_partido(cliente))
    assert cliente.put(f"/deputados/{deputado}", json={}).status_code == 400


def test_mudar_sigla_do_partido_usa_update_many(cliente, banco):
    partido = criar_partido(cliente, sigla="ANTIGA")
    d1 = criar_deputado(cliente, partido, "Primeiro Teste", "ANTIGA")
    d2 = criar_deputado(cliente, partido, "Segundo Teste", "ANTIGA")
    outro = criar_deputado(cliente, criar_partido(cliente, "OUTRO"), "Terceiro Teste", "OUTRO")

    r = cliente.put(f"/partidos/{partido}", json={"sigla": "nova"})
    assert r.status_code == 200
    assert r.json()["sigla"] == "NOVA"
    assert r.json()["deputados_atualizados"] == 2
    assert banco.deputados.find_one({"_id": d1})["sigla_partido"] == "NOVA"
    assert banco.deputados.find_one({"_id": d2})["sigla_partido"] == "NOVA"
    assert banco.deputados.find_one({"_id": outro})["sigla_partido"] == "OUTRO"  # outro partido não muda

    # Alterar outro campo não mexe nos deputados.
    r = cliente.put(f"/partidos/{partido}", json={"nome": "Nome novo"})
    assert r.json()["deputados_atualizados"] == 0


def test_partido_em_uso_nao_pode_ser_apagado(cliente):
    partido = criar_partido(cliente)
    deputado = criar_deputado(cliente, partido)
    assert cliente.delete(f"/partidos/{partido}").status_code == 409
    cliente.delete(f"/deputados/{deputado}")
    assert cliente.delete(f"/partidos/{partido}").status_code == 204


def test_deputado_com_registros_ligados_nao_pode_ser_apagado(cliente):
    deputado = criar_deputado(cliente, criar_partido(cliente))
    despesa = cliente.post("/despesas/", json={"deputado_id": deputado, "ano": 2025, "mes": 1,
                                               "tipo_despesa": "TESTE"}).json()["_id"]
    proposicao = cliente.post("/proposicoes/", json={"sigla_tipo": "pl", "ano": 2025, "ementa": "Ementa de teste",
                                                     "autores_ids": [deputado]}).json()["_id"]
    evento = cliente.post("/eventos/", json={"tipo": "Audiência", "data_inicio": "2025-01-10",
                                             "participantes_ids": [deputado]}).json()["_id"]

    r = cliente.delete(f"/deputados/{deputado}")
    assert r.status_code == 409
    for trecho in ("1 despesa(s)", "1 proposição(ões) como autor", "1 evento(s) como participante"):
        assert trecho in r.json()["detail"]

    # Depois de remover os registros ligados, a exclusão passa a ser permitida.
    assert cliente.delete(f"/despesas/{despesa}").status_code == 204
    assert cliente.delete(f"/proposicoes/{proposicao}").status_code == 204
    assert cliente.delete(f"/eventos/{evento}").status_code == 204
    assert cliente.delete(f"/deputados/{deputado}").status_code == 204


def test_listagem_tem_ordem_estavel(cliente):
    ids = [item["_id"] for item in cliente.get("/deputados/", params={"limit": 100}).json()]
    assert ids == sorted(ids)
