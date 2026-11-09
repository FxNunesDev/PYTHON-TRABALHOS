# -*- coding: utf-8 -*-
"""Preenche a planilha de vales a partir dos adiantamentos lancados no Numera.

- Le a aba 2026 da planilha "1 - VALE FUNCIONARIOS - POR SEMANA.xlsx".
- Busca no Numera os adiantamentos (categoria SALARIOS + descricao ADIANTAMENTO).
- Casa o nome do Numera com o nome ja usado na planilha (mesmo padrao).
- Por padrao olha somente a semana atual (segunda a domingo), para nao puxar
  lancamentos antigos. Use --de/--ate para um intervalo ou --tudo para historico.
- Evita duplicar por ID do Numera e por assinatura (nome+data+valor+tipo).
- Observacao: descricao com ALUGUEL -> "DESC ALUGUEL BARRACAO"; senao
  -> "ADIANTAMENTO SEMANAL".
- Preenche NOME, DATA, VALOR e OBSERVACAO; guarda o ID do Numera em
  REFERENCIA quando disponivel, para evitar duplicidade entre execucoes.

Por padrao ja grava na planilha: localiza os adiantamentos no Cashtrack (Numera)
e lanca as linhas novas de uma vez. A planilha precisa estar fechada; um backup
do arquivo e criado automaticamente antes de gravar.

Uso:
    python scripts/extrator_vales_cashtrack.py
    python scripts/extrator_vales_cashtrack.py --dry-run
    python scripts/extrator_vales_cashtrack.py --de 2026-10-19 --ate 2026-10-25
    python scripts/extrator_vales_cashtrack.py --tudo
"""

from __future__ import annotations

import argparse
import difflib
import shutil
import sys
import unicodedata
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import openpyxl  # noqa: E402

from src.numera.sessao_numera import SessaoNumera  # noqa: E402

ARQ_PADRAO = Path(r"C:\Users\Usuario\Documents\Rede Service\1 PLANLHAS ACERTO GUSTAVO\1 - VALE FUNCIONARIOS - POR SEMANA.xlsx")
CATEGORIA_SALARIO = "135834"
OBS_SEMANAL = "ADIANTAMENTO SEMANAL"
OBS_ALUGUEL = "DESC ALUGUEL BARRACAO"

# Palavras que nao fazem parte do nome do funcionario.
_STOP = {"ADIANTAMENTO", "ADINTAMENTO", "ADIANT", "ALUGUEL", "BARRACAO", "DO", "DA",
         "DE", "E", "PIX", "PGTO", "PAGAMENTO", "SANEAGO", "ENERGIA", "EQUATORIAL"}


def norm(txt: Any) -> str:
    t = unicodedata.normalize("NFKD", str(txt or ""))
    t = "".join(c for c in t if not unicodedata.combining(c))
    return " ".join(t.upper().split())


def tokens(txt: Any) -> set:
    return {t for t in norm(txt).split() if t}


_TIPO_MARK = {"ALUGUEL", "BARRACAO"}


def candidatos_planilha(desc: str, nomes_existentes: List[str]) -> List[str]:
    """Nomes da planilha que compartilham o primeiro nome com a descricao."""
    toks = tokens(desc)
    return [n for n in nomes_existentes if norm(n).split() and norm(n).split()[0] in toks]


def _parecido(a: str, b: str, limiar: float = 0.8) -> bool:
    return difflib.SequenceMatcher(None, a, b).ratio() >= limiar


def nome_planilha(desc: str, nomes_existentes: List[str]) -> str:
    toks = tokens(desc)
    desc_aluguel = "ALUGUEL" in toks
    toks_base = toks - _TIPO_MARK
    melhor = None
    melhor_chave = None
    for nome in nomes_existentes:
        nt = tokens(nome)
        if not nt:
            continue
        primeiro = norm(nome).split()[0]
        if primeiro not in toks:
            continue
        nt_base = nt - _TIPO_MARK
        score = len(nt_base & toks_base)
        alinha = 1 if (("ALUGUEL" in nt) == desc_aluguel) else 0
        # ordena por: sobreposicao de nome, alinhamento aluguel, mais tokens
        chave = (score, alinha, len(nt_base))
        if melhor_chave is None or chave > melhor_chave:
            melhor, melhor_chave = nome, chave
    if melhor is None:
        # Fallback tolerante a grafia (ex.: WILLAN no Numera x WILLIAN na
        # planilha): exige pelo menos um token de nome em comum (fora dos
        # marcadores de tipo) e primeiro nome parecido.
        for nome in nomes_existentes:
            nt = tokens(nome)
            nt_base = nt - _TIPO_MARK
            score = len(nt_base & toks_base)
            if score <= 0:
                continue
            primeiro = norm(nome).split()[0]
            if not any(_parecido(primeiro, t) for t in toks_base):
                continue
            alinha = 1 if (("ALUGUEL" in nt) == desc_aluguel) else 0
            chave = (score, alinha, len(nt_base))
            if melhor_chave is None or chave > melhor_chave:
                melhor, melhor_chave = nome, chave
    if melhor:
        return melhor
    partes = [p for p in norm(desc).split() if p not in _STOP and not p.isdigit()]
    return " ".join(partes) if partes else norm(desc)


def tipo_obs(desc: str) -> str:
    return OBS_ALUGUEL if "ALUGUEL" in norm(desc) else OBS_SEMANAL


def planilha_aberta(caminho: Path) -> bool:
    """Detecta se o Excel esta com o arquivo aberto (lock ~$ ou arquivo travado)."""
    partes = caminho.stem.upper()
    for lock in caminho.parent.glob("~$*"):
        if partes in lock.name.upper():
            return True
    try:
        with open(caminho, "r+b"):
            return False
    except PermissionError:
        return True
    except OSError:
        return False


def backup_planilha(caminho: Path) -> Path:
    """Copia a planilha antes de gravar, para permitir desfazer."""
    pasta = caminho.parent / "_backups_vales"
    pasta.mkdir(parents=True, exist_ok=True)
    destino = pasta / ("%s_%s%s" % (caminho.stem, datetime.now().strftime("%Y%m%d_%H%M%S"), caminho.suffix))
    shutil.copy2(caminho, destino)
    return destino


def main() -> int:
    ap = argparse.ArgumentParser(description="Preenche planilha de vales com adiantamentos do Numera")
    ap.add_argument("--arquivo", default=str(ARQ_PADRAO))
    ap.add_argument("--aba", default="2026")
    ap.add_argument("--desde", default="2026-09", help="mes inicial de busca YYYY-MM (usado so quando a planilha ainda nao tem datas)")
    ap.add_argument("--de", default=None, help="data minima a incluir YYYY-MM-DD (default: segunda-feira da semana atual)")
    ap.add_argument("--ate", default=None, help="data maxima a incluir YYYY-MM-DD (default: ontem)")
    ap.add_argument("--tudo", action="store_true",
                    help="puxa o historico desde a ultima data da planilha (nao usar no dia a dia)")
    ap.add_argument("--dry-run", "--simular", dest="dry_run", action="store_true",
                    help="apenas mostra o que seria lancado, sem gravar na planilha")
    ap.add_argument("--aplicar", action="store_true",
                    help="compatibilidade: gravar (comportamento padrao)")
    ap.add_argument("--mostrar-navegador", action="store_true")
    args = ap.parse_args()

    aplicar = not args.dry_run

    caminho = Path(args.arquivo)
    if not caminho.exists():
        print("ERRO: planilha nao encontrada: %s" % caminho)
        return 1
    if aplicar and planilha_aberta(caminho):
        print("ERRO: feche a planilha no Excel antes de rodar (arquivo em uso): %s" % caminho)
        return 1
    wb = openpyxl.load_workbook(caminho)  # preserva formulas (I1)
    ws = wb[args.aba]

    # ---- le planilha ----
    ultima_linha = 1
    nomes_existentes = set()
    # A referencia (coluna F) guarda o ID da transacao no Numera quando ja
    # conhecido. Para linhas antigas, sem ID, usamos uma contagem por
    # assinatura exata (nome + data + valor + observacao), sem bloquear dois
    # lancamentos diferentes no mesmo dia.
    ids_planilha = set()
    assinaturas_planilha: Dict[Tuple[str, date, float, str], int] = {}
    ultima_data: Dict[Tuple[str, str], date] = {}
    for r in range(2, ws.max_row + 1):
        nome = ws.cell(r, 1).value
        if not nome or not str(nome).strip():
            continue
        ultima_linha = r
        nome = str(nome).strip()
        nomes_existentes.add(nome)
        obs = str(ws.cell(r, 4).value or "")
        tipo = OBS_ALUGUEL if "ALUGUEL" in norm(obs) else OBS_SEMANAL
        d = ws.cell(r, 2).value
        if hasattr(d, "date"):
            d = d.date()
        elif isinstance(d, str):
            try:
                d = datetime.strptime(d[:10], "%Y-%m-%d").date()
            except ValueError:
                d = None
        if d:
            chave = (norm(nome), tipo)
            if chave not in ultima_data or d > ultima_data[chave]:
                ultima_data[chave] = d
            try:
                valor_existente = round(abs(float(ws.cell(r, 3).value)), 2)
            except (TypeError, ValueError):
                valor_existente = None
            if valor_existente is not None:
                assinatura = (norm(nome), d, valor_existente, tipo)
                assinaturas_planilha[assinatura] = assinaturas_planilha.get(assinatura, 0) + 1
        referencia = ws.cell(r, 6).value
        if referencia is not None and str(referencia).strip():
            ids_planilha.add(str(referencia).strip())
    nomes_existentes = sorted(nomes_existentes)
    # Ultima data global por tipo: usada como piso quando a descricao do Numera
    # nao casa com nenhum nome da planilha (evita lancar registros antigos).
    ultima_global: Dict[str, date] = {}
    for (_nome_k, _tipo_k), _d in ultima_data.items():
        if _tipo_k not in ultima_global or _d > ultima_global[_tipo_k]:
            ultima_global[_tipo_k] = _d
    print("Aba %s | ultima linha preenchida %d | nomes distintos %d" % (args.aba, ultima_linha, len(nomes_existentes)))

    # ---- busca Numera ----
    # Padrao: somente a semana atual (segunda-feira ate ontem), para lancar so
    # os vales da semana. --de/--ate informam um intervalo exato. --tudo
    # restaura o comportamento antigo (historico desde a ultima data).
    hoje = date.today()
    ontem = hoje - timedelta(days=1)
    if args.de:
        data_min = datetime.strptime(args.de, "%Y-%m-%d").date()
    elif args.tudo:
        data_min = None
    else:
        data_min = hoje - timedelta(days=hoje.weekday())
        if hoje.weekday() == 0:  # segunda: usa a semana anterior completa
            data_min -= timedelta(days=7)
    data_max = datetime.strptime(args.ate, "%Y-%m-%d").date() if args.ate else ontem
    if data_min and data_min > data_max:
        raise ValueError("--de nao pode ser posterior a --ate")
    # O corte por "ultima data do funcionario" so faz sentido no modo historico;
    # na semana atual ele esconderia lancamentos faltantes de dias anteriores.
    usar_corte = args.tudo and not args.de and not args.ate

    rotulo = "semana atual" if not args.de and not args.tudo else "intervalo informado"
    if usar_corte:
        rotulo = "historico"
    print("Janela: %s a %s (%s)" % (
        data_min.strftime("%d/%m/%Y") if data_min else "inicio da planilha",
        data_max.strftime("%d/%m/%Y"), rotulo))

    if data_min:
        periodos = [f"range:{data_min:%Y-%m-%d}:{data_max:%Y-%m-%d}"]
    else:
        if ultima_data:
            mais_antiga = min(ultima_data.values())
            ano_ini, mes_ini = mais_antiga.year, mais_antiga.month
        else:
            ano_ini, mes_ini = (int(x) for x in args.desde.split("-"))
        periodos = []
        a, m = ano_ini, mes_ini
        while (a, m) <= (data_max.year, data_max.month):
            periodos.append("%04d-%02d" % (a, m))
            m += 1
            if m > 12:
                m = 1
                a += 1
    print("Periodos buscados: %s a %s (corte: %s)" % (
        periodos[0] if periodos else "-", periodos[-1] if periodos else "-",
        data_max.strftime("%d/%m/%Y")))

    sessao = SessaoNumera(headless=not args.mostrar_navegador)
    sessao.abrir()
    try:
        adiant = []
        ids_numera = set()
        for per in periodos:
            for t in sessao.listar_transacoes({"period": per, "per_page": 200}):
                d = str(t.get("description") or "")
                if str(t.get("category_id")) != CATEGORIA_SALARIO:
                    continue
                if "ADIANTAMENTO" not in norm(d) and "ADINTAMENTO" not in norm(d):
                    continue
                tx_id = str(t.get("id") or t.get("transaction_id") or "").strip()
                if tx_id and tx_id in ids_numera:
                    continue
                if tx_id:
                    ids_numera.add(tx_id)
                adiant.append(t)
    finally:
        sessao.fechar()

    # ---- monta novas linhas ----
    novas: List[Dict[str, Any]] = []
    ignoradas = []
    ja_existe = 0
    assinaturas_consumidas: Dict[Tuple[str, date, float, str], int] = {}
    for t in sorted(adiant, key=lambda x: str(x.get("date"))):
        desc = str(t.get("description") or "")
        tx_id = str(t.get("id") or t.get("transaction_id") or "").strip()
        dh = str(t.get("date") or "")[:10]
        try:
            d = datetime.strptime(dh, "%Y-%m-%d").date()
        except ValueError:
            continue
        if d > data_max:
            continue
        if data_min and d < data_min:
            continue
        try:
            v = round(abs(float(str(t.get("amount")).replace(",", "."))), 2)
        except (TypeError, ValueError):
            continue
        nome = nome_planilha(desc, nomes_existentes)
        tipo = tipo_obs(desc)
        assinatura = (norm(nome), d, v, tipo)
        ocorrencias = assinaturas_consumidas.get(assinatura, 0)
        if tx_id and tx_id in ids_planilha:
            ja_existe += 1
            continue
        if ocorrencias < assinaturas_planilha.get(assinatura, 0):
            assinaturas_consumidas[assinatura] = ocorrencias + 1
            ja_existe += 1
            continue
        if usar_corte:
            corte = ultima_data.get((norm(nome), tipo))
            if corte is None:
                # Nome do Numera nao casou com a planilha: usa a ultima data
                # global do tipo apenas como piso (o que for posterior entra).
                corte = ultima_global.get(tipo)
            if corte and d < corte:
                ignoradas.append((nome, d, v, "antes da ultima data", desc))
                continue
        assinaturas_consumidas[assinatura] = ocorrencias + 1
        novas.append({"nome": nome, "data": d, "valor": v, "obs": tipo, "desc": desc, "id": tx_id})

    print("\nAdiantamentos no Numera:", len(adiant))
    print("Novas linhas:", len(novas), "| ja existentes (id/assinatura):", ja_existe,
          "| ignoradas por data:", len(ignoradas))
    for n in novas:
        print("   %-24s %s  R$%8.2f  %s   (de: %s)" % (
            n["nome"], n["data"].strftime("%d/%m/%Y"), n["valor"], n["obs"], n["desc"]))

    if aplicar and novas:
        linha = ultima_linha + 1
        for n in novas:
            ws.cell(linha, 1, n["nome"])
            ws.cell(linha, 2, datetime(n["data"].year, n["data"].month, n["data"].day))
            ws.cell(linha, 3, n["valor"])
            ws.cell(linha, 4, n["obs"])
            if n.get("id"):
                ws.cell(linha, 6, n["id"])
            linha += 1
        try:
            backup = backup_planilha(caminho)
            print("\nBackup criado em %s" % backup)
            wb.save(caminho)
        except PermissionError:
            print("\nERRO: nao consegui gravar. Feche a planilha no Excel e rode de novo.")
            return 1
        print("\nGravadas %d linhas em %s (aba %s)" % (len(novas), caminho, args.aba))
    elif aplicar and not novas:
        print("\nNada novo para gravar: planilha ja esta atualizada.")
    else:
        print("\n(dry-run) Nada foi gravado. Rode sem --dry-run para lancar na planilha.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
