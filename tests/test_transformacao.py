"""Teste da correção do valor líquido das despesas na importação."""
from scripts.camara_transformacao import transformar_despesa


def test_valor_liquido_com_sinal_trocado_e_corrigido():
    # Exemplo real da API: documento 35000.0, glosa 0.0 e líquido -35000.0.
    linha = {"ano": 2026, "mes": 1, "tipoDespesa": "DIVULGAÇÃO DA ATIVIDADE PARLAMENTAR.",
             "valorDocumento": 35000.0, "valorGlosa": 0.0, "valorLiquido": -35000.0}
    assert transformar_despesa(linha, 74454)["valor_liquido_centavos"] == 3500000


def test_glosa_e_descontada():
    linha = {"ano": 2025, "mes": 3, "valorDocumento": 100.0, "valorGlosa": 20.0, "valorLiquido": 80.0}
    assert transformar_despesa(linha, 1)["valor_liquido_centavos"] == 8000
