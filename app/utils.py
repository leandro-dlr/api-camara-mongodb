import logging
import re
import uuid

from fastapi import HTTPException

from app.database import get_db

logger = logging.getLogger("api_camara.utils")


def validar_id(id: str, prefixo: str) -> str:
    """Confere o formato do _id.

    Aceita 'camara_<prefixo>_123' (importado) e 'manual_<prefixo>_abc123' (criado pela API).
    """
    padrao = rf"^(camara|manual)_{prefixo}_[A-Za-z0-9_]+$"
    if not re.match(padrao, id):
        logger.warning("ID inválido recebido: %s (esperado prefixo %s)", id, prefixo)
        raise HTTPException(
            status_code=400,
            detail=f"ID inválido. Use o formato camara_{prefixo}_123 ou manual_{prefixo}_abc123.",
        )
    return id


def novo_id(prefixo: str) -> str:
    """Gera o _id de um registro criado pela API."""
    return f"manual_{prefixo}_{uuid.uuid4().hex[:12]}"


def buscar_ou_404(colecao: str, id: str, rotulo: str) -> dict:
    doc = get_db()[colecao].find_one({"_id": id})
    if not doc:
        logger.info("%s não encontrado: %s", rotulo, id)
        raise HTTPException(status_code=404, detail=f"{rotulo} não encontrado(a)")
    return doc


def exigir_existentes(colecao: str, ids, rotulo: str) -> None:
    """Garante que todos os IDs referenciados existem na coleção (integridade referencial)."""
    unicos = {i for i in (ids or []) if i}
    if not unicos:
        return
    achados = {d["_id"] for d in get_db()[colecao].find({"_id": {"$in": list(unicos)}}, {"_id": 1})}
    faltando = sorted(unicos - achados)
    if faltando:
        raise HTTPException(
            status_code=400, detail=f"{rotulo} inexistente(s): {', '.join(faltando)}"
        )


def exigir_campos(dados: dict) -> None:
    if not dados:
        raise HTTPException(status_code=400, detail="Nenhum campo para atualizar")


def exigir_registro_manual(colecao: str, id: str, rotulo: str) -> dict:
    """Só registros criados pela API (origem 'manual') podem ser alterados ou apagados.

    Os dados importados da Câmara são somente leitura (erro 403) e só mudam pela reimportação.
    """
    doc = buscar_ou_404(colecao, id, rotulo)
    if doc.get("origem") != "manual":
        logger.warning("Tentativa de alterar registro importado: %s/%s", colecao, id)
        raise HTTPException(
            status_code=403,
            detail=(
                "Dados importados da Câmara são somente leitura. "
                "Só é possível alterar ou apagar registros criados pela API (origem 'manual')."
            ),
        )
    return doc
