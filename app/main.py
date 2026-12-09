"""Aplicação principal, servida por: uvicorn app.main:app --reload."""
import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pymongo.errors import PyMongoError

from app.database import COLECOES, get_client, get_db
from app.routers import (
    consultas,
    deputados,
    despesas,
    estatisticas,
    eventos,
    graficos,
    partidos,
    proposicoes,
)

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("api_camara")

app = FastAPI(
    title="API Câmara dos Deputados — Dados Abertos",
    version="0.1.0",
    description="API didática independente da Câmara dos Deputados.",
)

# CRUD de cada coleção (Pessoa 2). Os routers da Pessoa 3 entram aqui também.
app.include_router(partidos.router)
app.include_router(deputados.router)
app.include_router(despesas.router)
app.include_router(proposicoes.router)
app.include_router(eventos.router)

# Consultas, estatísticas e gráficos (Pessoa 3).
app.include_router(consultas.router)
app.include_router(estatisticas.router)
app.include_router(graficos.router)


@app.exception_handler(PyMongoError)
async def lidar_erro_banco(request: Request, exc: PyMongoError):
    logger.exception("Falha no MongoDB: %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=503,
        content={"detail": "Banco de dados indisponível. Confira o serviço MongoDB e o .env."},
    )


@app.get("/", tags=["Sistema"])
def inicio():
    return {
        "mensagem": "API Câmara dos Deputados — dados abertos",
        "versao": "0.1.0",
        "documentacao": "/docs",
        "fonte": "https://dadosabertos.camara.leg.br",
        "colecoes": list(COLECOES),
    }


@app.get("/health", tags=["Sistema"])
def health():
    try:
        get_client().admin.command("ping")
    except PyMongoError:
        raise HTTPException(status_code=503, detail="MongoDB indisponível")
    db = get_db()
    return {
        "status": "ok",
        "mongodb": "conectado",
        "documentos": {nome: db[nome].count_documents({}) for nome in COLECOES},
    }
