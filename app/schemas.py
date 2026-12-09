"""Modelos Pydantic: definem e validam os dados recebidos pela API.

Valores monetários ficam em centavos e datas em texto AAAA-MM-DD,
seguindo o padrão usado pelo script de importação.
"""
from pydantic import BaseModel, Field

DATA = r"^\d{4}-\d{2}-\d{2}$"
UF = r"^[A-Za-z]{2}$"


# ---------- Partidos ----------
class PartidoCriar(BaseModel):
    sigla: str = Field(min_length=1, max_length=20, examples=["ABC"])
    nome: str = Field(min_length=2, examples=["Partido Exemplo"])
    numero_eleitoral: int | None = Field(None, ge=0)
    situacao: str | None = None
    total_membros: int | None = Field(None, ge=0)
    total_posse: int | None = Field(None, ge=0)
    id_legislatura: int | None = None
    lider: str | None = None
    url_logo: str | None = None


class PartidoAtualizar(BaseModel):
    sigla: str | None = Field(None, min_length=1, max_length=20)
    nome: str | None = Field(None, min_length=2)
    numero_eleitoral: int | None = Field(None, ge=0)
    situacao: str | None = None
    total_membros: int | None = Field(None, ge=0)
    total_posse: int | None = Field(None, ge=0)
    id_legislatura: int | None = None
    lider: str | None = None
    url_logo: str | None = None


# ---------- Deputados ----------
class Gabinete(BaseModel):
    nome: str | None = None
    predio: str | None = None
    andar: str | None = None
    sala: str | None = None


class DeputadoCriar(BaseModel):
    nome: str = Field(min_length=2, examples=["Fulano de Tal"])
    nome_civil: str | None = None
    nome_eleitoral: str | None = None
    sigla_partido: str | None = None
    partido_id: str | None = Field(None, examples=["camara_partido_36844"])
    uf: str = Field(pattern=UF, examples=["CE"])
    id_legislatura: int | None = None
    situacao: str | None = None
    condicao_eleitoral: str | None = None
    sexo: str | None = Field(None, pattern=r"^[MF]$")
    uf_nascimento: str | None = Field(None, pattern=UF)
    municipio_nascimento: str | None = None
    escolaridade: str | None = None
    url_foto: str | None = None
    gabinete: Gabinete | None = None


class DeputadoAtualizar(BaseModel):
    """Todos os campos opcionais: só o que for enviado é alterado."""
    nome: str | None = Field(None, min_length=2)
    nome_civil: str | None = None
    nome_eleitoral: str | None = None
    sigla_partido: str | None = None
    partido_id: str | None = None
    uf: str | None = Field(None, pattern=UF)
    id_legislatura: int | None = None
    situacao: str | None = None
    condicao_eleitoral: str | None = None
    sexo: str | None = Field(None, pattern=r"^[MF]$")
    uf_nascimento: str | None = Field(None, pattern=UF)
    municipio_nascimento: str | None = None
    escolaridade: str | None = None
    url_foto: str | None = None
    gabinete: Gabinete | None = None


# ---------- Despesas ----------
class DespesaCriar(BaseModel):
    deputado_id: str = Field(examples=["camara_deputado_204554"])
    ano: int = Field(ge=1900, le=2100)
    mes: int = Field(ge=1, le=12)
    tipo_despesa: str = Field(min_length=2)
    tipo_documento: str | None = None
    numero_documento: str | None = None
    data_documento: str | None = Field(None, pattern=DATA, examples=["2025-03-10"])
    valor_documento_centavos: int | None = Field(None, ge=0)
    valor_glosa_centavos: int | None = Field(None, ge=0)
    valor_liquido_centavos: int | None = Field(None, ge=0)
    fornecedor: str | None = None
    cnpj_fornecedor: str | None = Field(None, pattern=r"^\d{14}$")
    url_documento: str | None = None


class DespesaAtualizar(BaseModel):
    deputado_id: str | None = None
    ano: int | None = Field(None, ge=1900, le=2100)
    mes: int | None = Field(None, ge=1, le=12)
    tipo_despesa: str | None = Field(None, min_length=2)
    tipo_documento: str | None = None
    numero_documento: str | None = None
    data_documento: str | None = Field(None, pattern=DATA)
    valor_documento_centavos: int | None = Field(None, ge=0)
    valor_glosa_centavos: int | None = Field(None, ge=0)
    valor_liquido_centavos: int | None = Field(None, ge=0)
    fornecedor: str | None = None
    cnpj_fornecedor: str | None = Field(None, pattern=r"^\d{14}$")
    url_documento: str | None = None


# ---------- Proposições ----------
class ProposicaoCriar(BaseModel):
    sigla_tipo: str = Field(min_length=1, examples=["PL"])
    descricao_tipo: str | None = None
    numero: int | None = Field(None, ge=0)
    ano: int = Field(ge=1900, le=2100)
    ementa: str = Field(min_length=3)
    palavras_chave: str | None = None
    data_apresentacao: str | None = Field(None, pattern=DATA)
    situacao: str | None = None
    orgao_atual: str | None = None
    data_ultimo_status: str | None = Field(None, pattern=DATA)
    url_inteiro_teor: str | None = None
    autores_ids: list[str] = Field(default_factory=list)
    autores_nomes: list[str] = Field(default_factory=list)


class ProposicaoAtualizar(BaseModel):
    sigla_tipo: str | None = Field(None, min_length=1)
    descricao_tipo: str | None = None
    numero: int | None = Field(None, ge=0)
    ano: int | None = Field(None, ge=1900, le=2100)
    ementa: str | None = Field(None, min_length=3)
    palavras_chave: str | None = None
    data_apresentacao: str | None = Field(None, pattern=DATA)
    situacao: str | None = None
    orgao_atual: str | None = None
    data_ultimo_status: str | None = Field(None, pattern=DATA)
    url_inteiro_teor: str | None = None
    autores_ids: list[str] | None = None
    autores_nomes: list[str] | None = None


# ---------- Eventos ----------
class OrgaoEvento(BaseModel):
    sigla: str | None = None
    nome: str | None = None


class EventoCriar(BaseModel):
    tipo: str = Field(min_length=2, examples=["Reunião Deliberativa"])
    descricao: str | None = None
    situacao: str | None = None
    data_inicio: str = Field(pattern=DATA, examples=["2025-03-10"])
    data_hora_inicio: str | None = None
    data_hora_fim: str | None = None
    local: str | None = None
    orgaos: list[OrgaoEvento] = Field(default_factory=list)
    url_registro: str | None = None
    participantes_ids: list[str] = Field(default_factory=list)


class EventoAtualizar(BaseModel):
    tipo: str | None = Field(None, min_length=2)
    descricao: str | None = None
    situacao: str | None = None
    data_inicio: str | None = Field(None, pattern=DATA)
    data_hora_inicio: str | None = None
    data_hora_fim: str | None = None
    local: str | None = None
    orgaos: list[OrgaoEvento] | None = None
    url_registro: str | None = None
    participantes_ids: list[str] | None = None