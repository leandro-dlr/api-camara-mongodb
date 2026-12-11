"""Coleta e importa os dados da Câmara dos Deputados para o MongoDB.

Exemplos: python -m scripts.importar_dados --limite-deputados 3   (amostra rápida)
          python -m scripts.importar_dados                        (carga completa)
          python -m scripts.importar_dados --uf CE --anos 2025 2026 --atualizar
"""
import argparse
import logging
from collections import Counter

from pymongo import ReplaceOne
from pymongo.database import Database

from app.database import criar_indices, get_db
from scripts.camara_api import CamaraAPI
from scripts.camara_transformacao import (
    transformar_deputado,
    transformar_despesa,
    transformar_evento,
    transformar_partido,
    transformar_proposicao,
)

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger("importar_camara")


def gravar(db: Database, colecao: str, documentos: list[dict]) -> None:
    """Upsert: rodar a importação outra vez não duplica registros."""
    if documentos:
        db[colecao].bulk_write(
            [ReplaceOne({"_id": d["_id"]}, d, upsert=True) for d in documentos], ordered=False
        )
    logger.info("%s: %d documentos gravados", colecao, len(documentos))


def importar_deputados(db, api, uf: str, legislatura: int, limite: int) -> list[int]:
    lista = api.listar("/deputados", {"siglaUf": uf, "idLegislatura": legislatura, "itens": 100})
    # A lista pode repetir um deputado (ex.: troca de partido).
    ids = list(dict.fromkeys(item["id"] for item in lista))
    if limite:
        ids = ids[:limite]
    gravar(db, "deputados", [transformar_deputado(api.obter(f"/deputados/{i}")) for i in ids])
    return ids


def importar_partidos(db, api) -> None:
    ids = {item["id"] for item in api.listar("/partidos", {"itens": 100})}
    # Garante que todo partido referenciado por um deputado também exista.
    for deputado in db.deputados.find({"origem": "camara"}, {"partido_id": 1}):
        referencia = deputado.get("partido_id")
        if referencia:
            ids.add(int(referencia.rsplit("_", 1)[-1]))
    gravar(db, "partidos", [transformar_partido(api.obter(f"/partidos/{i}")) for i in sorted(ids)])


def importar_despesas(db, api, deputados: list[int], anos: list[int]) -> None:
    total = 0
    for deputado in deputados:
        linhas = api.listar(f"/deputados/{deputado}/despesas", {"ano": anos, "itens": 100})
        repetidas: Counter = Counter()
        documentos = []
        for linha in linhas:
            chave = str(sorted(linha.items()))
            documentos.append(transformar_despesa(linha, deputado, repetidas[chave]))
            repetidas[chave] += 1
        # Substitui só os dados oficiais deste deputado; registros manuais ficam.
        db.despesas.delete_many(
            {"origem": "camara", "deputado_id": f"camara_deputado_{deputado}", "ano": {"$in": anos}}
        )
        if documentos:
            db.despesas.insert_many(documentos, ordered=False)
        total += len(documentos)
        logger.info("despesas: deputado %s, %d registros", deputado, len(documentos))
    logger.info("despesas: %d documentos gravados", total)


def importar_proposicoes(db, api, deputados: list[int], anos: list[int], limite: int) -> None:
    ids: dict[int, None] = {}  # conjunto que preserva a ordem
    for deputado in deputados:
        lista = api.listar(
            "/proposicoes",
            {"idDeputadoAutor": deputado, "ano": anos, "itens": 100, "ordenarPor": "id", "ordem": "DESC"},
            limite=limite,
        )
        ids.update(dict.fromkeys(item["id"] for item in lista))
    logger.info("proposicoes: buscando detalhes de %d (pode demorar)", len(ids))
    documentos = []
    for numero, i in enumerate(ids, start=1):
        documentos.append(
            transformar_proposicao(api.obter(f"/proposicoes/{i}"), api.listar(f"/proposicoes/{i}/autores"))
        )
        if numero % 50 == 0:
            logger.info("proposicoes: %d de %d", numero, len(ids))
    gravar(db, "proposicoes", documentos)


def importar_eventos(db, api, deputados: list[int], anos: list[int]) -> None:
    eventos: dict[int, dict] = {}
    participantes: dict[int, set[int]] = {}
    for deputado, ano in ((d, a) for d in deputados for a in anos):
        lista = api.listar(
            f"/deputados/{deputado}/eventos",
            {"dataInicio": f"{ano}-01-01", "dataFim": f"{ano}-12-31", "itens": 100},
        )
        for item in lista:
            eventos[item["id"]] = item
            participantes.setdefault(item["id"], set()).add(deputado)
    gravar(db, "eventos", [transformar_evento(e, participantes[i]) for i, e in eventos.items()])


def importar(db, api, uf="CE", legislatura=57, anos=(2025, 2026),
             limite_deputados=0, limite_proposicoes=50) -> None:
    anos = list(anos)
    deputados = importar_deputados(db, api, uf.upper(), legislatura, limite_deputados)
    if not deputados:
        raise ValueError("Nenhum deputado encontrado. Confira a UF e a legislatura.")
    importar_partidos(db, api)
    importar_despesas(db, api, deputados, anos)
    importar_proposicoes(db, api, deputados, anos, limite_proposicoes)
    importar_eventos(db, api, deputados, anos)
    criar_indices(db)


def main() -> None:
    p = argparse.ArgumentParser(description="Importar dados da Câmara dos Deputados para o MongoDB")
    p.add_argument("--uf", default="CE")
    p.add_argument("--legislatura", type=int, default=57)
    p.add_argument("--anos", type=int, nargs="+", default=[2025, 2026])
    p.add_argument("--limite-deputados", type=int, default=0, help="0 importa todos")
    p.add_argument("--limite-proposicoes", type=int, default=50, help="por deputado; 0 importa todas")
    p.add_argument("--atualizar", action="store_true", help="ignora o cache e baixa de novo")
    args = p.parse_args()
    if len(args.uf) != 2 or not args.uf.isalpha():
        p.error("UF inválida")
    if args.limite_deputados < 0 or args.limite_proposicoes < 0:
        p.error("Limites devem ser >= 0")

    db = get_db()
    db.client.admin.command("ping")  # erro explícito se o MongoDB não estiver ligado
    importar(db, CamaraAPI(usar_cache=not args.atualizar), args.uf, args.legislatura,
             args.anos, args.limite_deputados, args.limite_proposicoes)
    print("Importação finalizada. Índices criados nas 5 coleções.")


if __name__ == "__main__":
    main()
