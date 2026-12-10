"""Conexão ao MongoDB local ou ao MongoDB Atlas."""
from functools import lru_cache

from pymongo import ASCENDING, DESCENDING, MongoClient
from pymongo.database import Database

from app.config import mongo_db_name, mongo_uri

COLECOES = ("partidos", "deputados", "despesas", "proposicoes", "eventos")


@lru_cache(maxsize=1)
def get_client() -> MongoClient:
    return MongoClient(mongo_uri(), serverSelectionTimeoutMS=4000)


def get_db() -> Database:
    return get_client()[mongo_db_name()]


def criar_indices(db: Database) -> None:
    # Índices de consulta e das chaves utilizadas nos relacionamentos.
    for collection, indexes in {
        "partidos": [
            [("sigla", ASCENDING)],
        ],
        "deputados": [
            [("partido_id", ASCENDING)],
            [("uf", ASCENDING), ("sigla_partido", ASCENDING)],
            [("nome", ASCENDING)],
        ],
        "despesas": [
            [("deputado_id", ASCENDING), ("data_documento", ASCENDING)],
            [("ano", ASCENDING), ("mes", ASCENDING)],
            [("tipo_despesa", ASCENDING)],
            # Pessoa 3: despesas de um deputado ordenadas das maiores para as menores
            # (GET /consultas/despesas?deputado_id=...&ordenar=valor_liquido_centavos).
            [("deputado_id", ASCENDING), ("valor_liquido_centavos", DESCENDING)],
        ],
        "proposicoes": [
            [("autores_ids", ASCENDING)],
            [("sigla_tipo", ASCENDING), ("ano", ASCENDING)],
            [("data_apresentacao", ASCENDING)],
        ],
        "eventos": [
            [("participantes_ids", ASCENDING)],
            [("data_inicio", ASCENDING)],
            [("tipo", ASCENDING)],
            # Pessoa 3: eventos de um órgão (GET /consultas/eventos?orgao=...).
            [("orgaos.sigla", ASCENDING)],
        ],
    }.items():
        for index in indexes:
            db[collection].create_index(index)
