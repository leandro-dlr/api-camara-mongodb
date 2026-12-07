# API Câmara dos Deputados — Dados Abertos

Trabalho Prático 3 — QXD0099, Desenvolvimento de Software para Persistência (UFC Quixadá).

## Fonte dos dados

API de Dados Abertos da Câmara dos Deputados: https://dadosabertos.camara.leg.br
(base `https://dadosabertos.camara.leg.br/api/v2`).

Recorte padrão: deputados do Ceará na 57ª legislatura; despesas, proposições e eventos de 2025 e 2026.
Para limitar o volume, são buscadas até 50 proposições por deputado (`--limite-proposicoes 0` traz todas).
Os partidos são os listados pela API mais os referenciados pelos deputados.

## Coleções

| Coleção | Principais atributos |
|---|---|
| `partidos` | sigla, nome, numero_eleitoral, situacao, total_membros, total_posse, lider, data_status |
| `deputados` | nome, nome_civil, sigla_partido, partido_id, uf, situacao, escolaridade, gabinete |
| `despesas` | deputado_id, ano, mes, tipo_despesa, data_documento, valor_liquido_centavos, fornecedor |
| `proposicoes` | sigla_tipo, numero, ano, ementa, data_apresentacao, situacao, orgao_atual, autores_ids |
| `eventos` | tipo, descricao, situacao, data_inicio, local, orgaos, participantes_ids |

Todos têm `_id` em texto (ex.: `camara_deputado_123`) e `origem` (`camara` ou `manual`).

## Relacionamentos e justificativas

| Relação | Tipo | Como | Por quê |
|---|---|---|---|
| deputado → gabinete | 1:1 | incorporado | pequeno e sempre lido junto com o deputado |
| partido → deputados | 1:N | `deputados.partido_id` | o partido é consultado sozinho e compartilhado |
| deputado → despesas | 1:N | `despesas.deputado_id` | lista que cresce sem limite; incorporar estouraria o documento |
| proposições ↔ deputados | N:N | `proposicoes.autores_ids` | várias autorias nos dois sentidos |
| eventos ↔ deputados | N:N | `eventos.participantes_ids` | idem |
| evento → órgãos | 1:N | incorporado | poucos itens, usados só no contexto do evento |

`sigla_partido` e `autores_nomes` são repetidos de propósito, para listar sem `$lookup`.
Autores de outros estados aparecem em `autores_ids` mesmo sem documento em `deputados`.

## Limpeza e transformação

- Textos vazios viram `null`; datas ficam em ISO (`AAAA-MM-DD`), o que permite `$gte` e `$lte`.
- Dinheiro é guardado em centavos (inteiro), para evitar erros de ponto flutuante.
- CPF, e-mail, telefone e data de nascimento não são importados; do fornecedor, só CNPJ.
- Deputados repetidos na listagem são unificados.
- Reimportar não duplica: usa upsert; nas despesas, troca apenas os registros oficiais.
  Alterações manuais em documentos com `origem: camara` são sobrescritas.

## Organização

    app/config.py        variáveis de ambiente
    app/database.py      conexão, coleções e índices
    app/main.py          aplicação FastAPI (/, /health)
    app/routers/         rotas
    scripts/camara_api.py            coleta (paginação, novas tentativas, cache)
    scripts/camara_transformacao.py  limpeza e transformação
    scripts/importar_dados.py        carga no MongoDB

Tecnologias: Python 3.10+, FastAPI, PyMongo, MongoDB, python-dotenv.

## Instalação e execução

Pré-requisito: MongoDB local em execução ou um cluster no MongoDB Atlas.

    python -m venv .venv
    source .venv/bin/activate          # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    cp .env.example .env               # Windows: copy .env.example .env
    python -m scripts.importar_dados --limite-deputados 3   # amostra
    python -m scripts.importar_dados                        # completo
    uvicorn app.main:app --reload

Acesse http://127.0.0.1:8000/docs. A rota `/health` mostra a quantidade de documentos por coleção.

## Para as próximas etapas

- Registros criados pela API devem ter `_id` próprio (ex.: `local_<uuid>`) e `origem: "manual"`.
- Somar valores em centavos e dividir por 100 só na resposta.
- Registrar os routers em `app/main.py`.
