"""Rotas que devolvem gráficos em PNG (Pessoa 3). Abra a URL no navegador para ver a imagem."""
from fastapi import APIRouter, Query
from fastapi.responses import Response

from app import agregacoes, graficos
from app.database import get_db

router = APIRouter(prefix="/graficos", tags=["Gráficos"])


@router.get("/despesas-por-deputado", response_class=Response)
def grafico_despesas_por_deputado(ano: int | None = Query(None, ge=2000, le=2100)):
    dados = agregacoes.despesas_por_deputado(get_db(), ano, limite=10)
    nomes = [f"{d['nome']} ({d['partido']})" for d in dados]
    valores = [d["total_reais"] for d in dados]
    titulo = "Deputados que mais gastaram" + (f" em {ano}" if ano else "")
    return Response(graficos.barras(nomes, valores, titulo), media_type="image/png")


@router.get("/despesas-por-tipo", response_class=Response)
def grafico_despesas_por_tipo(ano: int | None = Query(None, ge=2000, le=2100)):
    dados = agregacoes.despesas_por_tipo(get_db(), ano)[:8]  # os 8 tipos com mais gastos
    nomes = [(d["tipo_despesa"] or "Não informado").capitalize()[:40] for d in dados]
    valores = [d["total_reais"] for d in dados]
    titulo = "Gastos por tipo de despesa" + (f" em {ano}" if ano else "")
    return Response(graficos.barras(nomes, valores, titulo), media_type="image/png")


@router.get("/despesas-por-mes", response_class=Response)
def grafico_despesas_por_mes(ano: int | None = Query(None, ge=2000, le=2100)):
    dados = agregacoes.despesas_por_mes(get_db(), ano)
    rotulos = [f"{d['mes']:02d}/{d['ano']}" for d in dados]
    valores = [d["total_reais"] for d in dados]
    titulo = "Gastos por mês" + (f" em {ano}" if ano else "")
    return Response(graficos.linha(rotulos, valores, titulo), media_type="image/png")
