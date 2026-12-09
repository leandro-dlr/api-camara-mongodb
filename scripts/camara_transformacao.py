"""Transformação do JSON da Câmara em documentos do MongoDB.

Não importa CPF, e-mail, telefone nem data de nascimento, mesmo que existam
na resposta da API. Datas ficam em texto ISO (AAAA-MM-DD) e valores em centavos.
"""
import hashlib
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation


def texto(valor) -> str | None:
    v = str(valor if valor is not None else "").strip()
    return v or None


def inteiro(valor) -> int | None:
    try:
        return int(valor)
    except (ValueError, TypeError):
        return None


def data_iso(valor) -> str | None:
    """Aceita '2025-03-10' ou '2025-03-10T14:00' e devolve só a data."""
    v = texto(valor)
    return v[:10] if v else None


def centavos(valor) -> int | None:
    if valor is None or valor == "":
        return None
    try:
        return int((Decimal(str(valor)) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    except InvalidOperation:
        return None


def id_da_uri(uri) -> int | None:
    """'.../deputados/123' -> 123."""
    return inteiro(str(uri or "").rstrip("/").rsplit("/", 1)[-1])


def identificador(prefixo: str, valor) -> str:
    if valor in (None, ""):
        raise ValueError("Registro sem identificador")
    return f"camara_{prefixo}_{valor}"


def so_cnpj(documento) -> str | None:
    """Guarda o documento do fornecedor apenas se for CNPJ (pessoa jurídica)."""
    digitos = "".join(c for c in str(documento or "") if c.isdigit())
    return digitos if len(digitos) == 14 else None


def transformar_partido(r: dict) -> dict:
    status = r.get("status") or {}
    lider = status.get("lider") or {}
    return {
        "_id": identificador("partido", r.get("id")),
        "origem": "camara",
        "id_camara": inteiro(r.get("id")),
        "sigla": texto(r.get("sigla")),
        "nome": texto(r.get("nome")),
        "numero_eleitoral": inteiro(r.get("numeroEleitoral")),
        "situacao": texto(status.get("situacao")),
        "total_membros": inteiro(status.get("totalMembros")),
        "total_posse": inteiro(status.get("totalPosse")),
        "id_legislatura": inteiro(status.get("idLegislatura")),
        "data_status": data_iso(status.get("data")),
        "lider": texto(lider.get("nome")),
        "url_logo": texto(r.get("urlLogo")),
    }


def transformar_deputado(r: dict) -> dict:
    status = r.get("ultimoStatus") or {}
    gabinete = status.get("gabinete") or {}
    partido = id_da_uri(status.get("uriPartido"))
    return {
        "_id": identificador("deputado", r.get("id")),
        "origem": "camara",
        "id_camara": inteiro(r.get("id")),
        "nome": texto(status.get("nome")) or texto(r.get("nomeCivil")),
        "nome_civil": texto(r.get("nomeCivil")),
        "nome_eleitoral": texto(status.get("nomeEleitoral")),
        "sigla_partido": texto(status.get("siglaPartido")),
        "partido_id": identificador("partido", partido) if partido else None,
        "uf": texto(status.get("siglaUf")),
        "id_legislatura": inteiro(status.get("idLegislatura")),
        "situacao": texto(status.get("situacao")),
        "condicao_eleitoral": texto(status.get("condicaoEleitoral")),
        "data_status": data_iso(status.get("data")),
        "sexo": texto(r.get("sexo")),
        "uf_nascimento": texto(r.get("ufNascimento")),
        "municipio_nascimento": texto(r.get("municipioNascimento")),
        "escolaridade": texto(r.get("escolaridade")),
        "url_foto": texto(status.get("urlFoto")),
        # Relacionamento 1:1 incorporado.
        "gabinete": {
            "nome": texto(gabinete.get("nome")),
            "predio": texto(gabinete.get("predio")),
            "andar": texto(gabinete.get("andar")),
            "sala": texto(gabinete.get("sala")),
        },
    }


def transformar_despesa(r: dict, deputado: int, ocorrencia: int = 0) -> dict:
    # A API não fornece um ID único por despesa: ele é derivado do conteúdo.
    partes = [deputado] + [r.get(k) for k in (
        "ano", "mes", "codDocumento", "numDocumento", "parcela", "codLote",
        "tipoDespesa", "valorDocumento", "valorLiquido")] + [ocorrencia]
    resumo = hashlib.sha1("|".join(map(str, partes)).encode()).hexdigest()[:16]
    documento = centavos(r.get("valorDocumento"))
    glosa = centavos(r.get("valorGlosa")) or 0
    liquido = centavos(r.get("valorLiquido"))
    # A API devolve muitas despesas com o valor líquido de sinal trocado
    # (ex.: documento 35000.0, glosa 0.0, líquido -35000.0). Pela definição,
    # líquido = documento - glosa, então o valor é recalculado a partir dos outros dois.
    if documento is not None:
        liquido = documento - glosa
    return {
        "_id": identificador("despesa", f"{deputado}_{resumo}"),
        "origem": "camara",
        "deputado_id": identificador("deputado", deputado),
        "ano": inteiro(r.get("ano")),
        "mes": inteiro(r.get("mes")),
        "tipo_despesa": texto(r.get("tipoDespesa")),
        "tipo_documento": texto(r.get("tipoDocumento")),
        "numero_documento": texto(r.get("numDocumento")),
        "data_documento": data_iso(r.get("dataDocumento")),
        "valor_documento_centavos": documento,
        "valor_glosa_centavos": centavos(r.get("valorGlosa")),
        "valor_liquido_centavos": liquido,
        "fornecedor": texto(r.get("nomeFornecedor")),
        "cnpj_fornecedor": so_cnpj(r.get("cnpjCpfFornecedor")),
        "url_documento": texto(r.get("urlDocumento")),
    }


def transformar_proposicao(r: dict, autores: list[dict]) -> dict:
    status = r.get("statusProposicao") or {}
    ids = {id_da_uri(a.get("uri")) for a in autores if "/deputados/" in str(a.get("uri") or "")}
    return {
        "_id": identificador("proposicao", r.get("id")),
        "origem": "camara",
        "id_camara": inteiro(r.get("id")),
        "sigla_tipo": texto(r.get("siglaTipo")),
        "descricao_tipo": texto(r.get("descricaoTipo")),
        "numero": inteiro(r.get("numero")),
        "ano": inteiro(r.get("ano")),
        "ementa": texto(r.get("ementa")),
        "palavras_chave": texto(r.get("keywords")),
        "data_apresentacao": data_iso(r.get("dataApresentacao")),
        "situacao": texto(status.get("descricaoSituacao")),
        "orgao_atual": texto(status.get("siglaOrgao")),
        "data_ultimo_status": data_iso(status.get("dataHora")),
        "url_inteiro_teor": texto(r.get("urlInteiroTeor")),
        # N:N: referências aos autores. Pode incluir deputados de outras UFs.
        "autores_ids": [identificador("deputado", i) for i in sorted(i for i in ids if i)],
        "autores_nomes": [a["nome"] for a in autores if a.get("nome")],
    }


def transformar_evento(r: dict, participantes: set[int]) -> dict:
    local = r.get("localCamara") or {}
    return {
        "_id": identificador("evento", r.get("id")),
        "origem": "camara",
        "id_camara": inteiro(r.get("id")),
        "tipo": texto(r.get("descricaoTipo")),
        "descricao": texto(r.get("descricao")),
        "situacao": texto(r.get("situacao")),
        "data_inicio": data_iso(r.get("dataHoraInicio")),
        "data_hora_inicio": texto(r.get("dataHoraInicio")),
        "data_hora_fim": texto(r.get("dataHoraFim")),
        "local": texto(local.get("nome")) or texto(r.get("localExterno")),
        "orgaos": [
            {"sigla": texto(o.get("sigla")), "nome": texto(o.get("nome"))}
            for o in r.get("orgaos") or []
        ],
        "url_registro": texto(r.get("urlRegistro")),
        # N:N: somente os participantes que estão entre os deputados importados.
        "participantes_ids": [identificador("deputado", i) for i in sorted(participantes)],
    }
