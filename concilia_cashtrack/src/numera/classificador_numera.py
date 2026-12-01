# -*- coding: utf-8 -*-
"""Classificacao de lancamentos do extrato no Numera via regras YAML.

Fluxo:
    1. Le as linhas ainda nao classificadas do conciliador (card ``todos``);
    2. Aplica o motor de regras YAML do projeto (``engine_regras``);
    3. Agrupa por classificacao e envia ``POST /conciliador/bulk-classify``.

Payload do bulk-classify (confirmado em TransactionFormModal-C97CEZf1.js):
    {
      "category_id": int,
      "dre_group_id": int,
      "contact_id": int|null,
      "payment_method_id": int|null,
      "cost_center_id": int|null,
      "transaction_ids": [ids...],       # e/ou
      "card_transaction_ids": [ids...],
      "append_note": "texto"             # opcional
    }

As regras antigas usam ``tipo_id/categoria_id/fornecedor_id/centro_id/
forma_pagamento``. O mapeamento abaixo aceita as duas nomenclaturas.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from engine_regras.matcher_regras import carregar_yaml_regras, match_regra  # noqa: E402
from engine_regras.tratador_ofx import padronizar_transferencia  # noqa: E402
from src.numera.importar_ofx import desembrulhar  # noqa: E402
from src.numera.sessao_numera import ROTA_BULK_CLASSIFY, SessaoNumera  # noqa: E402


# Equivalencias confirmadas pelo operador para descricoes OFX que chegam
# somente com CNPJ. O alias altera apenas o texto usado no matching; a
# descricao original continua preservada na auditoria.
ALIASES_DOCUMENTO_MATCH = {
    "17895646000187": "STG UBER LOJA",
    "31734770000191": "STG - GOMMA PNEUS REVENDA",
    "01616929000102": "SANEAGO CASA",
    "10573521000191": "MERCADO LIVRE PECAS",
}

# Forma de pagamento inferida pelo texto do extrato, quando a regra nao define uma.
_PM_PIX = 10
_PM_BOLETO = 11


def inferir_forma_pagamento(*textos: Optional[str]) -> Optional[int]:
    """Retorna PIX/Boleto conforme o texto do extrato (regra sem forma fixa)."""
    for texto in textos:
        up = str(texto or "").upper()
        if "BOLETO" in up or re.search(r"\bBOL\b", up):
            return _PM_BOLETO
        if "PIX" in up:
            return _PM_PIX
    return None


def carregar_regras(caminhos: List[str | Path]) -> List[Dict[str, Any]]:
    regras: List[Dict[str, Any]] = []
    vistos = set()
    for caminho in caminhos:
        if not caminho:
            continue
        for regra in carregar_yaml_regras(str(caminho)):
            rid = str(regra.get("id") or "")
            chave = (rid, tuple(regra.get("when_all") or []))
            if chave in vistos:
                continue
            vistos.add(chave)
            regras.append(regra)
    return regras


def _int_ou_none(valor: Any) -> Optional[int]:
    if valor is None:
        return None
    texto = str(valor).strip()
    if texto.endswith(".0"):
        texto = texto[:-2]
    if not texto:
        return None
    if re.fullmatch(r"-?\d+", texto):
        return int(texto)
    return None


def mapear_regra(
    set_dict: Dict[str, Any],
    mapa: Optional[Dict[str, Any]] = None,
    catalogo: Optional[Dict[str, Any]] = None,
) -> Dict[str, Optional[int]]:
    """Converte o ``set`` da regra YAML para os campos do Numera.

    Se ``mapa`` for informado, aplica o de/para de IDs legados -> Numera
    (ver ``src/numera/migrar_regras.py``).
    """
    if mapa:
        from src.numera.migrar_regras import resolver_set

        return resolver_set(set_dict or {}, mapa, catalogo)

    s = {str(k): v for k, v in (set_dict or {}).items()}

    def pegar(*chaves: str) -> Optional[int]:
        for chave in chaves:
            if chave in s and s[chave] not in (None, ""):
                return _int_ou_none(s[chave])
        return None

    return {
        "category_id": pegar("category_id", "categoria_id"),
        "dre_group_id": pegar("dre_group_id", "tipo_id", "tipo_gasto_id"),
        "contact_id": pegar("contact_id", "fornecedor_id"),
        "payment_method_id": pegar("payment_method_id", "forma_pagamento"),
        "cost_center_id": pegar("cost_center_id", "centro_id"),
    }


# Campos enviados ao bulk-classify e o simbolo correspondente no catalogo.
CAMPOS_VALIDACAO = (
    ("cat", "category_id", "categoria"),
    ("con", "contact_id", "contato"),
    ("cen", "cost_center_id", "centro de custo"),
    ("pm", "payment_method_id", "forma de pagamento"),
    ("dre", "dre_group_id", "grupo DRE"),
)


def validar_campos(
    campos: Dict[str, Optional[int]],
    catalogo: Optional[Dict[str, Any]],
) -> Optional[str]:
    """Retorna o motivo caso algum campo nao exista no catalogo do Numera.

    A validacao segue o padrao do catalogo: so acontece quando a lista
    correspondente veio preenchida. Assim evitamos enviar IDs legados
    (ex.: fornecedor 12649) para o ``bulk-classify`` e tomar HTTP 422.
    """
    if not catalogo:
        return None
    for simb, chave, rotulo in CAMPOS_VALIDACAO:
        valor = campos.get(chave)
        if valor is None:
            continue
        existentes = catalogo.get(simb) or {}
        if existentes and str(valor) not in existentes:
            return f"{rotulo} {valor} nao existe no Numera"
    return None


def _procurar(obj: Any, chave: str) -> Any:
    if isinstance(obj, dict):
        if chave in obj:
            return obj[chave]
        for v in obj.values():
            achado = _procurar(v, chave)
            if achado is not None:
                return achado
    elif isinstance(obj, list):
        for item in obj:
            achado = _procurar(item, chave)
            if achado is not None:
                return achado
    return None


def _achar_bancada(props: Dict[str, Any], card: str) -> Dict[str, Any]:
    candidato = _procurar(props, card)
    if isinstance(candidato, dict) and isinstance(candidato.get("rows"), list):
        return candidato
    candidato = _procurar(props, "rows")
    if isinstance(candidato, list):
        # Devolve um pseudo-paginador com a lista encontrada.
        return {"rows": candidato}
    return {}


def _listar_pendentes_via_transactions(
    sessao: SessaoNumera,
    periodos: List[str],
    diag: Any = None,
) -> List[Dict[str, Any]]:
    """Fallback quando /conciliador esta indisponivel (HTTP 500).

    Considera pendente a transacao OFX sem categoria e com
    ``classification_state == 'pending'``.
    """
    itens: List[Dict[str, Any]] = []
    vistos = set()
    for period in periodos:
        for t in sessao.listar_transacoes({"period": period, "per_page": 200}):
            if t.get("id") in vistos:
                continue
            if "ofx" not in str(t.get("import_source") or ""):
                continue
            if t.get("category_id"):
                continue
            estado = str(t.get("classification_state") or "").lower()
            if estado and estado != "pending":
                continue
            vistos.add(t.get("id"))
            itens.append(
                {
                    "id": t.get("id"),
                    "source_table": "tx",
                    "desc": t.get("description") or "",
                    "v": t.get("amount"),
                    "tab": t.get("tab"),
                    "meta": (t.get("bank_account") or {}).get("name") if isinstance(t.get("bank_account"), dict) else None,
                    "pgto": t.get("paid_at"),
                }
            )
    if diag is not None:
        diag.evento("pendentes_via_transactions", periodos=periodos, qtd=len(itens))
    return itens


def e_receita(row: Dict[str, Any]) -> bool:
    """Identifica entradas (receitas) que devem ser puladas nesta automatizacao.

    A baixa dos titulos a receber vem da planilha; a receita do extrato e
    ignorada para nao duplicar/classificar baixa indevida.
    """
    tab = str(row.get("tab") or "").strip().lower()
    if tab in ("recebi", "recebido", "recebida", "entrada", "credito", "crǸdito"):
        return True
    valor = row.get("v")
    if valor is None:
        valor = row.get("amount")
    try:
        return float(str(valor).replace(",", ".")) > 0
    except (TypeError, ValueError):
        return False


def e_entrada_movidA(row: Dict[str, Any]) -> bool:
    """Trava entradas OFX da Movida; despesas que citam Movida continuam livres."""
    texto = " ".join(str(row.get(chave) or "") for chave in ("desc", "description", "memo", "name")).upper()
    if "MOVIDA" not in texto:
        return False
    marcadores = ("RECEBIMENTO", "RECEBIDA", "ENTRADA", "CREDITO", "CRÉDITO")
    return e_receita(row) or any(marcador in texto for marcador in marcadores)


def e_transferencia(row: Dict[str, Any]) -> bool:
    """Identifica transferencias entre contas que nao devem ser classificadas.

    Transferencias (débito ou crédito) nao entram no bulk-classify: ficam
    pendentes para tratamento proprio, conforme as regras do projeto.
    """
    desc = str(row.get("desc") or row.get("description") or "").strip()
    if not desc:
        return False
    return padronizar_transferencia(desc) is not None


def listar_pendentes(
    sessao: SessaoNumera,
    *,
    card: str = "todos",
    banks: Optional[int | str] = None,
    per_page: int = 200,
    max_paginas: int = 50,
    periodos: Optional[List[str]] = None,
    diag: Any = None,
) -> List[Dict[str, Any]]:
    try:
        itens = _listar_pendentes_via_conciliador(
            sessao, card=card, banks=banks, per_page=per_page, max_paginas=max_paginas, diag=diag
        )
    except Exception as exc:  # noqa: BLE001
        if diag is not None:
            diag.evento("conciliador_indisponivel", erro=f"{type(exc).__name__}: {exc}")
        if not periodos:
            from datetime import datetime

            hoje = datetime.now()
            periodos = [f"{hoje.year:04d}-{hoje.month:02d}"]
        itens = _listar_pendentes_via_transactions(sessao, periodos, diag=diag)

    receitas = [r for r in itens if e_receita(r) or e_entrada_movidA(r)]
    if receitas:
        mensagem = f"⏭️ [receitas] {len(receitas)} receita(s) pulada(s) (baixa vem da planilha)"
        print(mensagem, flush=True)
        if diag is not None:
            diag.log(mensagem)
            diag.evento(
                "receitas_puladas",
                qtd=len(receitas),
                itens=[
                    {"id": r.get("id"), "desc": r.get("desc"), "v": r.get("v") or r.get("amount")}
                    for r in receitas
                ],
            )

    return [r for r in itens if not (e_receita(r) or e_entrada_movidA(r))]


def _listar_pendentes_via_conciliador(
    sessao: SessaoNumera,
    *,
    card: str = "todos",
    banks: Optional[int | str] = None,
    per_page: int = 200,
    max_paginas: int = 50,
    diag: Any = None,
) -> List[Dict[str, Any]]:
    itens: List[Dict[str, Any]] = []
    efetivo: Optional[int] = None
    pagina = 1
    while pagina <= max_paginas:
        params = {"card": card, "page": pagina, "per_page": per_page}
        if banks is not None:
            params["banks"] = banks
        query = "&".join(f"{k}={v}" for k, v in params.items())
        props = sessao.props(f"/conciliador?{query}")
        bancada = _achar_bancada(props, card)
        rows = [r for r in (bancada.get("rows") or []) if isinstance(r, dict)]
        if not rows:
            break

        itens.extend(rows)
        total = bancada.get("total")
        if efetivo is None:
            try:
                efetivo = int(bancada.get("per_page")) if bancada.get("per_page") else len(rows)
            except (TypeError, ValueError):
                efetivo = len(rows)

        if diag is not None:
            diag.evento(
                "conciliador_pagina",
                card=card,
                pagina=pagina,
                qtd=len(rows),
                total=total,
                per_page=efetivo,
            )

        if isinstance(total, int) and total > 0 and len(itens) >= total:
            break
        if len(rows) < efetivo:
            break
        pagina += 1
    return itens


def normalizar_item(row: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": row.get("id"),
        "source_table": str(row.get("source_table") or "tx"),
        "desc": str(row.get("desc") or row.get("description") or "").strip(),
        "valor_cents": row.get("v"),
        "tab": row.get("tab"),
        "meta": row.get("meta"),
        "pgto": row.get("pgto"),
    }


def _texto_norm(texto: str) -> str:
    from engine_regras.normalizacao import normalizar_texto, remover_documentos

    return remover_documentos(normalizar_texto(texto or ""))


def _documento_digits(texto: str) -> str:
    return re.sub(r"\D", "", str(texto or ""))


def _alias_documento(texto: str) -> Optional[str]:
    digitos = _documento_digits(texto)
    return ALIASES_DOCUMENTO_MATCH.get(digitos)


def _documento_bate_regra(texto: str, regra: Dict[str, Any]) -> bool:
    documento = _documento_digits(texto)
    if not documento:
        return False
    cadastrados = regra.get("documentos") or regra.get("cnpjs") or []
    if isinstance(cadastrados, (str, int)):
        cadastrados = [cadastrados]
    return documento in {_documento_digits(valor) for valor in cadastrados if str(valor).strip()}


def match_regra_por_documento(detalhes: str, regras: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """Localiza primeiro uma regra explicitamente associada ao CNPJ/CPF."""
    candidatos = [regra for regra in regras if _documento_bate_regra(detalhes, regra)]
    if not candidatos:
        return None
    candidatos.sort(key=lambda regra: int(float((regra.get("stats") or {}).get("n", 0) or 0)), reverse=True)
    return candidatos[0]


def match_regra_inteligente(
    detalhes: str,
    regras: List[Dict[str, Any]],
) -> Optional[Dict[str, Any]]:
    """Match mais flexivel que o estrito.

    Regra: casa se **todos** os tokens estiverem presentes (igual ao estrito)
    OU se houver pelo menos um token "especifico" (nome/fornecedor) presente.
    Tokens genericos (DIARIAS, PARC, STG, OFICINA...) nao bloqueiam, mas quem
    tem mais tokens presentes/peso ganha.
    """
    from engine_regras.normalizacao import (
        e_token_especifico,
        limpar_descricao_para_exibicao,
        normalizar_texto,
        stem_token,
        tokens_texto,
        tokens_texto_stems,
    )

    if not detalhes or not regras:
        return None

    texto_base = limpar_descricao_para_exibicao(detalhes) or str(detalhes or "")
    texto = normalizar_texto(texto_base)
    texto_stems = tokens_texto_stems(texto_base)
    texto_tokens = tokens_texto(texto_base)

    def presente(token: str) -> bool:
        if " " in token or "-" in token:
            return token in texto
        st = stem_token(token)
        if st in texto_stems:
            return True
        if len(token) >= 4:
            return any(st in tt for tt in texto_tokens)
        return False

    melhor = None
    melhor_score = -1

    for regra in regras:
        tokens = [
            normalizar_texto(str(t))
            for t in (regra.get("when_all") or [])
            if str(t).strip() and not normalizar_texto(str(t)).isdigit()
        ]
        if not tokens:
            continue

        presentes = [t for t in tokens if presente(t)]
        todos = len(presentes) == len(tokens)
        primeiro_presente = presente(tokens[0])
        razao = len(presentes) / len(tokens)

        # Estrito (todos) OU o token principal (primeiro/nome) presente,
        # casando ao menos 2 tokens e metade da regra.
        forte = (
            e_token_especifico(tokens[0]) and primeiro_presente
            and len(presentes) >= 2 and razao >= 0.5
        )
        if not (todos or forte):
            continue

        stats = regra.get("stats") or {}
        try:
            n = int(float(stats.get("n", 0))) if stats.get("n", 0) else 0
        except (TypeError, ValueError):
            n = 0

        posicao = texto.find(tokens[0]) if primeiro_presente else 9_999
        if posicao < 0:
            posicao = 9_999
        score = (
            len(presentes) * 1_000
            + int(razao * 1_000)
            + len(tokens) * 10
            + min(n, 999)
            - min(posicao, 999)
        )
        if score > melhor_score:
            melhor_score = score
            melhor = regra

    return melhor


def _tem_token(token: str, tokens_texto: set) -> bool:
    token = _texto_norm(token)
    if not token:
        return False
    if token in tokens_texto:
        return True
    if len(token) >= 4:
        return any(token in t for t in tokens_texto)
    return False


def candidatos_para(
    descricao: str,
    regras: List[Dict[str, Any]],
    top: int = 3,
) -> List[Dict[str, Any]]:
    """Regras que tem algum token em comum, com o que faltou para casar."""
    import re

    tokens_texto = set(re.findall(r"[A-Z0-9]+", _texto_norm(descricao)))
    saida: List[Dict[str, Any]] = []
    for regra in regras:
        tokens = [
            str(t).strip()
            for t in (regra.get("when_all") or [])
            if str(t).strip() and not str(t).strip().isdigit()
        ]
        if not tokens:
            continue
        presentes = [t for t in tokens if _tem_token(t, tokens_texto)]
        faltando = [t for t in tokens if not _tem_token(t, tokens_texto)]
        if not presentes or not faltando:
            continue
        saida.append(
            {
                "rule_id": regra.get("id"),
                "presentes": presentes,
                "faltando": faltando,
                "score": len(presentes),
            }
        )
    saida.sort(key=lambda x: x["score"], reverse=True)
    return saida[:top]


def planejar(
    itens: List[Dict[str, Any]],
    regras: List[Dict[str, Any]],
    mapa: Optional[Dict[str, Any]] = None,
    catalogo: Optional[Dict[str, Any]] = None,
    verbose: bool = False,
    rigoroso: bool = False,
) -> Dict[str, Any]:
    grupos: Dict[str, Dict[str, Any]] = {}
    sem_regra: List[Dict[str, Any]] = []
    invalidas: List[Dict[str, Any]] = []
    transferencias: List[Dict[str, Any]] = []

    from src.numera.corrigir_texto import (
        documento_sem_texto, limpar_texto_movimentacao, texto_digitado_identificavel,
    )

    for row in itens:
        item = normalizar_item(row)
        if not item["id"] or not item["desc"]:
            continue
        is_transfer = e_transferencia(item)
        if documento_sem_texto(item["desc"]) and not match_regra_por_documento(item["desc"], regras):
            sem_regra.append({**item, "motivo": "documento_sem_regra_explicita"})
            if hasattr(mapa, "auditoria"):
                mapa.auditoria(
                    "linha_sem_regra", id=item["id"], descricao_original=item["desc"],
                    motivo="documento_sem_regra_explicita",
                )
            continue
        digitado = texto_digitado_identificavel(item["desc"])
        if re.match(r"^PIX\s+ENVIADO\b", item["desc"], re.IGNORECASE) and not digitado:
            sem_regra.append({**item, "motivo": "texto_digitado_nao_identificavel"})
            if hasattr(mapa, "auditoria"):
                mapa.auditoria(
                    "linha_sem_regra", id=item["id"], descricao_original=item["desc"],
                    motivo="texto_digitado_nao_identificavel",
                )
            continue
        alias = None if digitado else _alias_documento(item["desc"])
        texto_match = digitado or alias or limpar_texto_movimentacao(item["desc"]) or item["desc"]
        item["texto_match"] = texto_match
        if alias:
            item["alias_match"] = alias
        regra = match_regra_por_documento(item["desc"], regras) if regras and not digitado else None
        if regra:
            item["gatilho_regra"] = "documento"
        else:
            regra = match_regra(texto_match, regras) if regras else None
        if not regra and not rigoroso:
            regra = match_regra_inteligente(texto_match, regras)
        if not regra:
            if is_transfer:
                transferencias.append(item)
            else:
                sem_regra.append(item)
            if hasattr(mapa, "auditoria"):
                mapa.auditoria("linha_sem_regra", id=item["id"], descricao_original=item["desc"], texto_match=texto_match)
            continue

        # Transferencias so sao classificadas quando a regra explicita permite
        # (ex.: transferencia cujo historico comprova que e compra de toner).
        if is_transfer and not regra.get("permite_transferencia"):
            transferencias.append({**item, "rule_id": regra.get("id"), "motivo": "transferencia"})
            continue

        campos = mapear_regra(regra.get("set") or {}, mapa=mapa, catalogo=catalogo)
        if campos.get("payment_method_id") is None:
            inferido = inferir_forma_pagamento(item.get("desc"), item.get("texto_match"))
            if inferido is None:
                inferido = _int_ou_none(regra.get("forma_pagamento_default"))
            if inferido is None:
                inferido = _PM_PIX
            campos["payment_method_id"] = inferido
        if campos.get("category_id") is None:
            invalidas.append({**item, "rule_id": regra.get("id"), "motivo": "sem category_id"})
            continue
        motivo_invalido = validar_campos(campos, catalogo)
        if motivo_invalido:
            invalidas.append(
                {
                    **item,
                    "rule_id": regra.get("id"),
                    "campos": campos,
                    "motivo": motivo_invalido,
                }
            )
            continue

        chave = str(regra.get("id") or "")
        grupo = grupos.setdefault(
            chave,
            {
                "rule_id": chave,
                "when_all": regra.get("when_all"),
                "campos": campos,
                "tx": [],
                "card": [],
            },
        )
        if item["source_table"] == "card":
            grupo["card"].append(item)
        else:
            grupo["tx"].append(item)

    return {
        "grupos": grupos,
        "sem_regra": sem_regra,
        "invalidas": invalidas,
        "transferencias": transferencias,
    }


def aplicar(
    sessao: SessaoNumera,
    grupos: Dict[str, Dict[str, Any]],
    *,
    append_note: Optional[str] = None,
    diag: Any = None,
) -> Dict[str, Any]:
    resultados = []
    erros: List[Dict[str, Any]] = []
    for chave, grupo in grupos.items():
        campos = grupo["campos"]
        body: Dict[str, Any] = {
            "category_id": campos.get("category_id"),
            "dre_group_id": campos.get("dre_group_id"),
            "contact_id": campos.get("contact_id"),
            "payment_method_id": campos.get("payment_method_id"),
            "cost_center_id": campos.get("cost_center_id"),
        }
        ids_tx = [i["id"] for i in grupo.get("tx") or []]
        ids_card = [i["id"] for i in grupo.get("card") or []]
        if ids_tx:
            body["transaction_ids"] = ids_tx
        if ids_card:
            body["card_transaction_ids"] = ids_card
        if append_note:
            body["append_note"] = append_note

        try:
            corpo = desembrulhar(sessao.post_json(ROTA_BULK_CLASSIFY, body))
        except Exception as exc:  # noqa: BLE001
            erro = {
                "rule_id": chave,
                "qtd_tx": len(ids_tx),
                "qtd_card": len(ids_card),
                "campos": campos,
                "linhas": [
                    {"id": i["id"], "desc": i.get("desc")}
                    for i in (grupo.get("tx") or []) + (grupo.get("card") or [])
                ],
                "motivo": str(exc),
            }
            erros.append(erro)
            mensagem = (
                f"⚠️ falha ao classificar regra {chave}: {exc} "
                f"({len(ids_tx) + len(ids_card)} linha(s) preservada(s) como pendente(s))"
            )
            print(f"   {mensagem}", flush=True)
            if diag is not None:
                diag.log(mensagem)
                diag.evento("bulk_classify_erro", **erro)
                diag.auditoria("bulk_classify_erro", **erro)
                diag.replay(erro)
            continue

        resultados.append(
            {
                "rule_id": chave,
                "qtd_tx": len(ids_tx),
                "qtd_card": len(ids_card),
                "campos": campos,
                "resposta": corpo,
            }
        )
        if diag is not None:
            diag.evento(
                "bulk_classify",
                rule_id=chave,
                qtd_tx=len(ids_tx),
                qtd_card=len(ids_card),
                campos=campos,
            )
    return {"resultados": resultados, "erros": erros}


def classificar(
    sessao: SessaoNumera,
    *,
    regras: List[Dict[str, Any]],
    card: str = "todos",
    banks: Optional[int | str] = None,
    aplicar_mudancas: bool = False,
    append_note: Optional[str] = None,
    per_page: int = 200,
    mapa: Optional[Dict[str, Any]] = None,
    catalogo: Optional[Dict[str, Any]] = None,
    periodos: Optional[List[str]] = None,
    verbose: bool = False,
    rigoroso: bool = False,
    excluir_ids: Optional[set] = None,
    diag: Any = None,
) -> Dict[str, Any]:
    pendentes = listar_pendentes(
        sessao, card=card, banks=banks, per_page=per_page, periodos=periodos, diag=diag
    )
    if excluir_ids:
        pendentes = [p for p in pendentes if _int_ou_none(p.get("id")) not in excluir_ids]
    plano = planejar(
        pendentes, regras, mapa=mapa, catalogo=catalogo, verbose=verbose, rigoroso=rigoroso
    )

    if verbose:
        mensagem = (f"📊 [classificar] {len(pendentes)} pendentes | "
                    f"{len(plano['grupos'])} grupos | {len(plano['sem_regra'])} sem regra | "
                    f"{len(plano['invalidas'])} invalida(s)")
        print(mensagem, flush=True)
        if diag is not None:
            diag.log(mensagem)
        for grupo in plano["grupos"].values():
            qtd = len(grupo.get("tx") or []) + len(grupo.get("card") or [])
            mensagem = (f"✅ regra {grupo['rule_id']} {grupo['when_all']} -> "
                        f"{grupo['campos']} ({qtd} linha(s))")
            print(f"   {mensagem}", flush=True)
            if diag is not None:
                diag.log(mensagem)
                linhas_grupo = grupo.get("tx", []) + grupo.get("card", [])
                aliases = [linha.get("alias_match") for linha in linhas_grupo if linha.get("alias_match")]
                gatilhos = [linha.get("gatilho_regra") for linha in linhas_grupo if linha.get("gatilho_regra")]
                if aliases:
                    diag.log(f"   🔗 alias de documento utilizado: {aliases}")
                if gatilhos:
                    diag.log(f"   🧾 gatilho direto da regra: {gatilhos}")
                diag.auditoria("regra_aplicada", rule_id=grupo["rule_id"], when_all=grupo["when_all"], quantidade=qtd, campos=grupo["campos"], aliases=aliases, gatilhos=gatilhos, linhas=linhas_grupo)
        for item in plano["sem_regra"]:
            cands = candidatos_para(item["desc"], regras)
            extra = ""
            if cands:
                c = cands[0]
                extra = f"  [candidata {c['rule_id']}: tem {c['presentes']}, falta {c['faltando']}]"
            mensagem = f"⚠️ sem regra: {item['desc'][:120]}{extra}"
            print(f"   {mensagem}", flush=True)
            if diag is not None:
                diag.log(mensagem)
                diag.replay({"id": item["id"], "descricao": item["desc"], "candidatas": cands})
                diag.auditoria("linha_sem_regra", id=item["id"], descricao=item["desc"], candidatas=cands)
        for item in plano["invalidas"]:
            mensagem = (f"⛔ invalida: {item['desc'][:120]} "
                        f"[regra {item.get('rule_id')}: {item.get('motivo')}]")
            print(f"   {mensagem}", flush=True)
            if diag is not None:
                diag.log(mensagem)
                diag.replay(
                    {
                        "id": item["id"],
                        "descricao": item["desc"],
                        "rule_id": item.get("rule_id"),
                        "campos": item.get("campos"),
                        "motivo": item.get("motivo"),
                    }
                )
                diag.auditoria(
                    "linha_invalida",
                    id=item["id"],
                    descricao=item["desc"],
                    rule_id=item.get("rule_id"),
                    campos=item.get("campos"),
                    motivo=item.get("motivo"),
                )
        for item in plano.get("transferencias") or []:
            mensagem = f"⏭️ transferencia pulada: {item['desc'][:120]}"
            print(f"   {mensagem}", flush=True)
            if diag is not None:
                diag.log(mensagem)
                diag.auditoria(
                    "transferencia_pulada",
                    id=item["id"],
                    descricao=item["desc"],
                )

    resumo: Dict[str, Any] = {
        "pendentes": len(pendentes),
        "grupos": len(plano["grupos"]),
        "sem_regra": len(plano["sem_regra"]),
        "invalidas": len(plano["invalidas"]),
        "transferencias": len(plano.get("transferencias") or []),
        "aplicado": False,
        "plano": [
            {
                "rule_id": g["rule_id"],
                "when_all": g["when_all"],
                "campos": g["campos"],
                "linhas": len(g.get("tx") or []) + len(g.get("card") or []),
            }
            for g in plano["grupos"].values()
        ],
    }
    if diag is not None:
        diag.evento("classificacao_plano", resumo=resumo)
        if plano.get("transferencias"):
            diag.evento(
                "transferencias_puladas",
                qtd=len(plano["transferencias"]),
                itens=[
                    {"id": item["id"], "desc": item["desc"], "rule_id": item.get("rule_id")}
                    for item in plano["transferencias"]
                ],
            )

    if aplicar_mudancas and plano["grupos"]:
        saida = aplicar(
            sessao, plano["grupos"], append_note=append_note, diag=diag
        )
        resumo["aplicado"] = True
        resumo["resultados"] = saida["resultados"]
        resumo["erros"] = saida.get("erros") or []
        resumo["falhas"] = len(resumo["erros"])
        resumo["salvos"] = sum(
            int(r.get("qtd_tx") or 0) + int(r.get("qtd_card") or 0)
            for r in resumo["resultados"]
        )
        mensagem = (
            f"[classificar] {len(resumo['resultados'])} grupo(s) aplicado(s) | "
            f"{resumo['salvos']} linha(s) salva(s) | {resumo['falhas']} falha(s)"
        )
        print(mensagem, flush=True)
        if diag is not None:
            diag.log(mensagem)
            diag.evento(
                "classificacao_aplicada",
                grupos_ok=len(resumo["resultados"]),
                linhas_salvas=resumo["salvos"],
                falhas=resumo["falhas"],
            )

    return resumo
