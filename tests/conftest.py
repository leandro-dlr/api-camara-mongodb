"""Testes contra um MongoDB real, em um banco separado (camara_deputados_teste).

Os dados abaixo são fictícios, montados só para conferir os resultados das consultas.
Se o MongoDB não estiver disponível, os testes são pulados.
"""
import os

os.environ["MONGODB_DB"] = "camara_deputados_teste"  # antes de importar o app

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from pymongo.errors import PyMongoError  # noqa: E402

from app.database import criar_indices, get_db  # noqa: E402
from app.main import app  # noqa: E402

PARTIDOS = [
    {"_id": "camara_partido_1", "origem": "camara", "sigla": "AAA", "nome": "Partido Alfa", "total_membros": 50},
    {"_id": "camara_partido_2", "origem": "camara", "sigla": "BBB", "nome": "Partido Beta", "total_membros": 20},
]

DEPUTADOS = [
    {"_id": "camara_deputado_1", "origem": "camara", "nome": "Ana Silva", "sigla_partido": "AAA",
     "partido_id": "camara_partido_1", "uf": "CE", "sexo": "F", "situacao": "Exercício",
     "escolaridade": "Superior", "gabinete": {"sala": "101"}},
    {"_id": "camara_deputado_2", "origem": "camara", "nome": "Bruno Costa", "sigla_partido": "AAA",
     "partido_id": "camara_partido_1", "uf": "CE", "sexo": "M", "situacao": "Exercício",
     "escolaridade": "Mestrado", "gabinete": {"sala": "102"}},
    {"_id": "camara_deputado_3", "origem": "camara", "nome": "Carla Silveira", "sigla_partido": "BBB",
     "partido_id": "camara_partido_2", "uf": "CE", "sexo": "F", "situacao": "Exercício",
     "escolaridade": "Superior", "gabinete": {"sala": "103"}},
]


def _despesa(n, dep, ano, mes, dia, tipo, centavos, fornecedor, cnpj):
    return {"_id": f"camara_despesa_{n}", "origem": "camara", "deputado_id": f"camara_deputado_{dep}",
            "ano": ano, "mes": mes, "data_documento": f"{ano}-{mes:02d}-{dia:02d}",
            "tipo_despesa": tipo, "valor_liquido_centavos": centavos,
            "fornecedor": fornecedor, "cnpj_fornecedor": cnpj}


POSTO, GRAFICA, AEREA = "11111111000111", "22222222000122", "33333333000133"
DESPESAS = [
    _despesa(1, 1, 2025, 1, 10, "COMBUSTÍVEIS E LUBRIFICANTES.", 25050, "Posto Central", POSTO),
    _despesa(2, 1, 2025, 2, 15, "COMBUSTÍVEIS E LUBRIFICANTES.", 150000, "Posto Central", POSTO),
    _despesa(3, 1, 2025, 3, 20, "DIVULGAÇÃO DA ATIVIDADE PARLAMENTAR.", 500000, "Gráfica Boa", GRAFICA),
    _despesa(4, 2, 2025, 1, 5, "PASSAGEM AÉREA - SIGEPA", 120000, "Cia Aérea", AEREA),
    _despesa(5, 2, 2025, 4, 8, "COMBUSTÍVEIS E LUBRIFICANTES.", 10000, "Posto Central", POSTO),
    _despesa(6, 3, 2025, 2, 1, "DIVULGAÇÃO DA ATIVIDADE PARLAMENTAR.", 80000, "Gráfica Boa", GRAFICA),
    _despesa(7, 3, 2026, 1, 3, "PASSAGEM AÉREA - SIGEPA", 99999, "Cia Aérea", AEREA),
]

PROPOSICOES = [
    {"_id": "camara_proposicao_1", "origem": "camara", "sigla_tipo": "PL", "numero": 10, "ano": 2025,
     "ementa": "Dispõe sobre a saúde nas escolas públicas.", "palavras_chave": "saúde; educação",
     "data_apresentacao": "2025-02-10", "orgao_atual": "CCJC",
     "autores_ids": ["camara_deputado_1", "camara_deputado_2"], "autores_nomes": ["Ana Silva", "Bruno Costa"]},
    {"_id": "camara_proposicao_2", "origem": "camara", "sigla_tipo": "REQ", "numero": 5, "ano": 2025,
     "ementa": "Requer audiência sobre transporte.", "palavras_chave": None,
     "data_apresentacao": "2025-05-01", "orgao_atual": "PLEN",
     "autores_ids": ["camara_deputado_1", "camara_deputado_999"], "autores_nomes": ["Ana Silva", "Outro"]},
    {"_id": "camara_proposicao_3", "origem": "camara", "sigla_tipo": "PL", "numero": 22, "ano": 2026,
     "ementa": "Cria programa de atenção à saúde mental.", "palavras_chave": "saúde",
     "data_apresentacao": "2026-01-15", "orgao_atual": "CSAUDE",
     "autores_ids": ["camara_deputado_3"], "autores_nomes": ["Carla Silveira"]},
]

EVENTOS = [
    {"_id": "camara_evento_1", "origem": "camara", "tipo": "Audiência Pública", "situacao": "Encerrada",
     "data_inicio": "2025-03-10", "local": "Plenário 2",
     "orgaos": [{"sigla": "CCJC", "nome": "Comissão de Constituição e Justiça"}],
     "participantes_ids": ["camara_deputado_1", "camara_deputado_3"]},
    {"_id": "camara_evento_2", "origem": "camara", "tipo": "Reunião Deliberativa", "situacao": "Encerrada",
     "data_inicio": "2025-03-25", "local": "Plenário 5",
     "orgaos": [{"sigla": "CCJC", "nome": "Comissão de Constituição e Justiça"},
                {"sigla": "CSAUDE", "nome": "Comissão de Saúde"}],
     "participantes_ids": ["camara_deputado_1"]},
    {"_id": "camara_evento_3", "origem": "camara", "tipo": "Sessão Deliberativa", "situacao": "Cancelada",
     "data_inicio": "2026-02-02", "local": "Plenário",
     "orgaos": [{"sigla": "PLEN", "nome": "Plenário"}],
     "participantes_ids": ["camara_deputado_2"]},
]


@pytest.fixture(scope="session")
def banco():
    db = get_db()
    try:
        db.client.admin.command("ping")
    except PyMongoError:
        pytest.skip("MongoDB indisponível; configure MONGODB_URI para rodar os testes")
    db.client.drop_database(db.name)
    for nome, docs in [("partidos", PARTIDOS), ("deputados", DEPUTADOS), ("despesas", DESPESAS),
                       ("proposicoes", PROPOSICOES), ("eventos", EVENTOS)]:
        db[nome].insert_many([dict(d) for d in docs])
    criar_indices(db)
    yield db
    db.client.drop_database(db.name)


@pytest.fixture(scope="session")
def cliente(banco):
    with TestClient(app) as c:
        yield c
