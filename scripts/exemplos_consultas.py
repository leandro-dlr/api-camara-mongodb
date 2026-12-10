"""Gera docs/exemplos_consultas.md e docs/graficos/ com resultados reais do banco (Pessoa 3).

Rode depois da importação:  python -m scripts.exemplos_consultas
"""
import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.database import criar_indices, get_db
from app.main import app

PASTA = Path("docs")

# Campos mostrados de cada item nas rotas /consultas, para o arquivo não ficar enorme.
CAMPOS = {
    "deputados": ["_id", "nome", "sigla_partido", "uf"],
    "despesas": ["_id", "deputado_id", "data_documento", "tipo_despesa", "fornecedor", "valor_liquido_reais"],
    "proposicoes": ["_id", "sigla_tipo", "numero", "ano", "data_apresentacao", "ementa"],
    "eventos": ["_id", "tipo", "data_inicio", "situacao", "orgaos"],
}


def resumir(colecao: str, resposta: dict) -> dict:
    """Mantém só os campos principais dos itens de uma consulta paginada."""
    itens = [{campo: item.get(campo) for campo in CAMPOS[colecao]} for item in resposta["itens"]]
    return {**resposta, "itens": itens}


def comparar_indice(db, colecao: str, filtro: dict) -> str:
    """Executa a mesma busca com e sem índice e compara os documentos examinados."""
    com = db[colecao].find(filtro).explain()["executionStats"]
    # hint({"$natural": 1}) obriga o MongoDB a ler a coleção inteira, sem índice.
    sem = db[colecao].find(filtro).hint([("$natural", 1)]).explain()["executionStats"]
    return (f"| `{colecao}.find({json.dumps(filtro, ensure_ascii=False)})` | "
            f"{com['totalDocsExamined']} | {sem['totalDocsExamined']} | {com['nReturned']} |")


def main():
    db = get_db()
    if db.despesas.count_documents({}) == 0:
        raise SystemExit("Banco vazio. Rode antes: python -m scripts.importar_dados")
    criar_indices(db)

    # Valores que existem no banco, para os exemplos não voltarem vazios.
    # O ano com mais despesas (o ano atual costuma estar incompleto).
    ano = max(db.despesas.distinct("ano"), key=lambda a: db.despesas.count_documents({"ano": a}))
    despesa = db.despesas.find_one({"ano": ano}, sort=[("valor_liquido_centavos", -1)])
    deputado_id = despesa["deputado_id"]
    proposicao = db.proposicoes.find_one({"autores_ids": deputado_id}) or db.proposicoes.find_one() or {}
    autor_id = (proposicao.get("autores_ids") or [deputado_id])[0]
    evento = db.eventos.find_one({"orgaos.0": {"$exists": True}}) or {"orgaos": [{"sigla": "PLEN"}]}
    orgao = evento["orgaos"][0]["sigla"]

    consultas = [
        ("Deputados de dois partidos ($in)", "deputados", "/consultas/deputados?partidos=PT,PL&tamanho=3"),
        ("Busca por nome ($or + $regex)", "deputados", "/consultas/deputados?nome=silva&tamanho=3"),
        ("Despesas de um deputado no 1º trimestre, das maiores para as menores ($gte, $lte, sort)",
         "despesas", f"/consultas/despesas?deputado_id={deputado_id}&data_inicio={ano}-01-01"
                     f"&data_fim={ano}-03-31&ordenar=valor_liquido_centavos&ordem=desc&tamanho=3"),
        ("Despesas com combustível acima de R$ 1.000 ($regex + $gt)", "despesas",
         "/consultas/despesas?tipo_despesa=combust&valor_acima_de=1000&tamanho=3"),
        ("Segunda página das despesas abaixo de R$ 50 ($lt, skip e limit)", "despesas",
         "/consultas/despesas?valor_abaixo_de=50&pagina=2&tamanho=3"),
        ("Proposições que falam de saúde ($or + $regex)", "proposicoes",
         "/consultas/proposicoes?texto=saúde&tamanho=3"),
        ("Proposições de um autor (relação N:N)", "proposicoes", f"/consultas/proposicoes?autor_id={autor_id}&tamanho=3"),
        ("Eventos de um órgão, sem os cancelados ($ne)", "eventos",
         f"/consultas/eventos?orgao={orgao}&ignorar_cancelados=true&tamanho=3"),
    ]
    estatisticas = [
        ("Deputados que mais gastaram ($group + $lookup)", f"/estatisticas/despesas/por-deputado?ano={ano}&limite=5"),
        ("Gastos por tipo: soma, contagem e média", f"/estatisticas/despesas/por-tipo?ano={ano}"),
        ("Gastos por mês", f"/estatisticas/despesas/por-mes?ano={ano}"),
        ("Maiores fornecedores ($ne)", f"/estatisticas/despesas/fornecedores?ano={ano}&limite=5"),
        ("Deputados por partido", "/estatisticas/deputados/por-partido"),
        ("Proposições por tipo", "/estatisticas/proposicoes/por-tipo"),
    ]

    linhas = ["# Exemplos de consultas e resultados", "",
              "Gerado por `python -m scripts.exemplos_consultas` com os dados importados. "
              "Nas consultas, cada item mostra só os campos principais.", ""]
    cliente = TestClient(app)

    for titulo, colecao, url in consultas:
        resposta = cliente.get(url)
        corpo = resumir(colecao, resposta.json()) if resposta.status_code == 200 else resposta.json()
        linhas += [f"## {titulo}", "", f"`GET {url}` → {resposta.status_code}", "",
                   "```json", json.dumps(corpo, ensure_ascii=False, indent=2), "```", ""]

    for titulo, url in estatisticas:
        resposta = cliente.get(url)
        linhas += [f"## {titulo}", "", f"`GET {url}` → {resposta.status_code}", "",
                   "```json", json.dumps(resposta.json()[:8], ensure_ascii=False, indent=2), "```", ""]

    linhas += ["## Índices", "",
               "Mesma busca executada com índice e sem índice (lendo a coleção inteira), pelo `explain()`.", "",
               "| Busca | Documentos examinados com índice | Sem índice | Retornados |", "|---|---|---|---|",
               comparar_indice(db, "despesas", {"deputado_id": deputado_id}),
               comparar_indice(db, "eventos", {"orgaos.sigla": orgao}), ""]

    (PASTA / "graficos").mkdir(parents=True, exist_ok=True)
    linhas += ["## Gráficos", ""]
    for nome in ["despesas-por-deputado", "despesas-por-tipo", "despesas-por-mes"]:
        imagem = cliente.get(f"/graficos/{nome}?ano={ano}").content
        (PASTA / "graficos" / f"{nome}.png").write_bytes(imagem)
        linhas += [f"`GET /graficos/{nome}?ano={ano}`", "", f"![{nome}](graficos/{nome}.png)", ""]

    (PASTA / "exemplos_consultas.md").write_text("\n".join(linhas), encoding="utf-8")
    print("Gerado: docs/exemplos_consultas.md e docs/graficos/")


if __name__ == "__main__":
    main()
