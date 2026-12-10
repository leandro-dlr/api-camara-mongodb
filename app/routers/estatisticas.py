"""Rotas de estatísticas (Pessoa 3). Os pipelines ficam em app/agregacoes.py."""
from fastapi import APIRouter, Query

from app import agregacoes
from app.database import get_db
from app.utils import validar_id

router = APIRouter(prefix="/estatisticas", tags=["Estatísticas"])


@router.get("/despesas/por-deputado")
def despesas_por_deputado(ano: int | None = Query(None, ge=2000, le=2100),
                          limite: int = Query(10, ge=1, le=50)):
    return agregacoes.despesas_por_deputado(get_db(), ano, limite)


@router.get("/despesas/por-tipo")
def despesas_por_tipo(ano: int | None = Query(None, ge=2000, le=2100),
                      deputado_id: str | None = None):
    if deputado_id:
        validar_id(deputado_id, "deputado")
    return agregacoes.despesas_por_tipo(get_db(), ano, deputado_id)


@router.get("/despesas/por-mes")
def despesas_por_mes(ano: int | None = Query(None, ge=2000, le=2100),
                     deputado_id: str | None = None):
    if deputado_id:
        validar_id(deputado_id, "deputado")
    return agregacoes.despesas_por_mes(get_db(), ano, deputado_id)


@router.get("/despesas/fornecedores")
def maiores_fornecedores(ano: int | None = Query(None, ge=2000, le=2100),
                         limite: int = Query(10, ge=1, le=50)):
    return agregacoes.maiores_fornecedores(get_db(), ano, limite)


@router.get("/deputados/por-partido")
def deputados_por_partido():
    return agregacoes.deputados_por_partido(get_db())


@router.get("/proposicoes/por-tipo")
def proposicoes_por_tipo(ano: int | None = Query(None, ge=2000, le=2100)):
    return agregacoes.proposicoes_por_tipo(get_db(), ano)
