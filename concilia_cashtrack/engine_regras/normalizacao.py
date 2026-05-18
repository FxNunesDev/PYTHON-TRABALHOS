import re
import unicodedata
from typing import List


_DOC_PAT = re.compile(
    r"(\d{2,3}[.\s]?\d{3}[.\s]?\d{3}[/-]?\d{2,4}"
    r"|\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}"
    r"|\*{2,}\.?\d{2,3}\.?\d{3}\.?\d{3}[- ]\*{2,})"
)

STOPWORDS_REGRAS = {
    "PIX",
    "EMITIDO",
    "RECEBIDO",
    "OUTRA",
    "MESMA",
    "IF",
    "PAGAMENTO",
    "RECEBIMENTO",
    "TRANSFERENCIA",
    "TRANSF",
    "CONTA",
    "CONTAS",
    "BANCO",
    "PAGTO",
    "TED",
    "DOC",
    "CHAVE",
    "CPF",
    "CNPJ",
    "LTDA",
    "S",
    "A",
    "ADIANTAMENTO",
    "SEMANAL",
    "SEMANANA",
    "SEMANA",
    "PARC",
}


def normalizar_texto(texto: str) -> str:
    if not texto:
        return ""

    texto = str(texto).strip().upper()
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(ch for ch in texto if not unicodedata.combining(ch))
    texto = re.sub(r"\s+", " ", texto)
    return texto.strip()


def remover_documentos(texto: str) -> str:
    if not texto:
        return ""
    return _DOC_PAT.sub("", texto).strip()


def _remover_marcadores_borda(texto: str) -> str:
    """
    Remove marcadores soltos no começo/fim, como "- " ou separadores repetidos.
    """
    texto = re.sub(r"^[\s\-_/|;:,.]+", "", texto or "")
    texto = re.sub(r"[\s\-_/|;:,.]+$", "", texto or "")
    return re.sub(r"\s+", " ", texto).strip()


def extrair_nome_pix(detalhes: str) -> str:
    """
    Tenta extrair o nome/texto útil depois do PAGAMENTO PIX.
    """
    d = normalizar_texto(detalhes)
    if not d:
        return ""

    if "PAGAMENTO PIX" in d:
        parte = d.split("PAGAMENTO PIX", 1)[1].strip()
    else:
        idx = d.rfind("PIX")
        parte = d[idx + 3 :].strip() if idx >= 0 else d

    parte = remover_documentos(parte)
    parte = re.split(r"\s+-\s+PIX|\s+-\s+|\s+PIX$", parte)[0].strip()
    parte = re.sub(r"[^A-Z0-9 ]+", " ", parte)
    parte = _remover_marcadores_borda(parte)

    if len(parte) < 3:
        return ""

    return parte[:80]


def extrair_descricao_usuario(detalhes: str) -> str:
    """
    Remove prefixo bancário e tenta deixar só o texto útil.
    """
    bruto = (detalhes or "").strip()
    if not bruto:
        return ""

    s = normalizar_texto(bruto)

    if "PAGAMENTO PIX" in s:
        s = s.split("PAGAMENTO PIX", 1)[1].strip()

    s = re.sub(r"\s*-\s*PIX\s*$", "", s, flags=re.IGNORECASE).strip()
    s = remover_documentos(s)
    s = re.sub(r"[^A-Z0-9 /-]+", " ", s)
    s = _remover_marcadores_borda(s)

    if not s:
        return ""

    return s[:120]


def limpar_descricao_para_exibicao(texto: str) -> str:
    """
    Limpeza conservadora para usar em logs e comparações.
    """
    if not texto:
        return ""

    extraido = extrair_descricao_usuario(texto)
    if extraido:
        return extraido

    texto = normalizar_texto(texto)
    texto = remover_documentos(texto)
    texto = re.sub(r"\s*-\s*PIX\s*$", "", texto, flags=re.IGNORECASE)
    texto = _remover_marcadores_borda(texto)
    return texto


def tokens_para_regra(texto: str) -> List[str]:
    """
    Gera tokens candidatos para when_all.
    Remove ruídos, números puros e palavras muito genéricas.
    """
    texto = normalizar_texto(texto)
    texto = remover_documentos(texto)

    tokens = re.findall(r"[A-Z0-9]+", texto)
    saida = []

    for token in tokens:
        if token in STOPWORDS_REGRAS:
            continue
        if token.isdigit():
            continue
        if len(token) < 3:
            continue
        saida.append(token)

    # remove duplicados preservando ordem
    vistos = set()
    final = []
    for t in saida:
        if t not in vistos:
            vistos.add(t)
            final.append(t)

    return final[:8]
