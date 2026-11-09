# -*- coding: utf-8 -*-
"""Importacao de extrato OFX no Numera OS.

Fluxo (confirmado no bundle OfxImportModal-CwaMtAsI.js):

    POST /transactions/import/ofx/preview   multipart -> previa (nada salvo)
    POST /transactions/import/ofx           multipart -> {batch_id}
    GET  /transactions/import/ofx/{batch}/status       -> done|failed

Campos multipart:
    bank_account_id        (obrigatorio)
    ofx_file               (obrigatorio)
    allow_duplicates=1     (opcional; subir mesmo com duplicados)
    trazer_tirados_de_vez=1(opcional; retomar o que foi "tirado de vez")

Sucesso de escrita e 200/201/204/302 com ``max_redirects=0``.
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from src.numera.sessao_numera import (
    ROTA_OFX_PREVIEW,
    ROTA_OFX_STATUS,
    ROTA_OFX_STORE,
    NumeraErro,
    SessaoNumera,
)

MIME_OFX = "application/x-ofx"


def ler_arquivo_ofx(caminho: str | Path) -> Tuple[str, bytes]:
    caminho = Path(caminho)
    if not caminho.exists():
        raise FileNotFoundError(f"Arquivo OFX nao encontrado: {caminho}")
    nome = caminho.name
    ultima_erro: Optional[Exception] = None
    for enc in ("utf-8", "latin-1", "cp1252"):
        try:
            return nome, caminho.read_text(encoding=enc).encode("utf-8")
        except UnicodeDecodeError as exc:
            ultima_erro = exc
    if ultima_erro:
        return nome, caminho.read_bytes()
    return nome, caminho.read_bytes()


def _arquivo_multipart(nome: str, conteudo: bytes) -> Dict[str, Any]:
    return {"name": nome, "mimeType": MIME_OFX, "buffer": conteudo}


def desembrulhar(corpo: Dict[str, Any]) -> Dict[str, Any]:
    """Alguns endpoints envelopam a resposta em {"data": {...}}."""
    if not isinstance(corpo, dict):
        return {}
    if "data" in corpo and isinstance(corpo["data"], dict) and len(corpo) == 1:
        return corpo["data"]
    if set(corpo.keys()) == {"data"} and isinstance(corpo["data"], dict):
        return corpo["data"]
    return corpo


def preview(
    sessao: SessaoNumera,
    bank_account_id: int | str,
    arquivo_bytes: bytes,
    nome_arquivo: str = "extrato.ofx",
) -> Dict[str, Any]:
    campos = {
        "bank_account_id": str(bank_account_id),
        "ofx_file": _arquivo_multipart(nome_arquivo, arquivo_bytes),
    }
    return desembrulhar(sessao.post_multipart(ROTA_OFX_PREVIEW, campos))


def store(
    sessao: SessaoNumera,
    bank_account_id: int | str,
    arquivo_bytes: bytes,
    nome_arquivo: str = "extrato.ofx",
    *,
    allow_duplicates: bool = False,
    trazer_tirados_de_vez: bool = False,
) -> Any:
    campos: Dict[str, Any] = {
        "bank_account_id": str(bank_account_id),
        "ofx_file": _arquivo_multipart(nome_arquivo, arquivo_bytes),
    }
    if allow_duplicates:
        campos["allow_duplicates"] = "1"
    if trazer_tirados_de_vez:
        campos["trazer_tirados_de_vez"] = "1"

    corpo = desembrulhar(sessao.post_multipart(ROTA_OFX_STORE, campos))
    batch_id = corpo.get("batch_id") or corpo.get("batch") or corpo.get("id")
    if not batch_id:
        raise NumeraErro(f"Resposta de importacao sem batch_id: {corpo}")
    return batch_id


def status(sessao: SessaoNumera, batch_id: Any) -> Dict[str, Any]:
    caminho = ROTA_OFX_STATUS.format(batch=batch_id)
    return desembrulhar(sessao.get_json(caminho))


def aguardar(
    sessao: SessaoNumera,
    batch_id: Any,
    *,
    timeout_seg: float = 240.0,
    intervalo_seg: float = 1.8,
    diag: Any = None,
) -> Dict[str, Any]:
    deadline = time.time() + max(5.0, float(timeout_seg))
    ultimo: Dict[str, Any] = {}
    while time.time() < deadline:
        ultimo = status(sessao, batch_id)
        estado = str(ultimo.get("status") or "").lower()
        if diag is not None:
            diag.evento("ofx_status", batch_id=batch_id, status=estado, dados=ultimo)
        if estado == "done":
            return ultimo
        if estado == "failed":
            raise NumeraErro(f"Importacao OFX falhou: {ultimo.get('error') or ultimo}")
        time.sleep(max(0.5, float(intervalo_seg)))
    raise NumeraErro(
        f"Timeout aguardando importacao OFX (batch={batch_id}). Ultimo status: {ultimo}"
    )


def importar(
    sessao: SessaoNumera,
    bank_account_id: int | str,
    arquivo_bytes: bytes,
    nome_arquivo: str = "extrato.ofx",
    *,
    permitir_duplicados: bool = False,
    trazer_tirados_de_vez: bool = False,
    timeout_seg: float = 240.0,
    diag: Any = None,
) -> Dict[str, Any]:
    """Executa preview -> store -> aguardar e devolve o resumo final.

    Seguranca: se a previa indicar que nenhum lancamento novo vai subir
    (``new_count == 0``) e ``permitir_duplicados`` for False, nao sobe nada.
    """
    previa = preview(sessao, bank_account_id, arquivo_bytes, nome_arquivo)
    if diag is not None:
        diag.evento("ofx_preview", banco=bank_account_id, previa=previa)

    estado_previa = str(previa.get("status") or "").lower()
    if estado_previa == "empty":
        return {"status": "empty", "previa": previa, "batch_id": None}
    if estado_previa not in ("", "ok"):
        raise NumeraErro(
            f"Previa OFX retornou erro: {previa.get('error') or estado_previa}"
        )

    novos = int(previa.get("new_count") or 0)
    duplicados = int(previa.get("duplicate_count") or 0)

    if novos == 0 and not permitir_duplicados:
        return {
            "status": "sem_novos",
            "previa": previa,
            "batch_id": None,
            "duplicados": duplicados,
        }

    batch_id = store(
        sessao,
        bank_account_id,
        arquivo_bytes,
        nome_arquivo,
        allow_duplicates=permitir_duplicados,
        trazer_tirados_de_vez=trazer_tirados_de_vez,
    )
    if diag is not None:
        diag.evento("ofx_store", banco=bank_account_id, batch_id=batch_id)

    final = aguardar(
        sessao,
        batch_id,
        timeout_seg=timeout_seg,
        diag=diag,
    )
    return {"status": "done", "previa": previa, "batch_id": batch_id, "resultado": final}
