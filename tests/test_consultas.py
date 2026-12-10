"""Testes das consultas, estatísticas e gráficos (Pessoa 3).

Os dados usados estão em tests/conftest.py.
"""


def ids(resposta):
    return [item["_id"] for item in resposta.json()["itens"]]


# ---------------- Consultas ----------------
def test_deputados_por_partidos_com_in(cliente):
    r = cliente.get("/consultas/deputados", params={"partidos": "aaa,BBB"})
    assert r.status_code == 200
    assert r.json()["total"] == 3
    assert r.json()["filtro"] == {"$and": [{"sigla_partido": {"$in": ["AAA", "BBB"]}}]}


def test_deputados_por_nome_com_or_e_regex(cliente):
    r = cliente.get("/consultas/deputados", params={"nome": "SILV"})
    assert ids(r) == ["camara_deputado_1", "camara_deputado_3"]


def test_paginacao(cliente):
    r = cliente.get("/consultas/despesas", params={"tamanho": 3, "pagina": 3})
    assert r.json()["total"] == 7
    assert r.json()["total_paginas"] == 3
    assert len(r.json()["itens"]) == 1


def test_despesas_por_periodo_ordenadas_por_valor(cliente):
    r = cliente.get("/consultas/despesas", params={
        "deputado_id": "camara_deputado_1", "data_inicio": "2025-01-01", "data_fim": "2025-03-31",
        "ordenar": "valor_liquido_centavos", "ordem": "desc",
    })
    assert ids(r) == ["camara_despesa_3", "camara_despesa_2", "camara_despesa_1"]
    assert r.json()["itens"][0]["valor_liquido_reais"] == 5000.0


def test_despesas_com_gt_e_lt(cliente):
    acima = cliente.get("/consultas/despesas", params={"tipo_despesa": "combust", "valor_acima_de": 1000})
    assert ids(acima) == ["camara_despesa_2"]
    abaixo = cliente.get("/consultas/despesas", params={"valor_abaixo_de": 200})
    assert ids(abaixo) == ["camara_despesa_5"]


def test_datas_e_ids_invalidos(cliente):
    assert cliente.get("/consultas/despesas", params={"data_inicio": "10/03/2025"}).status_code == 422
    r = cliente.get("/consultas/despesas", params={"data_inicio": "2025-05-01", "data_fim": "2025-01-01"})
    assert r.status_code == 400
    assert cliente.get("/consultas/despesas", params={"deputado_id": "abc"}).status_code == 400


def test_proposicoes_por_texto_e_autor(cliente):
    saude = cliente.get("/consultas/proposicoes", params={"texto": "saúde"})
    assert sorted(ids(saude)) == ["camara_proposicao_1", "camara_proposicao_3"]
    do_autor = cliente.get("/consultas/proposicoes", params={"autor_id": "camara_deputado_1"})
    assert ids(do_autor) == ["camara_proposicao_2", "camara_proposicao_1"]


def test_eventos_por_orgao_e_sem_cancelados(cliente):
    r = cliente.get("/consultas/eventos", params={"orgao": "ccjc", "ordem": "asc"})
    assert ids(r) == ["camara_evento_1", "camara_evento_2"]
    sem_cancelados = cliente.get("/consultas/eventos", params={"ignorar_cancelados": True})
    assert "camara_evento_3" not in ids(sem_cancelados)


# ---------------- Estatísticas ----------------
def test_despesas_por_deputado_com_lookup(cliente):
    r = cliente.get("/estatisticas/despesas/por-deputado").json()
    assert [(d["nome"], d["total_reais"]) for d in r] == [
        ("Ana Silva", 6750.5), ("Carla Silveira", 1799.99), ("Bruno Costa", 1300.0)]


def test_despesas_por_tipo(cliente):
    r = cliente.get("/estatisticas/despesas/por-tipo", params={"ano": 2025}).json()
    assert r[0] == {"tipo_despesa": "DIVULGAÇÃO DA ATIVIDADE PARLAMENTAR.", "quantidade": 2,
                    "total_reais": 5800.0, "media_reais": 2900.0}


def test_despesas_por_mes(cliente):
    r = cliente.get("/estatisticas/despesas/por-mes", params={"ano": 2025}).json()
    assert [(m["mes"], m["total_reais"]) for m in r] == [(1, 1450.5), (2, 2300.0), (3, 5000.0), (4, 100.0)]


def test_fornecedores_partidos_e_proposicoes(cliente):
    fornecedores = cliente.get("/estatisticas/despesas/fornecedores").json()
    assert (fornecedores[0]["fornecedor"], fornecedores[0]["total_reais"]) == ("Gráfica Boa", 5800.0)
    partidos = cliente.get("/estatisticas/deputados/por-partido").json()
    assert partidos == [{"partido": "AAA", "deputados": 2}, {"partido": "BBB", "deputados": 1}]
    tipos = cliente.get("/estatisticas/proposicoes/por-tipo").json()
    assert tipos == [{"sigla_tipo": "PL", "quantidade": 2}, {"sigla_tipo": "REQ", "quantidade": 1}]


# ---------------- Gráficos ----------------
def test_graficos_sao_png(cliente):
    for nome in ["despesas-por-deputado", "despesas-por-tipo", "despesas-por-mes"]:
        r = cliente.get(f"/graficos/{nome}")
        assert r.status_code == 200
        assert r.headers["content-type"] == "image/png"
