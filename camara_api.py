"""Coleta na API de Dados Abertos da Câmara (somente biblioteca padrão).

Cada resposta é guardada em dados/cache. Se a importação cair no meio,
rodar de novo aproveita o que já foi baixado.
"""
import hashlib
import http.client
import json
import logging
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BASE_URL = "https://dadosabertos.camara.leg.br/api/v2"
PASTA_CACHE = Path(__file__).resolve().parents[1] / "dados" / "cache"
logger = logging.getLogger("camara_api")


class ErroColeta(RuntimeError):
    """A API não respondeu depois de todas as tentativas."""


class CamaraAPI:
    def __init__(self, usar_cache: bool = True, pausa: float = 0.2, tentativas: int = 6):
        self.usar_cache = usar_cache
        self.pausa = pausa  # intervalo entre chamadas, para não sobrecarregar a API
        self.tentativas = tentativas

    def _baixar(self, url: str) -> dict:
        arquivo = PASTA_CACHE / f"{hashlib.sha1(url.encode()).hexdigest()}.json"
        if self.usar_cache and arquivo.is_file():
            return json.loads(arquivo.read_text(encoding="utf-8"))

        pedido = Request(url, headers={"Accept": "application/json", "User-Agent": "trabalho-qxd0099"})
        for tentativa in range(1, self.tentativas + 1):
            try:
                time.sleep(self.pausa)
                with urlopen(pedido, timeout=30) as resposta:
                    conteudo = json.load(resposta)
                break
            except HTTPError as erro:
                # Erros 4xx (exceto 429) não melhoram com nova tentativa.
                if erro.code < 500 and erro.code != 429:
                    raise ErroColeta(f"HTTP {erro.code} em {url}") from erro
                falha = erro
            except (OSError, http.client.HTTPException, json.JSONDecodeError) as erro:
                # OSError cobre URLError, timeout e queda de conexão; HTTPException cobre
                # respostas cortadas pelo meio (IncompleteRead); JSONDecodeError, JSON incompleto.
                falha = erro
            if tentativa == self.tentativas:
                raise ErroColeta(f"Falha ao acessar {url}: {falha}") from falha
            logger.warning("Tentativa %d falhou (%s). Repetindo...", tentativa, falha)
            time.sleep(2 ** tentativa)

        PASTA_CACHE.mkdir(parents=True, exist_ok=True)
        arquivo.write_text(json.dumps(conteudo, ensure_ascii=False), encoding="utf-8")
        return conteudo

    def obter(self, caminho: str) -> dict:
        """Um único registro, ex.: /deputados/{id}."""
        return self._baixar(f"{BASE_URL}{caminho}")["dados"]

    def listar(self, caminho: str, parametros: dict | None = None, limite: int = 0) -> list[dict]:
        """Lista completa, seguindo o link 'next' de cada página. limite=0 traz tudo."""
        url = f"{BASE_URL}{caminho}"
        if parametros:
            url += "?" + urlencode(parametros, doseq=True)
        itens: list[dict] = []
        while url:
            resposta = self._baixar(url)
            itens.extend(resposta.get("dados", []))
            if limite and len(itens) >= limite:
                return itens[:limite]
            url = next((x["href"] for x in resposta.get("links", []) if x.get("rel") == "next"), None)
        return itens
