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
- A API devolve muitas despesas com o valor líquido de sinal trocado (ex.: documento 35000.0,
  glosa 0.0 e líquido -35000.0). Por isso o valor líquido é recalculado como documento − glosa.
- CPF, e-mail, telefone e data de nascimento não são importados; do fornecedor, só CNPJ.
- Deputados repetidos na listagem são unificados.
- Reimportar não duplica: usa upsert; nas despesas, troca apenas os registros oficiais.
  Documentos com `origem: camara` só mudam pela reimportação: a API os trata como somente leitura.

## Organização

    app/config.py        variáveis de ambiente
    app/database.py      conexão, coleções e índices
    app/main.py          aplicação FastAPI (/, /health)
    app/schemas.py       modelos Pydantic (validação do que a API recebe)
    app/utils.py         validação de IDs, buscas, referências e regra de somente leitura
    app/routers/         CRUD de cada coleção (partidos, deputados, despesas, proposições, eventos)
    scripts/camara_api.py            coleta (paginação, novas tentativas, cache)
    scripts/camara_transformacao.py  limpeza e transformação
    scripts/importar_dados.py        carga no MongoDB
    app/filtros.py                   funções de apoio: $regex, intervalo de datas e paginação
    app/agregacoes.py                pipelines de agregação (aggregate)
    app/graficos.py                  gráficos com matplotlib
    app/routers/consultas.py         rotas /consultas
    app/routers/estatisticas.py      rotas /estatisticas
    app/routers/graficos.py          rotas /graficos
    scripts/exemplos_consultas.py    gera docs/exemplos_consultas.md e docs/graficos/
    tests/                           testes das consultas, do CRUD e da transformação

Tecnologias: Python 3.10+, FastAPI, PyMongo, MongoDB, python-dotenv, matplotlib.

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

## CRUD (`/partidos`, `/deputados`, `/despesas`, `/proposicoes`, `/eventos`)

Todas as cinco coleções têm as mesmas rotas:

| Método | Rota | O que faz | Códigos |
|---|---|---|---|
| `POST` | `/{colecao}/` | cria um registro (`insert_one`) | 201, 400, 422 |
| `GET` | `/{colecao}/` | lista com `skip` e `limit`, ordenada por `_id` (`find`) | 200 |
| `GET` | `/{colecao}/{id}` | consulta um registro (`find_one`) | 200, 400, 404 |
| `PUT` | `/{colecao}/{id}` | altera só os campos enviados (`update_one`) | 200, 400, 403, 404, 422 |
| `DELETE` | `/{colecao}/{id}` | remove o registro (`delete_one`) | 204, 400, 403, 404, 409 |

Regras:

- **Registros criados pela API** recebem `_id` no formato `manual_<tipo>_<12 caracteres>` e `origem: "manual"`.
- **Registros importados da Câmara são somente leitura** (como no projeto do professor): `PUT` e `DELETE`
  devolvem **403**. Só os criados pela API podem ser alterados ou apagados, e a reimportação não os apaga.
- **Referências são validadas** antes de gravar: partido, deputado, autores e participantes precisam existir (400).
- **Exclusão bloqueada (409)** quando o registro ainda é usado: um partido com deputados, ou um deputado com
  despesas, autoria de proposições ou participação em eventos. Remova ou altere esses registros antes.
- **`update_many`**: `sigla_partido` é uma cópia da sigla guardada em cada deputado. Ao mudar a `sigla` de um
  partido (`PUT /partidos/{id}`), um único `update_many` atualiza todos os deputados desse partido.
  A resposta informa quantos foram alterados em `deputados_atualizados`.
- IDs fora do padrão (`camara_deputado_123` ou `manual_deputado_abc123`) devolvem 400.

### Métodos de persistência usados

| Método | Onde |
|---|---|
| `insert_one` | `POST` das cinco coleções |
| `insert_many` | importação das despesas (`scripts/importar_dados.py`) |
| `find` / `find_one` | listagens, consultas e `GET` por ID |
| `update_one` | `PUT` das cinco coleções |
| `update_many` | `PUT /partidos/{id}`, ao mudar a sigla |
| `delete_one` | `DELETE` das cinco coleções |
| `delete_many` | importação, ao substituir as despesas oficiais de um deputado |
| `aggregate` | `/estatisticas` e `/graficos` |

## Consultas, estatísticas e gráficos

### Consultas com filtros e paginação (`/consultas`)

Todos os filtros são opcionais. Cada filtro informado vira uma condição, e as condições
são combinadas com `$and`. As rotas aceitam `pagina` e `tamanho` (paginação com `skip()` e
`limit()`), e algumas aceitam `ordenar` e `ordem` (`asc` ou `desc`), usados no `sort()`.
A resposta mostra o `total` de resultados, o `filtro` enviado ao MongoDB e os `itens` da página.

| Rota | Filtros |
|---|---|
| `GET /consultas/deputados` | `nome`, `partidos` (ex.: `PT,PL`), `uf`, `sexo` |
| `GET /consultas/despesas` | `deputado_id`, `ano`, `tipo_despesa`, `fornecedor`, `data_inicio`, `data_fim`, `valor_acima_de`, `valor_abaixo_de` |
| `GET /consultas/proposicoes` | `texto`, `sigla_tipo`, `ano`, `autor_id`, `data_inicio`, `data_fim` |
| `GET /consultas/eventos` | `tipo`, `orgao`, `participante_id`, `data_inicio`, `data_fim`, `ignorar_cancelados` |

Onde cada operador pedido no enunciado é usado:

| Operador | Onde | Exemplo |
|---|---|---|
| `$gte` e `$lte` | intervalo de datas (`data_inicio` e `data_fim`) | `/consultas/despesas?data_inicio=2025-01-01&data_fim=2025-03-31` |
| `$gt` | despesas acima de um valor | `/consultas/despesas?valor_acima_de=1000` |
| `$lt` | despesas abaixo de um valor | `/consultas/despesas?valor_abaixo_de=50` |
| `$in` | deputados de um ou mais partidos | `/consultas/deputados?partidos=PT,PL` |
| `$ne` | eventos que não foram cancelados; fornecedores com CNPJ | `/consultas/eventos?ignorar_cancelados=true` |
| `$or` | nome no nome parlamentar ou civil; texto na ementa ou nas palavras-chave | `/consultas/proposicoes?texto=saúde` |
| `$and` | junta todos os filtros informados | `/consultas/despesas?ano=2025&tipo_despesa=combust` |
| `$regex` | buscas por parte do texto, sem diferenciar maiúsculas | `/consultas/deputados?nome=silva` |

Detalhes:

- As datas são gravadas como texto `AAAA-MM-DD`. Nesse formato a ordem alfabética é igual
  à ordem das datas, então `$gte` e `$lte` funcionam direto.
- Os valores são informados em reais e convertidos para centavos antes de filtrar.
- Datas em outro formato devolvem 422, `data_inicio` depois de `data_fim` devolve 400 e IDs
  fora do padrão (`camara_deputado_123`) também devolvem 400.

### Estatísticas com `aggregate()` (`/estatisticas`)

| Rota | O que mostra | Estágios |
|---|---|---|
| `GET /estatisticas/despesas/por-deputado` | deputados que mais gastaram | `$match`, `$group`, `$sort`, `$limit`, `$lookup`, `$unwind`, `$project` |
| `GET /estatisticas/despesas/por-tipo` | soma, quantidade e média por tipo de despesa | `$match`, `$group`, `$sort`, `$project` |
| `GET /estatisticas/despesas/por-mes` | total gasto em cada mês | `$match`, `$group`, `$sort`, `$project` |
| `GET /estatisticas/despesas/fornecedores` | empresas que mais receberam | `$match` com `$ne`, `$group`, `$sort`, `$limit`, `$project` |
| `GET /estatisticas/deputados/por-partido` | quantidade de deputados por partido | `$group`, `$sort`, `$project` |
| `GET /estatisticas/proposicoes/por-tipo` | quantidade de proposições por tipo | `$group`, `$sort`, `$project` |

Todas aceitam `ano`. O `$lookup` está em `despesas/por-deputado`: a despesa só guarda o
`deputado_id`, e o `$lookup` busca o nome e o partido na coleção `deputados`.
Os valores são somados em centavos e divididos por 100 só no `$project`.

### Índices

Além dos índices criados na importação, foram incluídos:

- `despesas`: `deputado_id` + `valor_liquido_centavos` (decrescente), para listar as
  despesas de um deputado das maiores para as menores.
- `eventos`: `orgaos.sigla`, para filtrar os eventos de um órgão.

O script de exemplos usa `explain()` para comparar quantos documentos o MongoDB examina
nessas buscas com e sem índice.

### Gráficos (`/graficos`)

Abra no navegador para ver a imagem. Todos aceitam `ano`.

- `GET /graficos/despesas-por-deputado`: barras com os 10 deputados que mais gastaram
- `GET /graficos/despesas-por-tipo`: barras com os gastos por tipo de despesa
- `GET /graficos/despesas-por-mes`: linha com a evolução dos gastos mês a mês

### Exemplos de consultas e resultados

Depois de importar os dados, rode:

    python -m scripts.exemplos_consultas

O script executa as consultas e grava em [`docs/exemplos_consultas.md`](docs/exemplos_consultas.md)
a requisição e o resultado de cada uma, a comparação dos índices e os gráficos (em `docs/graficos/`).

### Testes

    pip install -r requirements-dev.txt
    pytest

Os testes usam um banco separado (`camara_deputados_teste`) com dados fictícios, criado e
apagado a cada execução. Se o MongoDB não estiver ligado, eles são pulados.
`tests/test_consultas.py` cobre consultas, estatísticas e gráficos; `tests/test_crud.py` cobre o CRUD,
a regra de somente leitura, o `update_many` e as exclusões bloqueadas.
