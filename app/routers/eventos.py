import logging

from fastapi import APIRouter, HTTPException, Query

from app.database import get_db
from app.schemas import EventoAtualizar, EventoCriar
from app.utils import (
    buscar_ou_404,
    exigir_campos,
    exigir_existentes,
    exigir_registro_manual,
    novo_id,
    validar_id,
)

router = APIRouter(prefix="/eventos", tags=["Eventos"])
logger = logging.getLogger("api_camara.eventos")
COLECAO, PREFIXO, ROTULO = "eventos", "evento", "Evento"


def colecao():
    return get_db()[COLECAO]


@router.post("/", status_code=201)
def criar(evento: EventoCriar):
    exigir_existentes("deputados", evento.participantes_ids, "Participante(s)")
    doc = evento.model_dump()
    doc["_id"] = novo_id(PREFIXO)
    doc["origem"] = "manual"  # a reimportação não apaga registros manuais
    colecao().insert_one(doc)
    logger.info("%s criado: %s", ROTULO, doc["_id"])
    return doc


@router.get("/")
def listar(skip: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100)):
    return list(colecao().find().sort("_id", 1).skip(skip).limit(limit))


@router.get("/{id}")
def buscar(id: str):
    return buscar_ou_404(COLECAO, validar_id(id, PREFIXO), ROTULO)


@router.put("/{id}")
def atualizar(id: str, evento: EventoAtualizar):
    id = validar_id(id, PREFIXO)
    exigir_registro_manual(COLECAO, id, ROTULO)
    dados = evento.model_dump(exclude_none=True)
    exigir_campos(dados)
    exigir_existentes("deputados", dados.get("participantes_ids"), "Participante(s)")
    if colecao().update_one({"_id": id, "origem": "manual"}, {"$set": dados}).matched_count == 0:
        raise HTTPException(status_code=404, detail=f"{ROTULO} não encontrado")
    logger.info("%s atualizado: %s (%s)", ROTULO, id, ", ".join(dados))
    return colecao().find_one({"_id": id})


@router.delete("/{id}", status_code=204)
def deletar(id: str):
    id = validar_id(id, PREFIXO)
    exigir_registro_manual(COLECAO, id, ROTULO)
    if colecao().delete_one({"_id": id, "origem": "manual"}).deleted_count == 0:
        raise HTTPException(status_code=404, detail=f"{ROTULO} não encontrado")
    logger.info("%s removido: %s", ROTULO, id)