import logging

from fastapi import APIRouter, HTTPException, Query

from app.database import get_db
from app.schemas import ProposicaoAtualizar, ProposicaoCriar
from app.utils import (
    buscar_ou_404,
    exigir_campos,
    exigir_existentes,
    exigir_registro_manual,
    novo_id,
    validar_id,
)

router = APIRouter(prefix="/proposicoes", tags=["Proposições"])
logger = logging.getLogger("api_camara.proposicoes")
COLECAO, PREFIXO, ROTULO = "proposicoes", "proposicao", "Proposição"


def colecao():
    return get_db()[COLECAO]


@router.post("/", status_code=201)
def criar(proposicao: ProposicaoCriar):
    exigir_existentes("deputados", proposicao.autores_ids, "Autor(es)")
    doc = proposicao.model_dump()
    doc["sigla_tipo"] = doc["sigla_tipo"].upper()
    doc["_id"] = novo_id(PREFIXO)
    doc["origem"] = "manual"  # a reimportação não apaga registros manuais
    colecao().insert_one(doc)
    logger.info("%s criada: %s", ROTULO, doc["_id"])
    return doc


@router.get("/")
def listar(skip: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100)):
    return list(colecao().find().sort("_id", 1).skip(skip).limit(limit))


@router.get("/{id}")
def buscar(id: str):
    return buscar_ou_404(COLECAO, validar_id(id, PREFIXO), ROTULO)


@router.put("/{id}")
def atualizar(id: str, proposicao: ProposicaoAtualizar):
    id = validar_id(id, PREFIXO)
    exigir_registro_manual(COLECAO, id, ROTULO)
    dados = proposicao.model_dump(exclude_none=True)
    exigir_campos(dados)
    if "sigla_tipo" in dados:
        dados["sigla_tipo"] = dados["sigla_tipo"].upper()
    exigir_existentes("deputados", dados.get("autores_ids"), "Autor(es)")
    if colecao().update_one({"_id": id, "origem": "manual"}, {"$set": dados}).matched_count == 0:
        raise HTTPException(status_code=404, detail=f"{ROTULO} não encontrada")
    logger.info("%s atualizada: %s (%s)", ROTULO, id, ", ".join(dados))
    return colecao().find_one({"_id": id})


@router.delete("/{id}", status_code=204)
def deletar(id: str):
    id = validar_id(id, PREFIXO)
    exigir_registro_manual(COLECAO, id, ROTULO)
    if colecao().delete_one({"_id": id, "origem": "manual"}).deleted_count == 0:
        raise HTTPException(status_code=404, detail=f"{ROTULO} não encontrada")
    logger.info("%s removida: %s", ROTULO, id)
