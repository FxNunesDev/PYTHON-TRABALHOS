# -*- coding: utf-8 -*-
"""Correcao do texto (description) dos lancamentos importados por OFX.

No Numera, o import cria o lancamento com o texto bruto do extrato no campo
``description`` (o input "Observacoes" da tela de edicao). A correcao e feita
depois, via ``GET /transactions/{id}/edit-data`` + ``PUT /transactions/{id}``.

Observacao: se o OFX ja for importado **tratado** (padrao desta CLI), o texto
chega limpo e esta etapa normalmente nao tem o que corrigir. Ela existe para o
caso de extratos que ja subiram com o texto sujo.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from engine_regras.tratador_ofx import (  # noqa: E402
    padronizar_descricao_conhecida,
    padronizar_transferencia,
    tratar_descricao_ofx,
)
from src.numera.classificador_numera import ALIASES_DOCUMENTO_MATCH  # noqa: E402
from src.numera.sessao_numera import ROTA_BULK_CLASSIFY, SessaoNumera  # noqa: E402

# Campos de classificacao preservados ao regravar a descricao.
_CAMPOS_CLASSIFICACAO = (
    "category_id",
    "dre_group_id",
    "contact_id",
    "payment_method_id",
    "cost_center_id",
)

# Marcadores tecnicos que o banco/OpenFinance concatena na descricao.
_MARCADORES = [
    r"PIX\s+EMITIDO\s+OUTRA\s+IF",
    r"PIX\s+RECEBIDO\s*-?\s*OUTRA\s+IF",
    r"MESMA\s+TIT(?:ULARIDADE)?\.?",
    r"D[ÉE]B\.?\s*TRANSF\.?\s*CONTAS\s*DIF\.?\s*TIT\.?\s*INTERCREDIS",
    r"D[ÉE]B\.?\s*TIT\.?\s*COMPE\s*EFETIVADO",
    r"PAGAMENTO\s+PIX",
    r"RECEBIMENTO\s+PIX",
    r"TRANSFER[ÊE]NCIA\s+PIX",
    r"FAV\.?:?",
]
_MARKER_RE = re.compile("|".join(_MARCADORES), flags=re.IGNORECASE)

_DOC_RES = [
    # Documento mascarado: ***.NNN.NNN-** , ***.NNN.NNN.NNN-** (2 ou 3 grupos)
    re.compile(r"\*{2,}\.?\d{2,3}(?:\.?\d{3}){1,2}[- ]\*{2,}"),
    re.compile(r"\d{2}\.\d{3}\.\d{3}\s+\d{4}-\d{2}"),
    re.compile(r"\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}"),
    re.compile(r"\d{2,3}\.\d{3}\.\d{3}-\d{2}"),
]

# Contatos genericos/bancarios: nao servem como "nome fixo" da descricao.
_CONTATOS_GENERICOS = {
    "SICOOB", "SICOOB WAGNER", "SICOOB NERO", "SANTANDER", "GERAL",
    "FORNECEDOR GERAL", "ACORDO TRABALHISTA", "RETIRADA SOCIOS", "SICOOB CAPITAL",
}


def limpar_texto_movimentacao(texto: str) -> str:
    """Limpeza forte para descricao concatenada do Numera (NAME+MEMO)."""
    if not texto:
        return ""

    # Transferencias entre contas: padroniza mantendo o complemento humano.
    transferencia = padronizar_transferencia(texto)
    if transferencia:
        return transferencia

    limpo = tratar_descricao_ofx(texto)
    limpo = _MARKER_RE.sub(" ", limpo)
    # Separadores tecnicos inseridos pelo OpenFinance (ex.: "|@ |@ -").
    # Remove apenas os marcadores, preservando o texto humano que vier depois.
    limpo = re.sub(r"(?:\s*\|@\s*)+", " ", limpo)
    limpo = re.sub(r"(?<!\w)@(?=\s|$)", " ", limpo)
    for doc_re in _DOC_RES:
        limpo = doc_re.sub(" ", limpo)

    # TEXTO - PIX TEXTO  -> TEXTO
    match = re.match(r"^(.*?)\s*-\s*PIX\s+(.*?)$", limpo, flags=re.IGNORECASE)
    if match and match.group(1).strip().upper() == match.group(2).strip().upper():
        limpo = match.group(1)

    limpo = re.sub(r"\s*-\s*PIX\s*$", "", limpo, flags=re.IGNORECASE)
    limpo = re.sub(r"\s*-\s*\d{6,}\s*$", "", limpo)
    # Remove ruido de "DÉB..." (DÉB.CONV, DÉB.TIT, DÉB.IOF). O \b evita casar
    # "DÉBITO" (RECARGA etc.), que e texto util.
    limpo = re.sub(r"[.\s]*D[ÉE]B\b.*$", " ", limpo, flags=re.IGNORECASE)
    limpo = re.sub(r"\s+", " ", limpo)
    limpo = limpo.strip(" -.,;:")
    # Descricoes que o banco passou a mandar em formato novo
    # (ex.: "LINQTELECOM CASA") voltam ao padrao usado nas regras.
    limpo = padronizar_descricao_conhecida(limpo)

    return limpo

# Campos exigidos pelo PUT /transactions/{id} (form completo).
CAMPOS_EDIT = [
    "tab",
    "entry_type",
    "amount",
    "date",
    "due_date",
    "paid_at",
    "notes",
    "contact_id",
    "category_id",
    "cost_center_id",
    "bank_account_id",
    "payment_method_id",
    "document_number",
]


def _alias_documento(texto: str) -> Optional[str]:
    """Nome fixo associado a um CNPJ/CPF (ex.: PIX que so vem com documento)."""
    digitos = re.sub(r"\D", "", str(texto or ""))
    return ALIASES_DOCUMENTO_MATCH.get(digitos)


def _descricao_atual(transacao: Dict[str, Any]) -> str:
    for chave in ("description", "desc", "detalhes", "notes"):
        valor = transacao.get(chave)
        if valor is not None and str(valor).strip():
            return str(valor).strip()
    return ""


def _montar_payload(dados: Dict[str, Any], nova_descricao: str) -> Dict[str, Any]:
    payload: Dict[str, Any] = {chave: dados.get(chave) for chave in CAMPOS_EDIT}
    if payload.get("amount") is None and dados.get("amount_cents") is not None:
        try:
            payload["amount"] = round(float(dados["amount_cents"]) / 100.0, 2)
        except (TypeError, ValueError):
            pass
    # Lancamento do banco: a data/pagamento e fato importado. O edit-data devolve
    # ISO com hora+Z; reenviar nesse formato faz o Numera recusar (422). Manda so
    # a data (Y-m-d), que o servidor aceita sem considerar alteracao.
    for campo in ("date", "paid_at"):
        valor = payload.get(campo)
        if valor:
            payload[campo] = str(valor)[:10]
    payload["description"] = nova_descricao
    return payload


def _tem_lixo_bancario(texto: str) -> bool:
    """True quando ha marcador/tecnicalidade do banco para remover. Evita mexer em
    descricao manual que so mudaria espacos."""
    if padronizar_transferencia(texto or ""):
        return True
    if _MARKER_RE.search(texto or ""):
        return True
    if "|@" in (texto or "") or re.search(r"(?<!\w)@(?=\s|$)", texto or ""):
        return True
    return any(rx.search(texto or "") for rx in _DOC_RES)


def planejar_correcao(transacoes: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    plano: List[Dict[str, Any]] = []
    for transacao in transacoes:
        atual = _descricao_atual(transacao)
        if not atual:
            continue
        fonte = str(transacao.get("import_source") or "").lower()
        # Sempre corrige o que veio do banco (OFX); lancamento manual so se
        # realmente tiver lixo bancario, para nao mexer no que foi digitado.
        if "ofx" not in fonte and not _tem_lixo_bancario(atual):
            continue
        limpa = limpar_texto_movimentacao(atual)
        if not limpa:
            # Sobrou so o documento/marcador. Usa um nome padrao: IOF fixo, ou o
            # nome do contato (ex.: "Pagamento Pix 10.344.403 0001-01" -> ELETROPEL).
            if "IOF" in atual.upper():
                limpa = "DEB. IOF"
            elif "PIX" in atual.upper():
                # PIX so com documento: usa alias CNPJ->nome (se houver) ou o
                # nome do contato quando este for especifico.
                alias = _alias_documento(atual)
                if alias:
                    limpa = alias
                else:
                    contato = transacao.get("contact")
                    nome = (contato.get("name") if isinstance(contato, dict) else "") or ""
                    nome = nome.strip()
                    limpa = nome if nome and nome.upper() not in _CONTATOS_GENERICOS else ""
            else:
                # Ex.: DÉB.CONV.ORGÃOS GOV / DÉB.CONV.PREFEITURA -> mantem padrao.
                limpa = ""
        # Padroniza IOF, mesmo quando ja estiver com o nome curto.
        if limpa.strip().upper() == "IOF":
            limpa = "DEB. IOF"
        if not limpa or limpa == atual:
            continue
        plano.append(
            {
                "id": transacao.get("id"),
                "antes": atual,
                "depois": limpa,
                "source_table": transacao.get("source_table") or transacao.get("source") or "tx",
                "classificacao": {campo: transacao.get(campo) for campo in _CAMPOS_CLASSIFICACAO},
            }
        )
    return plano


def _reaplicar_classificacao(
    sessao: SessaoNumera, transacao_id: Any, campos: Dict[str, Any], diag: Any = None
) -> bool:
    """Reaplica a classificacao depois do PUT de descricao.

    A edicao de descricao no Numera pode devolver o titulo para "A conciliar";
    reenviamos a classificacao original via ``bulk-classify`` para mante-lo.
    """
    if not campos or campos.get("category_id") is None:
        return False
    body: Dict[str, Any] = {campo: campos.get(campo) for campo in _CAMPOS_CLASSIFICACAO}
    body["transaction_ids"] = [int(transacao_id)]
    try:
        sessao.post_json(ROTA_BULK_CLASSIFY, body)
        if diag is not None:
            diag.evento("correcao_reclassificada", id=transacao_id, campos=body)
        return True
    except Exception as exc:  # noqa: BLE001
        if diag is not None:
            diag.evento("correcao_reclassificacao_erro", id=transacao_id, erro=str(exc))
        return False


def corrigir_periodo(
    sessao: SessaoNumera,
    period: str,
    *,
    aplicar: bool = False,
    filtros_extras: Optional[Dict[str, Any]] = None,
    max_paginas: int = 50,
    diag: Any = None,
) -> Dict[str, Any]:
    filtros: Dict[str, Any] = {"period": period, "per_page": 200}
    if filtros_extras:
        filtros.update(filtros_extras)

    transacoes = sessao.listar_transacoes(filtros, max_paginas=max_paginas)
    # Alguns endpoints ignoram o filtro de conta na query. Reforça a
    # restrição localmente antes de montar qualquer PUT.
    banco_filtro = (filtros_extras or {}).get("bank_account_id")
    if banco_filtro is not None:
        banco_texto = str(banco_filtro)
        filtradas = []
        for transacao in transacoes:
            valores_banco = [
                transacao.get("bank_account_id"),
                transacao.get("bank_id"),
                transacao.get("banks"),
            ]
            banco_obj = transacao.get("bank") or transacao.get("bank_account")
            if isinstance(banco_obj, dict):
                valores_banco.extend((banco_obj.get("id"), banco_obj.get("value")))
            if any(str(valor) == banco_texto for valor in valores_banco if valor is not None):
                filtradas.append(transacao)
        transacoes = filtradas
    plano = planejar_correcao(transacoes)

    resumo: Dict[str, Any] = {
        "period": period,
        "lidas": len(transacoes),
        "a_corrigir": len(plano),
        "aplicado": False,
        "exemplos": plano[:20],
    }
    if diag is not None:
        diag.evento("correcao_plano", period=period, lidas=len(transacoes), a_corrigir=len(plano))

    if not aplicar or not plano:
        return resumo

    aplicados: List[Dict[str, Any]] = []
    erros: List[Dict[str, Any]] = []
    for item in plano:
        tid = item["id"]
        try:
            dados = sessao.edit_data(tid)
            payload = _montar_payload(dados, item["depois"])
            sessao.atualizar_transacao(tid, payload)
            reclassificada = _reaplicar_classificacao(
                sessao, tid, item.get("classificacao") or {}, diag=diag
            )
            aplicados.append(
                {
                    "id": tid,
                    "antes": item["antes"],
                    "depois": item["depois"],
                    "reclassificada": reclassificada,
                }
            )
            if diag is not None:
                diag.evento("correcao_aplicada", id=tid, antes=item["antes"], depois=item["depois"])
        except Exception as exc:  # noqa: BLE001
            erros.append({"id": tid, "erro": f"{type(exc).__name__}: {exc}"})
            if diag is not None:
                diag.evento("correcao_erro", id=tid, erro=str(exc))

    resumo["aplicado"] = True
    resumo["corrigidas"] = len(aplicados)
    resumo["erros"] = erros
    return resumo
