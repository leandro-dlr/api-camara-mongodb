# Exemplos de consultas e resultados

Gerado por `python -m scripts.exemplos_consultas` com os dados importados. Nas consultas, cada item mostra só os campos principais.

## Deputados de dois partidos ($in)

`GET /consultas/deputados?partidos=PT,PL&tamanho=3` → 200

```json
{
  "pagina": 1,
  "tamanho": 3,
  "total": 8,
  "total_paginas": 3,
  "filtro": {
    "$and": [
      {
        "sigla_partido": {
          "$in": [
            "PT",
            "PL"
          ]
        }
      }
    ]
  },
  "itens": [
    {
      "_id": "camara_deputado_220657",
      "nome": "André Fernandes",
      "sigla_partido": "PL",
      "uf": "CE"
    },
    {
      "_id": "camara_deputado_204481",
      "nome": "Dr. Jaziel",
      "sigla_partido": "PL",
      "uf": "CE"
    },
    {
      "_id": "camara_deputado_230088",
      "nome": "Dra. Mayra Pinheiro",
      "sigla_partido": "PL",
      "uf": "CE"
    }
  ]
}
```

## Busca por nome ($or + $regex)

`GET /consultas/deputados?nome=silva&tamanho=3` → 200

```json
{
  "pagina": 1,
  "tamanho": 3,
  "total": 3,
  "total_paginas": 1,
  "filtro": {
    "$and": [
      {
        "$or": [
          {
            "nome": {
              "$regex": "silva",
              "$options": "i"
            }
          },
          {
            "nome_civil": {
              "$regex": "silva",
              "$options": "i"
            }
          }
        ]
      }
    ]
  },
  "itens": [
    {
      "_id": "camara_deputado_225730",
      "nome": "Enfermeira Ana Paula",
      "sigla_partido": "PODE",
      "uf": "CE"
    },
    {
      "_id": "camara_deputado_141464",
      "nome": "José Airton Félix Cirilo",
      "sigla_partido": "PT",
      "uf": "CE"
    },
    {
      "_id": "camara_deputado_220658",
      "nome": "Luiz Gastão",
      "sigla_partido": "PSD",
      "uf": "CE"
    }
  ]
}
```

## Despesas de um deputado no 1º trimestre, das maiores para as menores ($gte, $lte, sort)

`GET /consultas/despesas?deputado_id=camara_deputado_74454&data_inicio=2025-01-01&data_fim=2025-03-31&ordenar=valor_liquido_centavos&ordem=desc&tamanho=3` → 200

```json
{
  "pagina": 1,
  "tamanho": 3,
  "total": 11,
  "total_paginas": 4,
  "filtro": {
    "$and": [
      {
        "deputado_id": "camara_deputado_74454"
      },
      {
        "data_documento": {
          "$gte": "2025-01-01",
          "$lte": "2025-03-31"
        }
      }
    ]
  },
  "itens": [
    {
      "_id": "camara_despesa_74454_d1bd866fcdd209ca",
      "deputado_id": "camara_deputado_74454",
      "data_documento": "2025-03-18",
      "tipo_despesa": "DIVULGAÇÃO DA ATIVIDADE PARLAMENTAR.",
      "fornecedor": "CARNAUBA ASSESSORIA DE COM E PIBLICIDADE",
      "valor_liquido_reais": 45000.0
    },
    {
      "_id": "camara_despesa_74454_d26df241f6fcd985",
      "deputado_id": "camara_deputado_74454",
      "data_documento": "2025-02-19",
      "tipo_despesa": "DIVULGAÇÃO DA ATIVIDADE PARLAMENTAR.",
      "fornecedor": "CARNAUBA ASSESSORIA DE COM E PIBLICIDADE",
      "valor_liquido_reais": 40000.0
    },
    {
      "_id": "camara_despesa_74454_f6e934a13d1d1f20",
      "deputado_id": "camara_deputado_74454",
      "data_documento": "2025-01-23",
      "tipo_despesa": "DIVULGAÇÃO DA ATIVIDADE PARLAMENTAR.",
      "fornecedor": "CARNAUBA ASSESSORIA DE COM E PIBLICIDADE",
      "valor_liquido_reais": 35000.0
    }
  ]
}
```

## Despesas com combustível acima de R$ 1.000 ($regex + $gt)

`GET /consultas/despesas?tipo_despesa=combust&valor_acima_de=1000&tamanho=3` → 200

```json
{
  "pagina": 1,
  "tamanho": 3,
  "total": 120,
  "total_paginas": 40,
  "filtro": {
    "$and": [
      {
        "tipo_despesa": {
          "$regex": "combust",
          "$options": "i"
        }
      },
      {
        "valor_liquido_centavos": {
          "$gt": 100000
        }
      }
    ]
  },
  "itens": [
    {
      "_id": "camara_despesa_141464_8c8c074c3dbc5fee",
      "deputado_id": "camara_deputado_141464",
      "data_documento": "2026-12-07",
      "tipo_despesa": "COMBUSTÍVEIS E LUBRIFICANTES.",
      "fornecedor": "DAMPETRO COMERCIO DE DERIVADOS DE PETROLEO LTDA",
      "valor_liquido_reais": 9392.0
    },
    {
      "_id": "camara_despesa_178866_474746059f6bc5f7",
      "deputado_id": "camara_deputado_178866",
      "data_documento": "2026-12-01",
      "tipo_despesa": "COMBUSTÍVEIS E LUBRIFICANTES.",
      "fornecedor": "AUTO POSTO VICENTTE PIRES LTDA",
      "valor_liquido_reais": 1442.27
    },
    {
      "_id": "camara_despesa_133439_1e85c4be2ee598ea",
      "deputado_id": "camara_deputado_133439",
      "data_documento": "2026-11-30",
      "tipo_despesa": "COMBUSTÍVEIS E LUBRIFICANTES.",
      "fornecedor": "ORGANIZACAO HELIO MEIRELES PETROLEO LTDA",
      "valor_liquido_reais": 2555.0
    }
  ]
}
```

## Segunda página das despesas abaixo de R$ 50 ($lt, skip e limit)

`GET /consultas/despesas?valor_abaixo_de=50&pagina=2&tamanho=3` → 200

```json
{
  "pagina": 2,
  "tamanho": 3,
  "total": 1402,
  "total_paginas": 468,
  "filtro": {
    "$and": [
      {
        "valor_liquido_centavos": {
          "$lt": 5000
        }
      }
    ]
  },
  "itens": [
    {
      "_id": "camara_despesa_74295_1e4c035b000ba802",
      "deputado_id": "camara_deputado_74295",
      "data_documento": "2026-11-23",
      "tipo_despesa": "SERVIÇO DE TÁXI, PEDÁGIO E ESTACIONAMENTO",
      "fornecedor": "COOPERATIVA DOS TAXISTAS AUTONOMOS DO DISTRITO FEDERAL LTDA - COOPERTAXI",
      "valor_liquido_reais": 24.0
    },
    {
      "_id": "camara_despesa_204541_7434c49403e213fe",
      "deputado_id": "camara_deputado_204541",
      "data_documento": "2026-11-22",
      "tipo_despesa": "SERVIÇO DE TÁXI, PEDÁGIO E ESTACIONAMENTO",
      "fornecedor": "UBER DO BRASIL TECNOLOGIA LTDA.",
      "valor_liquido_reais": 32.54
    },
    {
      "_id": "camara_despesa_204541_88fb7f3a9ff0028e",
      "deputado_id": "camara_deputado_204541",
      "data_documento": "2026-11-22",
      "tipo_despesa": "SERVIÇO DE TÁXI, PEDÁGIO E ESTACIONAMENTO",
      "fornecedor": "UBER DO BRASIL TECNOLOGIA LTDA.",
      "valor_liquido_reais": 41.98
    }
  ]
}
```

## Proposições que falam de saúde ($or + $regex)

`GET /consultas/proposicoes?texto=saúde&tamanho=3` → 200

```json
{
  "pagina": 1,
  "tamanho": 3,
  "total": 82,
  "total_paginas": 28,
  "filtro": {
    "$and": [
      {
        "$or": [
          {
            "ementa": {
              "$regex": "saúde",
              "$options": "i"
            }
          },
          {
            "palavras_chave": {
              "$regex": "saúde",
              "$options": "i"
            }
          }
        ]
      }
    ]
  },
  "itens": [
    {
      "_id": "camara_proposicao_2663707",
      "sigla_tipo": "INC",
      "numero": 1796,
      "ano": 2026,
      "data_apresentacao": "2026-12-09",
      "ementa": "Solicita à Controladoria-Geral da União a apuração da denúncia de compra de votos com verbas da Saúde, noticiada sob o título \"Governo acena com liberação de emendas para aprovar ajuste\", com oferta de R$ 10 milhões a deputados e de R$ 30 milhões a senadores, a identificação dos parlamentares e dos entes beneficiados e o rastreamento da destinação final dos recursos para evitar desvios."
    },
    {
      "_id": "camara_proposicao_2663808",
      "sigla_tipo": "INC",
      "numero": 1797,
      "ano": 2026,
      "data_apresentacao": "2026-12-09",
      "ementa": "Solicita à Polícia Federal a instauração de inquérito policial para apurar a denúncia de compra de votos com verbas da Saúde, noticiada sob o título \"Governo acena com liberação de emendas para aprovar ajuste\", com oferta de R$ 10 milhões a deputados e de R$ 30 milhões a senadores, a identificação de beneficiários e responsáveis e a destinação dos recursos, para evitar o desvio de dinheiro público."
    },
    {
      "_id": "camara_proposicao_2659237",
      "sigla_tipo": "PL",
      "numero": 5956,
      "ano": 2026,
      "data_apresentacao": "2026-11-24",
      "ementa": "Altera a Lei nº 9.294, de 15 de julho de 1996, para tornar obrigatória, nas embalagens de produtos fumígenos derivados do tabaco, advertência sanitária sobre os danos da exposição à fumaça e aos resíduos do tabaco à saúde dos animais domésticos."
    }
  ]
}
```

## Proposições de um autor (relação N:N)

`GET /consultas/proposicoes?autor_id=camara_deputado_66385&tamanho=3` → 200

```json
{
  "pagina": 1,
  "tamanho": 3,
  "total": 21,
  "total_paginas": 7,
  "filtro": {
    "$and": [
      {
        "autores_ids": "camara_deputado_66385"
      }
    ]
  },
  "itens": [
    {
      "_id": "camara_proposicao_2627583",
      "sigla_tipo": "REQ",
      "numero": 3131,
      "ano": 2026,
      "data_apresentacao": "2026-05-25",
      "ementa": "Requer, nos termos do art. 104 do Regimento Interno da Câmara dos Deputados, a retirada de tramitação da Emenda nº 1 apresentada à PEC nº 221/2019"
    },
    {
      "_id": "camara_proposicao_2623604",
      "sigla_tipo": "PEC",
      "numero": 9,
      "ano": 2026,
      "data_apresentacao": "2026-05-12",
      "ementa": "Altera o art. 228 da Constituição Federal, para reduzir a idade mínima de imputabilidade penal, nas condições que estabelece."
    },
    {
      "_id": "camara_proposicao_2617166",
      "sigla_tipo": "RCP",
      "numero": 2,
      "ano": 2026,
      "data_apresentacao": "2026-04-16",
      "ementa": "Requer, nos termos do § 3º do art. 58 da Constituição Federal e dos arts. 35, 36 e 37, do Regimento Interno da Câmara dos Deputados, a criação de Comissão Parlamentar de Inquérito, com a finalidade de investigar a prática de atos de crueldade contra animais e as circunstâncias que envolveram a morte do Cão Orelha, ocorrida em Florianópolis/SC, em 2026."
    }
  ]
}
```

## Eventos de um órgão, sem os cancelados ($ne)

`GET /consultas/eventos?orgao=PLEN&ignorar_cancelados=true&tamanho=3` → 200

```json
{
  "pagina": 1,
  "tamanho": 3,
  "total": 212,
  "total_paginas": 71,
  "filtro": {
    "$and": [
      {
        "orgaos.sigla": "PLEN"
      },
      {
        "situacao": {
          "$ne": "Cancelada"
        }
      }
    ]
  },
  "itens": [
    {
      "_id": "camara_evento_85690",
      "tipo": "Sessão Deliberativa",
      "data_inicio": "2026-12-09",
      "situacao": "Em Andamento",
      "orgaos": [
        {
          "sigla": "PLEN",
          "nome": "Plenário"
        }
      ]
    },
    {
      "_id": "camara_evento_85671",
      "tipo": "Sessão Deliberativa",
      "data_inicio": "2026-12-08",
      "situacao": "Encerrada",
      "orgaos": [
        {
          "sigla": "PLEN",
          "nome": "Plenário"
        }
      ]
    },
    {
      "_id": "camara_evento_85651",
      "tipo": "Sessão Deliberativa",
      "data_inicio": "2026-12-04",
      "situacao": "Encerrada",
      "orgaos": [
        {
          "sigla": "PLEN",
          "nome": "Plenário"
        }
      ]
    }
  ]
}
```

## Deputados que mais gastaram ($group + $lookup)

`GET /estatisticas/despesas/por-deputado?ano=2025&limite=5` → 200

```json
[
  {
    "quantidade": 259,
    "deputado_id": "camara_deputado_204486",
    "nome": "Mauro Benevides Filho",
    "partido": "UNIÃO",
    "total_reais": 602281.03
  },
  {
    "quantidade": 264,
    "deputado_id": "camara_deputado_220658",
    "nome": "Luiz Gastão",
    "partido": "PSD",
    "total_reais": 597455.64
  },
  {
    "quantidade": 715,
    "deputado_id": "camara_deputado_141470",
    "nome": "José Guimarães",
    "partido": "PT",
    "total_reais": 594733.58
  },
  {
    "quantidade": 195,
    "deputado_id": "camara_deputado_178997",
    "nome": "Moses Rodrigues",
    "partido": "UNIÃO",
    "total_reais": 588669.44
  },
  {
    "quantidade": 257,
    "deputado_id": "camara_deputado_204488",
    "nome": "Célio Studart",
    "partido": "PSD",
    "total_reais": 586959.72
  }
]
```

## Gastos por tipo: soma, contagem e média

`GET /estatisticas/despesas/por-tipo?ano=2025` → 200

```json
[
  {
    "quantidade": 933,
    "tipo_despesa": "DIVULGAÇÃO DA ATIVIDADE PARLAMENTAR.",
    "total_reais": 5652776.39,
    "media_reais": 6058.71
  },
  {
    "quantidade": 2950,
    "tipo_despesa": "PASSAGEM AÉREA - SIGEPA",
    "total_reais": 2859591.65,
    "media_reais": 969.35
  },
  {
    "quantidade": 189,
    "tipo_despesa": "LOCAÇÃO OU FRETAMENTO DE VEÍCULOS AUTOMOTORES",
    "total_reais": 1419071.51,
    "media_reais": 7508.31
  },
  {
    "quantidade": 521,
    "tipo_despesa": "MANUTENÇÃO DE ESCRITÓRIO DE APOIO À ATIVIDADE PARLAMENTAR",
    "total_reais": 843875.32,
    "media_reais": 1619.72
  },
  {
    "quantidade": 1972,
    "tipo_despesa": "COMBUSTÍVEIS E LUBRIFICANTES.",
    "total_reais": 748539.41,
    "media_reais": 379.58
  },
  {
    "quantidade": 59,
    "tipo_despesa": "COMPLEMENTAÇÃO DO AUXÍLIO-MORADIA",
    "total_reais": 159562.37,
    "media_reais": 2704.45
  },
  {
    "quantidade": 6,
    "tipo_despesa": "LOCAÇÃO OU FRETAMENTO DE AERONAVES",
    "total_reais": 120360.0,
    "media_reais": 20060.0
  },
  {
    "quantidade": 535,
    "tipo_despesa": "TELEFONIA",
    "total_reais": 112787.88,
    "media_reais": 210.82
  }
]
```

## Gastos por mês

`GET /estatisticas/despesas/por-mes?ano=2025` → 200

```json
[
  {
    "quantidade": 485,
    "ano": 2025,
    "mes": 1,
    "total_reais": 812577.88
  },
  {
    "quantidade": 696,
    "ano": 2025,
    "mes": 2,
    "total_reais": 1022515.78
  },
  {
    "quantidade": 647,
    "ano": 2025,
    "mes": 3,
    "total_reais": 964649.62
  },
  {
    "quantidade": 710,
    "ano": 2025,
    "mes": 4,
    "total_reais": 1050727.7
  },
  {
    "quantidade": 696,
    "ano": 2025,
    "mes": 5,
    "total_reais": 1068988.71
  },
  {
    "quantidade": 601,
    "ano": 2025,
    "mes": 6,
    "total_reais": 991666.07
  },
  {
    "quantidade": 660,
    "ano": 2025,
    "mes": 7,
    "total_reais": 1093781.59
  },
  {
    "quantidade": 741,
    "ano": 2025,
    "mes": 8,
    "total_reais": 1120801.69
  }
]
```

## Maiores fornecedores ($ne)

`GET /estatisticas/despesas/fornecedores?ano=2025&limite=5` → 200

```json
[
  {
    "fornecedor": "TAM",
    "quantidade": 2382,
    "cnpj": "02012862000160",
    "total_reais": 2119946.57
  },
  {
    "fornecedor": "GOL",
    "quantidade": 527,
    "cnpj": "07575651000159",
    "total_reais": 716947.77
  },
  {
    "fornecedor": "A DE LIMA CARDOSO",
    "quantidade": 26,
    "cnpj": "32083360000190",
    "total_reais": 508306.85
  },
  {
    "fornecedor": "CARNAUBA ASSESSORIA DE COM E PIBLICIDADE",
    "quantidade": 13,
    "cnpj": "23558127000126",
    "total_reais": 450167.85
  },
  {
    "fornecedor": "LA SERVIÇOS, CONSULTORIA E MARKETING LTDA",
    "quantidade": 11,
    "cnpj": "45055318000108",
    "total_reais": 310000.0
  }
]
```

## Deputados por partido

`GET /estatisticas/deputados/por-partido` → 200

```json
[
  {
    "deputados": 6,
    "partido": "PL"
  },
  {
    "deputados": 6,
    "partido": "PSD"
  },
  {
    "deputados": 4,
    "partido": "MDB"
  },
  {
    "deputados": 4,
    "partido": "UNIÃO"
  },
  {
    "deputados": 3,
    "partido": "PSB"
  },
  {
    "deputados": 2,
    "partido": "PDT"
  },
  {
    "deputados": 2,
    "partido": "PP"
  },
  {
    "deputados": 2,
    "partido": "PT"
  }
]
```

## Proposições por tipo

`GET /estatisticas/proposicoes/por-tipo` → 200

```json
[
  {
    "quantidade": 365,
    "sigla_tipo": "REQ"
  },
  {
    "quantidade": 264,
    "sigla_tipo": "PL"
  },
  {
    "quantidade": 48,
    "sigla_tipo": "EMC"
  },
  {
    "quantidade": 25,
    "sigla_tipo": "RIC"
  },
  {
    "quantidade": 25,
    "sigla_tipo": "SLD"
  },
  {
    "quantidade": 24,
    "sigla_tipo": "INC"
  },
  {
    "quantidade": 23,
    "sigla_tipo": "PEC"
  },
  {
    "quantidade": 20,
    "sigla_tipo": "DOC"
  }
]
```

## Índices

Mesma busca executada com índice e sem índice (lendo a coleção inteira), pelo `explain()`.

| Busca | Documentos examinados com índice | Sem índice | Retornados |
|---|---|---|---|
| `despesas.find({"deputado_id": "camara_deputado_74454"})` | 95 | 12975 | 95 |
| `eventos.find({"orgaos.sigla": "PLEN"})` | 212 | 2678 | 212 |

## Gráficos

`GET /graficos/despesas-por-deputado?ano=2025`

![despesas-por-deputado](graficos/despesas-por-deputado.png)

`GET /graficos/despesas-por-tipo?ano=2025`

![despesas-por-tipo](graficos/despesas-por-tipo.png)

`GET /graficos/despesas-por-mes?ano=2025`

![despesas-por-mes](graficos/despesas-por-mes.png)
