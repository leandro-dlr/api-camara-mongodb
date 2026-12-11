import logging

from fastapi import APIRouter, HTTPException, Query

from app.database import get_db
from app.schemas import DeputadoAtualizar, DeputadoCriar
from app.utils import (
    buscar_ou_404,
    exigir_campos,
    exigir_existentes,
    exigir_registro_manual,
    novo_id,
    validar_id,
)

router = APIRouter(prefix="/deputados", tags=["Deputados"])
logger = logging.getLogger("api_camara.deputados")
COLECAO, PREFIXO, ROTULO = "deputados", "deputado", "Deputado"


def colecao():
    return get_db()[COLECAO]


@router.post("/", status_code=201)
def criar(deputado: DeputadoCriar):
    exigir_existentes("partidos", [deputado.partido_id], "Partido")
    doc = deputado.model_dump()
    doc["uf"] = doc["uf"].upper()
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
def atualizar(id: str, deputado: DeputadoAtualizar):
    id = validar_id(id, PREFIXO)
    exigir_registro_manual(COLECAO, id, ROTULO)
    dados = deputado.model_dump(exclude_none=True)
    exigir_campos(dados)
    if "uf" in dados:
        dados["uf"] = dados["uf"].upper()
    exigir_existentes("partidos", [dados.get("partido_id")], "Partido")
    if colecao().update_one({"_id": id, "origem": "manual"}, {"$set": dados}).matched_count == 0:
        raise HTTPException(status_code=404, detail=f"{ROTULO} não encontrado(a)")
    logger.info("%s atualizado: %s (%s)", ROTULO, id, ", ".join(dados))
    return colecao().find_one({"_id": id})


@router.delete("/{id}", status_code=204)
def deletar(id: str):
    id = validar_id(id, PREFIXO)
    exigir_registro_manual(COLECAO, id, ROTULO)
    # Integridade: não remove deputado que ainda é referenciado em outras coleções.
    db = get_db()
    referencias = {
        "despesa(s)": db["despesas"].count_documents({"deputado_id": id}),
        "proposição(ões) como autor": db["proposicoes"].count_documents({"autores_ids": id}),
        "evento(s) como participante": db["eventos"].count_documents({"participantes_ids": id}),
    }
    em_uso = [f"{total} {nome}" for nome, total in referencias.items() if total]
    if em_uso:
        raise HTTPException(
            status_code=409,
            detail=f"Deputado em uso ({', '.join(em_uso)}); remova ou altere esses registros antes.",
        )
    if colecao().delete_one({"_id": id, "origem": "manual"}).deleted_count == 0:
        raise HTTPException(status_code=404, detail=f"{ROTULO} não encontrado(a)")
    logger.info("%s removido: %s", ROTULO, id)
