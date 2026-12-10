"""Gráficos em PNG feitos com matplotlib (Pessoa 3)."""
import io

import matplotlib

matplotlib.use("Agg")  # desenha sem abrir janela, necessário dentro de uma API
import matplotlib.pyplot as plt  # noqa: E402

COR = "#257de0"


def reais(valor: float) -> str:
    """Formata no padrão brasileiro, sem centavos: 12345.6 -> 'R$ 12.346'."""
    return "R$ " + f"{valor:,.0f}".replace(",", ".")


def para_png(figura) -> bytes:
    """Salva a figura em memória e devolve os bytes da imagem."""
    buffer = io.BytesIO()
    figura.savefig(buffer, format="png", dpi=120, bbox_inches="tight")
    plt.close(figura)
    return buffer.getvalue()


def barras(nomes: list[str], valores: list[float], titulo: str, em_reais: bool = True) -> bytes:
    """Gráfico de barras horizontais, com o maior valor no topo."""
    figura, eixo = plt.subplots(figsize=(9, 0.45 * max(len(nomes), 1) + 1.5))
    # Inverte as listas porque o matplotlib desenha a primeira barra embaixo.
    eixo.barh(nomes[::-1], valores[::-1], color=COR)
    for posicao, valor in enumerate(valores[::-1]):
        texto = reais(valor) if em_reais else str(valor)
        # Valor negativo: a barra vai para a esquerda, então o texto fica à esquerda dela.
        lado = "left" if valor >= 0 else "right"
        eixo.text(valor, posicao, f" {texto} ", va="center", ha=lado, fontsize=9)
    eixo.set_title(titulo, loc="left", fontweight="bold")
    eixo.spines[["top", "right"]].set_visible(False)
    eixo.set_xticks([])  # os valores já aparecem no fim de cada barra
    if valores:
        # Deixa espaço para o texto dos dois lados, incluindo valores negativos.
        menor, maior = min(0, min(valores)), max(0, max(valores))
        folga = (maior - menor) * 0.25 or 1
        eixo.set_xlim(menor - (folga if menor < 0 else 0), maior + folga)
    return para_png(figura)


def linha(rotulos: list[str], valores: list[float], titulo: str) -> bytes:
    """Gráfico de linha para mostrar a evolução ao longo dos meses."""
    figura, eixo = plt.subplots(figsize=(9, 4))
    eixo.plot(rotulos, valores, color=COR, marker="o")
    eixo.set_title(titulo, loc="left", fontweight="bold")
    eixo.spines[["top", "right"]].set_visible(False)
    eixo.grid(axis="y", alpha=0.3)
    eixo.set_ylim(bottom=0)
    eixo.yaxis.set_major_formatter(lambda valor, _: reais(valor))
    plt.setp(eixo.get_xticklabels(), rotation=45, ha="right")
    return para_png(figura)
