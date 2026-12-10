"""Estatísticas calculadas com aggregate() (Pessoa 3).

Um pipeline é uma lista de estágios executados em ordem:
  $match   filtra os documentos (como o find)
  $group   agrupa e calcula somas, contagens e médias
  $sort    ordena
  $limit   limita a quantidade de resultados
  $lookup  busca dados em outra coleção (parecido com um JOIN)
  $project escolhe e renomeia os campos da resposta

Os valores são somados em centavos e só divididos por 100 no $project.
"""


def em_reais(campo: str) -> dict:
    """Divide um campo em centavos por 100 e arredonda para 2 casas."""
    return {"$round": [{"$divide": [campo, 100]}, 2]}


def despesas_por_deputado(db, ano=None, limite=10):
    """Deputados que mais gastaram. O $lookup traz o nome e o partido da coleção deputados."""
    pipeline = []
    if ano:
        pipeline.append({"$match": {"ano": ano}})
    pipeline += [
        {"$group": {
            "_id": "$deputado_id",
            "total": {"$sum": "$valor_liquido_centavos"},
            "quantidade": {"$sum": 1},
        }},
        {"$sort": {"total": -1}},
        {"$limit": limite},
        {"$lookup": {
            "from": "deputados",       # coleção de onde vêm os dados
            "localField": "_id",       # campo deste resultado (o deputado_id agrupado)
            "foreignField": "_id",     # campo correspondente em deputados
            "as": "deputado",          # nome da lista com os documentos encontrados
        }},
        {"$unwind": "$deputado"},      # transforma a lista "deputado" em um único documento
        {"$project": {
            "_id": 0,
            "deputado_id": "$_id",
            "nome": "$deputado.nome",
            "partido": "$deputado.sigla_partido",
            "quantidade": 1,
            "total_reais": em_reais("$total"),
        }},
    ]
    return list(db.despesas.aggregate(pipeline))


def despesas_por_tipo(db, ano=None, deputado_id=None):
    """Soma, contagem e média dos gastos por tipo de despesa."""
    filtro = {}
    if ano:
        filtro["ano"] = ano
    if deputado_id:
        filtro["deputado_id"] = deputado_id
    pipeline = [
        {"$match": filtro},
        {"$group": {
            "_id": "$tipo_despesa",
            "total": {"$sum": "$valor_liquido_centavos"},
            "quantidade": {"$sum": 1},
            "media": {"$avg": "$valor_liquido_centavos"},
        }},
        {"$sort": {"total": -1}},
        {"$project": {
            "_id": 0,
            "tipo_despesa": "$_id",
            "quantidade": 1,
            "total_reais": em_reais("$total"),
            "media_reais": em_reais("$media"),
        }},
    ]
    return list(db.despesas.aggregate(pipeline))


def despesas_por_mes(db, ano=None, deputado_id=None):
    """Total gasto em cada mês, em ordem cronológica."""
    filtro = {}
    if ano:
        filtro["ano"] = ano
    if deputado_id:
        filtro["deputado_id"] = deputado_id
    pipeline = [
        {"$match": filtro},
        {"$group": {
            "_id": {"ano": "$ano", "mes": "$mes"},   # agrupa pela combinação de ano e mês
            "total": {"$sum": "$valor_liquido_centavos"},
            "quantidade": {"$sum": 1},
        }},
        {"$sort": {"_id.ano": 1, "_id.mes": 1}},
        {"$project": {
            "_id": 0,
            "ano": "$_id.ano",
            "mes": "$_id.mes",
            "quantidade": 1,
            "total_reais": em_reais("$total"),
        }},
    ]
    return list(db.despesas.aggregate(pipeline))


def maiores_fornecedores(db, ano=None, limite=10):
    """Empresas (CNPJ) que mais receberam pagamentos da cota parlamentar."""
    # $ne: ignora as despesas sem CNPJ (pagas a pessoas físicas ou sem informação).
    filtro = {"cnpj_fornecedor": {"$ne": None}}
    if ano:
        filtro["ano"] = ano
    pipeline = [
        {"$match": filtro},
        {"$group": {
            "_id": "$cnpj_fornecedor",
            "fornecedor": {"$first": "$fornecedor"},   # um dos nomes usados com esse CNPJ
            "total": {"$sum": "$valor_liquido_centavos"},
            "quantidade": {"$sum": 1},
        }},
        {"$sort": {"total": -1}},
        {"$limit": limite},
        {"$project": {
            "_id": 0,
            "cnpj": "$_id",
            "fornecedor": 1,
            "quantidade": 1,
            "total_reais": em_reais("$total"),
        }},
    ]
    return list(db.despesas.aggregate(pipeline))


def deputados_por_partido(db):
    """Quantidade de deputados de cada partido."""
    pipeline = [
        {"$group": {"_id": "$sigla_partido", "deputados": {"$sum": 1}}},
        {"$sort": {"deputados": -1, "_id": 1}},
        {"$project": {"_id": 0, "partido": "$_id", "deputados": 1}},
    ]
    return list(db.deputados.aggregate(pipeline))


def proposicoes_por_tipo(db, ano=None):
    """Quantidade de proposições de cada tipo (PL, PEC, REQ...)."""
    pipeline = []
    if ano:
        pipeline.append({"$match": {"ano": ano}})
    pipeline += [
        {"$group": {"_id": "$sigla_tipo", "quantidade": {"$sum": 1}}},
        {"$sort": {"quantidade": -1, "_id": 1}},
        {"$project": {"_id": 0, "sigla_tipo": "$_id", "quantidade": 1}},
    ]
    return list(db.proposicoes.aggregate(pipeline))
