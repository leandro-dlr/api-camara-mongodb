"""Consultas com filtros, intervalo de datas, ordenação e paginação (Pessoa 3).

Em cada rota, cada filtro informado vira uma condição na lista "condicoes".
A função paginar junta todas com $and, ordena, pula e limita os resultados.
"""
from typing import Literal

from fastapi import APIRouter, Query

from app.database import get_db
from app.filtros import DATA, intervalo_de_datas, paginar, reais_para_centavos, texto_parecido
from app.utils import validar_id

router = APIRouter(prefix="/consultas", tags=["Consultas"])


@router.get("/deputados")
def consultar_deputados(
    nome: str | None = Query(None, description="Parte do nome. Ex.: silva"),
    partidos: str | None = Query(None, description="Uma ou mais siglas separadas por vírgula. Ex.: PT,PL"),
    uf: str | None = Query(None, min_length=2, max_length=2, description="Ex.: CE"),
    sexo: Literal["M", "F"] | None = None,
    ordenar: Literal["nome", "sigla_partido"] = "nome",
    ordem: Literal["asc", "desc"] = "asc",
    pagina: int = Query(1, ge=1),
    tamanho: int = Query(10, ge=1, le=100),
):
    condicoes = []
    if nome:
        # $or: basta o texto aparecer no nome parlamentar OU no nome civil.
        condicoes.append({"$or": [
            {"nome": texto_parecido(nome)},
            {"nome_civil": texto_parecido(nome)},
        ]})
    if partidos:
        # $in: a sigla do deputado precisa estar na lista informada.
        siglas = [sigla.strip().upper() for sigla in partidos.split(",") if sigla.strip()]
        condicoes.append({"sigla_partido": {"$in": siglas}})
    if uf:
        condicoes.append({"uf": uf.upper()})
    if sexo:
        condicoes.append({"sexo": sexo})
    return paginar(get_db().deputados, condicoes, ordenar, ordem, pagina, tamanho)


@router.get("/despesas")
def consultar_despesas(
    deputado_id: str | None = Query(None, description="Ex.: camara_deputado_204554"),
    ano: int | None = Query(None, ge=2000, le=2100),
    tipo_despesa: str | None = Query(None, description="Parte do tipo. Ex.: combust"),
    fornecedor: str | None = Query(None, description="Parte do nome do fornecedor"),
    data_inicio: str | None = Query(None, pattern=DATA, description="AAAA-MM-DD"),
    data_fim: str | None = Query(None, pattern=DATA, description="AAAA-MM-DD"),
    valor_acima_de: float | None = Query(None, ge=0, description="Em reais"),
    valor_abaixo_de: float | None = Query(None, ge=0, description="Em reais"),
    ordenar: Literal["data_documento", "valor_liquido_centavos"] = "data_documento",
    ordem: Literal["asc", "desc"] = "desc",
    pagina: int = Query(1, ge=1),
    tamanho: int = Query(10, ge=1, le=100),
):
    condicoes = []
    if deputado_id:
        condicoes.append({"deputado_id": validar_id(deputado_id, "deputado")})
    if ano:
        condicoes.append({"ano": ano})
    if tipo_despesa:
        condicoes.append({"tipo_despesa": texto_parecido(tipo_despesa)})
    if fornecedor:
        condicoes.append({"fornecedor": texto_parecido(fornecedor)})
    if data_inicio or data_fim:
        condicoes.append(intervalo_de_datas("data_documento", data_inicio, data_fim))
    if valor_acima_de is not None:
        # $gt: maior que o valor informado.
        condicoes.append({"valor_liquido_centavos": {"$gt": reais_para_centavos(valor_acima_de)}})
    if valor_abaixo_de is not None:
        # $lt: menor que o valor informado.
        condicoes.append({"valor_liquido_centavos": {"$lt": reais_para_centavos(valor_abaixo_de)}})

    resultado = paginar(get_db().despesas, condicoes, ordenar, ordem, pagina, tamanho)
    # O banco guarda centavos; o valor em reais só é calculado na resposta.
    for despesa in resultado["itens"]:
        centavos = despesa.get("valor_liquido_centavos")
        despesa["valor_liquido_reais"] = centavos / 100 if centavos is not None else None
    return resultado


@router.get("/proposicoes")
def consultar_proposicoes(
    texto: str | None = Query(None, description="Palavra na ementa ou nas palavras-chave. Ex.: saúde"),
    sigla_tipo: str | None = Query(None, description="Ex.: PL, PEC, REQ"),
    ano: int | None = Query(None, ge=2000, le=2100),
    autor_id: str | None = Query(None, description="Ex.: camara_deputado_204554"),
    data_inicio: str | None = Query(None, pattern=DATA, description="AAAA-MM-DD"),
    data_fim: str | None = Query(None, pattern=DATA, description="AAAA-MM-DD"),
    ordenar: Literal["data_apresentacao", "numero"] = "data_apresentacao",
    ordem: Literal["asc", "desc"] = "desc",
    pagina: int = Query(1, ge=1),
    tamanho: int = Query(10, ge=1, le=100),
):
    condicoes = []
    if texto:
        # $or: o texto pode estar na ementa OU nas palavras-chave.
        condicoes.append({"$or": [
            {"ementa": texto_parecido(texto)},
            {"palavras_chave": texto_parecido(texto)},
        ]})
    if sigla_tipo:
        condicoes.append({"sigla_tipo": sigla_tipo.upper()})
    if ano:
        condicoes.append({"ano": ano})
    if autor_id:
        # autores_ids é uma lista (relação N:N). Comparar com um valor
        # encontra os documentos em que o ID aparece em qualquer posição da lista.
        condicoes.append({"autores_ids": validar_id(autor_id, "deputado")})
    if data_inicio or data_fim:
        condicoes.append(intervalo_de_datas("data_apresentacao", data_inicio, data_fim))
    return paginar(get_db().proposicoes, condicoes, ordenar, ordem, pagina, tamanho)


@router.get("/eventos")
def consultar_eventos(
    tipo: str | None = Query(None, description="Parte do tipo. Ex.: audiência"),
    orgao: str | None = Query(None, description="Sigla do órgão. Ex.: CCJC"),
    participante_id: str | None = Query(None, description="Ex.: camara_deputado_204554"),
    data_inicio: str | None = Query(None, pattern=DATA, description="AAAA-MM-DD"),
    data_fim: str | None = Query(None, pattern=DATA, description="AAAA-MM-DD"),
    ignorar_cancelados: bool = Query(False, description="Se true, não mostra eventos cancelados"),
    ordem: Literal["asc", "desc"] = "desc",
    pagina: int = Query(1, ge=1),
    tamanho: int = Query(10, ge=1, le=100),
):
    condicoes = []
    if tipo:
        condicoes.append({"tipo": texto_parecido(tipo)})
    if orgao:
        # "orgaos" é uma lista de documentos incorporados; o ponto acessa um campo dentro dela.
        condicoes.append({"orgaos.sigla": orgao.upper()})
    if participante_id:
        condicoes.append({"participantes_ids": validar_id(participante_id, "deputado")})
    if data_inicio or data_fim:
        condicoes.append(intervalo_de_datas("data_inicio", data_inicio, data_fim))
    if ignorar_cancelados:
        # $ne: diferente de.
        condicoes.append({"situacao": {"$ne": "Cancelada"}})
    return paginar(get_db().eventos, condicoes, "data_inicio", ordem, pagina, tamanho)
