import logging

from fastapi import APIRouter, HTTPException, Query

from app.database import get_db
from app.schemas import PartidoAtualizar, PartidoCriar
from app.utils import (
    buscar_ou_404,
    exigir_campos,
    exigir_registro_manual,
    novo_id,
    validar_id,
)

router = APIRouter(prefix="/partidos", tags=["Partidos"])
logger = logging.getLogger("api_camara.partidos")
COLECAO, PREFIXO, ROTULO = "partidos", "partido", "Partido"


def colecao():
    return get_db()[COLECAO]


@router.post("/", status_code=201)
def criar(partido: PartidoCriar):
    doc = partido.model_dump()
    doc["sigla"] = doc["sigla"].upper()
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
def atualizar(id: str, partido: PartidoAtualizar):
    id = validar_id(id, PREFIXO)
    antigo = exigir_registro_manual(COLECAO, id, ROTULO)
    dados = partido.model_dump(exclude_none=True)
    exigir_campos(dados)
    if "sigla" in dados:
        dados["sigla"] = dados["sigla"].upper()
    if colecao().update_one({"_id": id, "origem": "manual"}, {"$set": dados}).matched_count == 0:
        raise HTTPException(status_code=404, detail=f"{ROTULO} não encontrado(a)")

    # A sigla também fica copiada em cada deputado (deputados.sigla_partido).
    # update_many atualiza essa cópia em todos os deputados do partido de uma vez.
    deputados_atualizados = 0
    if "sigla" in dados and dados["sigla"] != antigo.get("sigla"):
        resultado = get_db()["deputados"].update_many(
            {"partido_id": id}, {"$set": {"sigla_partido": dados["sigla"]}}
        )
        deputados_atualizados = resultado.modified_count
    logger.info("%s atualizado: %s (%s); deputados atualizados: %d",
                ROTULO, id, ", ".join(dados), deputados_atualizados)
    return {**colecao().find_one({"_id": id}), "deputados_atualizados": deputados_atualizados}


@router.delete("/{id}", status_code=204)
def deletar(id: str):
    id = validar_id(id, PREFIXO)
    exigir_registro_manual(COLECAO, id, ROTULO)
    # Integridade: não remove partido que ainda é referenciado por deputados.
    em_uso = get_db()["deputados"].count_documents({"partido_id": id})
    if em_uso:
        raise HTTPException(
            status_code=409, detail=f"Partido em uso por {em_uso} deputado(s); altere-os antes."
        )
    if colecao().delete_one({"_id": id, "origem": "manual"}).deleted_count == 0:
        raise HTTPException(status_code=404, detail=f"{ROTULO} não encontrado(a)")
    logger.info("%s removido: %s", ROTULO, id)
