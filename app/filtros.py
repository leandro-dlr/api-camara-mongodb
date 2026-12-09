"""Funções de apoio para montar os filtros e paginar os resultados (Pessoa 3)."""
import math
import re

from fastapi import HTTPException
from pymongo import ASCENDING, DESCENDING

# Formato das datas recebidas e gravadas no banco: AAAA-MM-DD.
DATA = r"^\d{4}-\d{2}-\d{2}$"


def texto_parecido(texto: str) -> dict:
    """Busca parcial, sem diferenciar maiúsculas de minúsculas ($regex).

    re.escape faz caracteres como "." e "(" serem tratados como texto comum.
    """
    return {"$regex": re.escape(texto.strip()), "$options": "i"}


def intervalo_de_datas(campo: str, inicio: str | None, fim: str | None) -> dict:
    """Condição para datas entre 'inicio' e 'fim' usando $gte e $lte.

    As datas estão gravadas como texto AAAA-MM-DD. Nesse formato a ordem
    alfabética é a mesma ordem das datas, então a comparação funciona.
    """
    if inicio and fim and inicio > fim:
        raise HTTPException(status_code=400, detail="data_inicio não pode ser depois de data_fim")
    condicao = {}
    if inicio:
        condicao["$gte"] = inicio
    if fim:
        condicao["$lte"] = fim
    return {campo: condicao}


def reais_para_centavos(valor: float) -> int:
    """Os valores são gravados em centavos; o usuário informa em reais."""
    return round(valor * 100)


def paginar(colecao, condicoes: list, ordenar: str, ordem: str, pagina: int, tamanho: int) -> dict:
    """Executa a busca com ordenação e paginação e devolve uma página de resultados."""
    # $and: o documento precisa atender a todas as condições informadas.
    filtro = {"$and": condicoes} if condicoes else {}
    direcao = DESCENDING if ordem == "desc" else ASCENDING

    total = colecao.count_documents(filtro)
    cursor = (
        colecao.find(filtro)
        # O _id desempata itens com o mesmo valor, para nenhum se repetir entre as páginas.
        .sort([(ordenar, direcao), ("_id", ASCENDING)])
        .skip((pagina - 1) * tamanho)   # pula as páginas anteriores
        .limit(tamanho)                 # traz só os itens desta página
    )
    return {
        "pagina": pagina,
        "tamanho": tamanho,
        "total": total,
        "total_paginas": math.ceil(total / tamanho),
        "filtro": filtro,  # mostra a consulta enviada ao MongoDB
        "itens": list(cursor),
    }
