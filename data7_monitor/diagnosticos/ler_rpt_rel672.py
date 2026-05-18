# -*- coding: utf-8 -*-
from __future__ import annotations

from collections import Counter
from pathlib import Path
import re
import sys
from datetime import datetime


ROOT_DIR = Path(__file__).resolve().parents[1]
OUT_DIR = Path(__file__).resolve().parent / "saida"
OUT_FILE = OUT_DIR / "rel672_dump.txt"


ASCII_RE = re.compile(rb"[ -~]{4,}")
UTF16_RE = re.compile(rb"(?:[\x20-\x7E]\x00){4,}")


SQL_KEYWORDS = (
    "select",
    "from",
    "join",
    "where",
    "group by",
    "order by",
    "having",
    "union",
    "distinct",
    "left join",
    "inner join",
    "right join",
)


def log(msg: str) -> None:
    print(msg, flush=True)


def localizar_rpt(argv: list[str]) -> Path | None:
    if len(argv) > 1:
        candidato = Path(argv[1]).expanduser()
        if candidato.exists():
            return candidato.resolve()
        return None

    candidatos = []
    for base in [Path.cwd(), ROOT_DIR, ROOT_DIR.parent]:
        if base.exists():
            candidatos.extend(base.rglob("rel672.rpt"))
            candidatos.extend(base.rglob("REL672.RPT"))
    if candidatos:
        candidatos = sorted({p.resolve() for p in candidatos}, key=lambda p: len(str(p)))
        return candidatos[0]
    return None


def _clean_texto(texto: str) -> str:
    texto = texto.replace("\x00", " ")
    texto = re.sub(r"[ \t]+", " ", texto)
    texto = re.sub(r"\s+\n", "\n", texto)
    return texto.strip()


def _extrair_ascii(data: bytes) -> list[str]:
    return [chunk.decode("latin-1", errors="ignore") for chunk in ASCII_RE.findall(data)]


def _extrair_utf16(data: bytes) -> list[str]:
    strings = []
    for chunk in UTF16_RE.findall(data):
        try:
            strings.append(chunk.decode("utf-16le", errors="ignore"))
        except Exception:
            continue
    return strings


def extrair_strings(data: bytes) -> list[str]:
    strings = _extrair_ascii(data) + _extrair_utf16(data)
    limpos = []
    vistos = set()
    for texto in strings:
        texto = _clean_texto(texto)
        if len(texto) < 4:
            continue
        chave = texto.lower()
        if chave in vistos:
            continue
        vistos.add(chave)
        limpos.append(texto)
    return limpos


def classificar_strings(strings: list[str]) -> dict[str, list[str]]:
    sql = []
    tabelas = []
    campos = []
    parametros = []
    formulas = []
    status = []

    tabela_re = re.compile(
        r"\b(?:from|join|into|update|delete\s+from)\s+([A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)?)",
        re.IGNORECASE,
    )
    campo_re = re.compile(r"\b[a-zA-Z_][a-zA-Z0-9_]{2,}\b")
    parametro_re = re.compile(r"(\{\?[^}]+\}|\?[A-Za-z0-9_ ]+|parameter\s*:\s*[A-Za-z0-9_ ]+)", re.IGNORECASE)
    status_re = re.compile(r"\b(?:A|B|C|P|X|R|D)\b")
    formula_re = re.compile(
        r"\b(?:if|then|else|whileprintingrecords|sum|average|count|evaluateafter|recordselectionformula|totext|tonumber|datevar)\b",
        re.IGNORECASE,
    )

    for texto in strings:
        texto_norm = texto.strip()
        if not texto_norm:
            continue
        if any(k in texto_norm.lower() for k in SQL_KEYWORDS):
            sql.append(texto_norm)
            for match in tabela_re.findall(texto_norm):
                tabelas.append(match)
        if parametro_re.search(texto_norm):
            parametros.append(texto_norm)
        if formula_re.search(texto_norm):
            formulas.append(texto_norm)
        if status_re.search(texto_norm) and len(texto_norm) <= 80:
            if any(token in texto_norm.upper() for token in ["STATUS", "SITUAC", "BAIX", "ABER", "VENC", "CANCEL", "ATRA"]):
                status.append(texto_norm)
        if any(ch in texto_norm for ch in ["{", "}", "[", "]", "(", ")", "=", "<", ">", "+", "-", "*", "/"]):
            if len(texto_norm) <= 120:
                campos.extend(campo_re.findall(texto_norm))

    return {
        "sql": sql,
        "tabelas": tabelas,
        "campos": campos,
        "parametros": parametros,
        "formulas": formulas,
        "status": status,
    }


def _unique_sorted(items: list[str]) -> list[str]:
    return sorted({item.strip() for item in items if str(item).strip()}, key=lambda s: s.lower())


def _snippets(strings: list[str], palavras: list[str], limite: int = 50) -> list[str]:
    achados = []
    palavras_lower = [p.lower() for p in palavras if p]
    for texto in strings:
        texto_lower = texto.lower()
        if any(p in texto_lower for p in palavras_lower):
            achados.append(texto)
        if len(achados) >= limite:
            break
    return achados


def _contar_keywords(strings: list[str]) -> Counter:
    counter: Counter = Counter()
    for texto in strings:
        lower = texto.lower()
        for chave in SQL_KEYWORDS:
            if chave in lower:
                counter[chave] += 1
    return counter


def analisar_rpt(path: Path) -> dict[str, object]:
    data = path.read_bytes()
    strings = extrair_strings(data)
    classified = classificar_strings(strings)

    sql_unique = _unique_sorted(classified["sql"])
    tabelas_unique = _unique_sorted(classified["tabelas"])
    campos_unique = _unique_sorted(classified["campos"])
    parametros_unique = _unique_sorted(classified["parametros"])
    formulas_unique = _unique_sorted(classified["formulas"])
    status_unique = _unique_sorted(classified["status"])

    status_padroes = sorted(
        {
            match
            for texto in strings
            for match in re.findall(r"\b(?:A|B|C|P|X|R|D)\b", texto.upper())
        }
    )

    return {
        "arquivo": path,
        "bytes": len(data),
        "strings_total": len(strings),
        "sql": sql_unique,
        "tabelas": tabelas_unique,
        "campos": campos_unique,
        "parametros": parametros_unique,
        "formulas": formulas_unique,
        "status": status_unique,
        "status_padroes": status_padroes,
        "keyword_counts": _contar_keywords(strings),
        "snippets_sql": _snippets(strings, ["select", "from", "join", "where", "group by", "order by", "having"]),
        "snippets_param": _snippets(strings, ["?", "parameter", "{?"]),
        "snippets_formula": _snippets(strings, ["if ", "then", "else", "sum(", "whileprintingrecords", "recordselectionformula"]),
        "strings": strings,
    }


def gerar_relatorio(resultado: dict[str, object]) -> str:
    linhas: list[str] = []
    linhas.append("DUMP CRYSTAL REPORT - rel672.rpt")
    linhas.append("=" * 90)
    linhas.append(f"Arquivo: {resultado['arquivo']}")
    linhas.append(f"Data da leitura: {datetime.now().strftime('%d-%m-%Y %H:%M:%S')}")
    linhas.append(f"Tamanho em bytes: {resultado['bytes']}")
    linhas.append(f"Strings extraidas: {resultado['strings_total']}")
    linhas.append("")

    keyword_counts: Counter = resultado["keyword_counts"]  # type: ignore[assignment]
    linhas.append("CONTAGEM DE PALAVRAS-CHAVE SQL")
    if keyword_counts:
        for chave, qtde in keyword_counts.most_common():
            linhas.append(f"- {chave}: {qtde}")
    else:
        linhas.append("- nenhuma palavra-chave SQL encontrada")
    linhas.append("")

    def bloco(titulo: str, itens: list[str]) -> None:
        linhas.append(titulo)
        linhas.append("-" * len(titulo))
        if not itens:
            linhas.append("(vazio)")
        else:
            for item in itens:
                linhas.append(item)
        linhas.append("")

    bloco("SQLs / trechos com SQL", resultado["snippets_sql"])  # type: ignore[arg-type]
    bloco("TABELAS ENCONTRADAS", resultado["tabelas"])  # type: ignore[arg-type]
    bloco("CAMPOS / TOKENS ENCONTRADOS", resultado["campos"])  # type: ignore[arg-type]
    bloco("PARAMETROS / VARIAVEIS", resultado["parametros"])  # type: ignore[arg-type]
    bloco("FORMULAS CRYSTAL", resultado["formulas"])  # type: ignore[arg-type]
    bloco("STATUS / PALAVRAS DE STATUS", resultado["status"])  # type: ignore[arg-type]
    bloco("PADROES DE STATUS SIMPLES", resultado["status_padroes"])  # type: ignore[arg-type]
    bloco("OUTROS TRECHOS SQL / FORMULA", resultado["snippets_formula"])  # type: ignore[arg-type]

    linhas.append("EXTRATO BRUTO ENCURTADO")
    linhas.append("-" * 24)
    strings: list[str] = resultado["strings"]  # type: ignore[assignment]
    for texto in strings[:500]:
        linhas.append(texto)
    if len(strings) > 500:
        linhas.append(f"... ({len(strings) - 500} strings adicionais omitidas)")

    linhas.append("")
    linhas.append("OBSERVACAO")
    linhas.append("Este dump usa extração heurística de strings ASCII e UTF-16LE.")
    linhas.append("Se o rel672.rpt estiver compactado ou protegido, pode ser necessário um parser Crystal dedicado.")
    return "\n".join(linhas)


def main(argv: list[str]) -> int:
    rpt = localizar_rpt(argv)
    if rpt is None:
        log("[REL672] arquivo rel672.rpt nao encontrado")
        log("[REL672] use: python diagnosticos/ler_rpt_rel672.py <caminho_para_rel672.rpt>")
        return 1

    resultado = analisar_rpt(rpt)
    relatorio = gerar_relatorio(resultado)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT_FILE.write_text(relatorio, encoding="utf-8")

    log(f"[REL672] arquivo={rpt}")
    log(f"[REL672] dump gerado em {OUT_FILE}")
    log(f"[REL672] strings={resultado['strings_total']} | sql={len(resultado['sql'])} | tabelas={len(resultado['tabelas'])} | formulas={len(resultado['formulas'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
