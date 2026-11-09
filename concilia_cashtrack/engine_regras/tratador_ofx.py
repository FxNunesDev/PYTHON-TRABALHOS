# -*- coding: utf-8 -*-
"""
tratador_ofx.py

Objetivo:
- Ler um arquivo OFX bruto
- Tratar descrições bancárias
- Gerar um novo OFX com descrições limpas para importação no Cashtrack

Padrões prioritários tratados:
1) Pagamento Pix ***.326.561-** BREDE 1603 a 2003 CARTAO
   -> mantém apenas: BREDE 1603 a 2003 CARTAO

2) PIX EMITIDO OUTRA IF - PAGAMENTO PIX ***.326.561-** - BREDE 1603 A 2003 CARTAO
   -> mantém apenas: BREDE 1603 A 2003 CARTAO

3) DEB. TIT.COMPE EFETIVADO CONTABILIDADE 1 PARC FEVEREIRO
   -> mantém apenas: CONTABILIDADE 1 PARC FEVEREIRO

Observações:
- O script altera os campos <NAME>...</NAME> e <MEMO>...</MEMO>
- Mantém a estrutura do OFX
- Se não encontrar padrão conhecido, aplica apenas limpeza leve
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Optional


# =========================================================
# CONFIG
# =========================================================

INPUT_DIR_DEFAULT = r"C:\Users\Usuario\Desktop\PYTHON TRABALHOS\concilia_cashtrack\01_EntradaOFX\ofx"
OUTPUT_DIR_DEFAULT = r"C:\Users\Usuario\Desktop\PYTHON TRABALHOS\concilia_cashtrack\01_EntradaOFX\ofx_tratado"

ENV_INPUT_FILE = "CASH_OFX_INPUT_FILE"
ENV_OUTPUT_FILE = "CASH_OFX_OUTPUT_FILE"
ENV_INPUT_DIR = "CASH_OFX_INPUT_DIR"
ENV_OUTPUT_DIR = "CASH_OFX_OUTPUT_DIR"


# =========================================================
# LOG
# =========================================================

def log(msg: str) -> None:
    print(msg, flush=True)


# =========================================================
# UTIL
# =========================================================

def normalizar_texto(txt: str) -> str:
    """
    Normalização leve.
    Não remove conteúdo útil.
    """
    if txt is None:
        return ""

    txt = str(txt)

    # normaliza traços
    txt = txt.replace("–", "-").replace("—", "-").replace("−", "-")

    # normaliza espaços
    txt = txt.replace("\t", " ").replace("\r", " ").replace("\n", " ")
    txt = re.sub(r"\s+", " ", txt)

    # remove espaços sobrando nas bordas
    txt = txt.strip()

    return txt


def limpar_bordas(txt: str) -> str:
    """
    Limpeza leve final.
    """
    txt = normalizar_texto(txt)
    # Remove marcadores de borda que costumam sobrar no começo/fim
    # Ex.: "- JUROS ITAU ..." -> "JUROS ITAU ..."
    txt = re.sub(r"^[\s\-_/|;:,.]+", "", txt)
    txt = re.sub(r"[\s\-_/|;:,.]+$", "", txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    return txt


def eh_recebimento_pix(txt: str) -> bool:
    """
    Não queremos aplicar a mesma lógica de extração em recebimentos.
    """
    t = normalizar_texto(txt).upper()
    return t.startswith("RECEBIMENTO PIX")


def eh_pagamento_pix(txt: str) -> bool:
    t = normalizar_texto(txt).upper()
    return t.startswith("PAGAMENTO PIX")


def parece_documento_inicio(tokens: list[str], idx: int) -> int:
    """
    Verifica quantos tokens a partir de idx parecem ser CPF/CNPJ/documento mascarado.

    Retorna:
    - 0 se não parece documento
    - quantidade de tokens consumidos se parece documento

    Exemplos:
    ***.326.561-**             -> 1 token
    10.861.044 0001-60         -> 2 tokens
    04.155.871 0001-35         -> 2 tokens
    30.752.324 0001-47         -> 2 tokens
    """
    if idx >= len(tokens):
        return 0

    t1 = tokens[idx]

    # CPF mascarado / documento mascarado em 1 token
    if re.fullmatch(r"[*.\d]+-\*\*|[*.\d]+-\d{2}|[*.\d/]+-\*\*|[*.\d/]+-\d{2}", t1):
        return 1

    # CPF/CNPJ partido em 2 tokens: 10.861.044 0001-60
    if idx + 1 < len(tokens):
        t2 = tokens[idx + 1]

        # CNPJ comum partido em 2 tokens
        if re.fullmatch(r"\d{2}\.\d{3}\.\d{3}", t1) and re.fullmatch(r"\d{4}-\d{2}", t2):
            return 2

        # CNPJ mascarado partido em 2 tokens
        if re.fullmatch(r"[*\d]{2}\.[*\d]{3}\.[*\d]{3}", t1) and re.fullmatch(r"\d{4}-\*\*|\d{4}-\d{2}", t2):
            return 2

    return 0


# =========================================================
# EXTRATORES PRIORITÁRIOS
# =========================================================

def extrair_texto_pagamento_pix(txt: str) -> Optional[str]:
    """
    Caso real visto no seu OFX:
    Pagamento Pix ***.326.561-** BREDE 1603 a 2003 CARTAO
    Pagamento Pix 10.861.044 0001-60 CASA DO PINTOR 2003 a 2603

    Regra:
    - remove "Pagamento Pix"
    - remove o documento logo depois
    - mantém apenas o texto digitado
    """
    if not txt:
        return None

    bruto = normalizar_texto(txt)

    if eh_recebimento_pix(bruto):
        return None

    if not eh_pagamento_pix(bruto):
        return None

    # remove prefixo "Pagamento Pix"
    resto = re.sub(r"^PAGAMENTO\s+PIX\s+", "", bruto, flags=re.IGNORECASE).strip()
    if not resto:
        return None

    tokens = resto.split()
    consumir = parece_documento_inicio(tokens, 0)

    if consumir <= 0:
        return None

    final_tokens = tokens[consumir:]
    final = " ".join(final_tokens)
    final = limpar_bordas(final)

    return final or None


def extrair_texto_pix_emitido(txt: str) -> Optional[str]:
    """
    Caso:
    PIX EMITIDO OUTRA IF - PAGAMENTO PIX ***.326.561-** - BREDE 1603 A 2003 CARTAO
    """
    if not txt:
        return None

    bruto = normalizar_texto(txt)

    padroes = [
        r"""
        ^PIX\ EMITIDO\ OUTRA\ IF
        \s*-\s*
        PAGAMENTO\ PIX
        \s+
        .*?
        \s*-\s*
        (?P<final>.+)$
        """,
        r"""
        ^PIX\ EMITIDO\ OUTRA\ IF
        \s+
        PAGAMENTO\ PIX
        \s+
        .*?
        \s*-\s*
        (?P<final>.+)$
        """,
    ]

    for padrao in padroes:
        m = re.match(padrao, bruto, flags=re.IGNORECASE | re.VERBOSE)
        if m:
            final = limpar_bordas(m.group("final"))
            if final:
                return final

    return None


def extrair_texto_deb_tit_compe(txt: str) -> Optional[str]:
    """
    Caso:
    DEB. TIT.COMPE EFETIVADO CONTABILIDADE 1 PARC FEVEREIRO
    """
    if not txt:
        return None

    bruto = normalizar_texto(txt)

    padroes = [
        r"^DEB\.?\s*TIT\.?\s*COMPE\s*EFETIVADO\s*-\s*(?P<final>.+)$",
        r"^DEB\.?\s*TIT\.?\s*COMPE\s*EFETIVADO\s+(?P<final>.+)$",
    ]

    for padrao in padroes:
        m = re.match(padrao, bruto, flags=re.IGNORECASE)
        if m:
            final = limpar_bordas(m.group("final"))
            if final:
                return final

    return None


def extrair_texto_pix_emitido_simples(txt: str) -> Optional[str]:
    if not txt:
        return None

    bruto = normalizar_texto(txt)

    padroes = [
        r"^PIX\s+EMITIDO\s+OUTRA\s+IF\s*-\s*(?P<final>.+)$",
        r"^PIX\s+EMITIDO\s+OUTRA\s+IF\s+(?P<final>.+)$",
    ]

    for padrao in padroes:
        m = re.match(padrao, bruto, flags=re.IGNORECASE)
        if m:
            final = limpar_bordas(m.group("final"))
            final = re.sub(r"\s*-\s*PIX\s*$", "", final, flags=re.IGNORECASE).strip()
            if final:
                return final

    return None


def limpar_memo_pix_marker(txt: str) -> Optional[str]:
    """
    Alguns bancos gravam MEMO como marcador técnico ("PIX EMITIDO OUTRA IF"),
    e o Cashtrack concatena MEMO + NAME no título da linha.
    Nesses casos, limpamos o MEMO para não poluir a descrição visível.
    """
    bruto = normalizar_texto(txt)
    if not bruto:
        return None
    if re.fullmatch(r"PIX\s+EMITIDO\s+OUTRA\s+IF", bruto, flags=re.IGNORECASE):
        return ""
    if re.fullmatch(r"PAGAMENTO\s+PIX", bruto, flags=re.IGNORECASE):
        return ""
    # Marcador "MESMA TIT(ULARIDADE)" (mesmo titular) nao agrega nada a descricao.
    if re.fullmatch(
        r"(?:PIX\s+EMITIDO\s+OUTRA\s+IF\s*-\s*)?MESMA\s+TIT(?:ULARIDADE)?\.?",
        bruto,
        flags=re.IGNORECASE,
    ):
        return ""
    return None


# =========================================================
# TRANSFERENCIAS ENTRE CONTAS
# =========================================================

# Ruido tecnico que os bancos/OpenFinance colocam nas transferencias.
_TRANSF_TECNICOS_RE = re.compile(
    r"""
    (?:CR[ÉE]D|D[ÉE]B)\.?\s*TRANSF\.?\s*CONTAS   # CRED.TRANSF.CONTAS / DÉB.TRANSF.CONTAS
    | INTERCREDIS
    | MESMA\s+TIT(?:ULARIDADE)?\.?
    | FAV\.?:
    | REM\.?:
    | PIX\s+EMITIDO\s+OUTRA\s+IF
    | \|@
    | @
    """,
    flags=re.IGNORECASE | re.VERBOSE,
)

# Numero tecnico no meio/fim ("- 3261").
_TRANSF_NUM_RE = re.compile(r"\s*-\s*\d{3,}\b")

# "TRANSF" humano: nao precedido por ponto/letra e nao seguido de ponto
# (evita casar o TRANSF tecnico de "CRED.TRANSF.CONTAS").
_TRANSF_HUMANO_RE = re.compile(r"(?<![.\w])TRANSF(?!\.)", flags=re.IGNORECASE)


def padronizar_transferencia(txt: str) -> Optional[str]:
    """Padroniza transferencias entre contas removendo o ruido do banco.

    Mantem apenas o trecho humano a partir de "TRANSF". Ex.:

        REM.: EMPRESA X TRANSF ENTRE CONTAS SICOOB CRED.TRANSF.CONTAS INTERCREDIS
            -> TRANSF ENTRE CONTAS SICOOB

        DÉB.TRANSF.CONTAS MESMA TIT.INTERCREDIS - FAV.: X|@TRANSF UNIDAS PARA SICOOB
            -> TRANSF UNIDAS PARA SICOOB

    Retorna ``None`` quando a descricao nao e uma transferencia.
    """
    if not txt:
        return None

    bruto = normalizar_texto(txt)
    limpo = _TRANSF_TECNICOS_RE.sub(" ", bruto)
    limpo = re.sub(r"\s+", " ", limpo).strip(" -.,;:|@")

    match = _TRANSF_HUMANO_RE.search(limpo)
    if not match:
        return None

    final = limpo[match.start():].strip(" -.,;:|@")
    final = _TRANSF_NUM_RE.split(final, maxsplit=1)[0].strip(" -.,;:|@")
    final = re.sub(r"\s+", " ", final).strip()
    return final or None


# =========================================================
# TRATAMENTO CENTRAL
# =========================================================

def limpeza_leve_generica(txt: str) -> str:
    """
    Fallback bem conservador.
    """
    txt = normalizar_texto(txt)
    txt = limpar_bordas(txt)
    return txt


# =========================================================
# PADRONIZACAO DE FORNECEDORES CONHECIDOS
# =========================================================

# Alguns bancos mudam o NAME do titulo de um mes para outro. O Sicoob passou a
# enviar apenas "LINQTELECOM <local>"; antes vinha o produto junto
# ("INTERNET STG LINQTELECOM", "CD INTERNET LINQTELECOM"). As regras YAML sao
# ancoradas no padrao antigo (INTERNET + local), entao convertemos de volta.
# A chave e comparada no texto normalizado e exige match completo.
_ALIASES_DESCRICAO = {
    "LINQTELECOM CASA": "INTERNET CASA",
    "LINQTELECOM OFICINA": "INTERNET STG",
    "LINQTELECOM CD MOVIDA": "INTERNET CD MOVIDA",
    "LINQTELECOM MOVIDA": "INTERNET MOVIDA",
}


def padronizar_descricao_conhecida(txt: str) -> str:
    """Troca descricoes conhecidas pelo padrao usado nas regras YAML.

    Retorna o proprio texto quando nao houver equivalencia, para nao alterar
    descricoes que apenas contenham o fornecedor.
    """
    bruto = normalizar_texto(txt)
    if not bruto:
        return bruto
    chave = normalizar_texto(bruto).upper()
    return _ALIASES_DESCRICAO.get(chave, bruto)


def _tratar_descricao_ofx_base(txt: str) -> str:
    """
    Ordem de prioridade:
    0) Transferencia entre contas
    1) Pagamento Pix [doc] [texto]
    2) PIX EMITIDO OUTRA IF - PAGAMENTO PIX [doc] - [texto]
    3) DEB. TIT.COMPE EFETIVADO [texto]
    4) fallback leve
    """
    original = normalizar_texto(txt)

    if not original:
        return original

    # não mexer em recebimentos
    if eh_recebimento_pix(original):
        return limpeza_leve_generica(original)

    # 0) Transferencia entre contas
    transferencia = padronizar_transferencia(original)
    if transferencia:
        return transferencia

    # 1) Pagamento Pix [doc] [texto]
    tratado = extrair_texto_pagamento_pix(original)
    if tratado:
        return tratado

    # 2) PIX EMITIDO OUTRA IF - texto
    tratado = extrair_texto_pix_emitido_simples(original)
    if tratado:
        return tratado

    # 3) DEB. TIT.COMPE EFETIVADO
    tratado = extrair_texto_deb_tit_compe(original)
    if tratado:
        return tratado

    # 4) fallback
    return limpeza_leve_generica(original)


def tratar_descricao_ofx(txt: str) -> str:
    """Limpa a descricao e aplica a padronizacao de fornecedores conhecidos."""
    return padronizar_descricao_conhecida(_tratar_descricao_ofx_base(txt))


# =========================================================
# OFX
# =========================================================

def substituir_tags_ofx(ofx_texto: str) -> str:
    """
    Trata conteúdos entre:
    - <NAME> ... </NAME>
    - <MEMO> ... </MEMO>

    Sem engolir o fechamento da tag.
    """

    def repl_name(match: re.Match) -> str:
        abertura = match.group(1)
        valor = match.group(2)
        fechamento = match.group(3)

        tratado = tratar_descricao_ofx(valor)

        if valor != tratado:
            log(f"[NAME] '{valor}'  -->  '{tratado}'")

        return f"{abertura}{tratado}{fechamento}"

    def repl_memo(match: re.Match) -> str:
        abertura = match.group(1)
        valor = match.group(2)
        fechamento = match.group(3)

        tratado = tratar_descricao_ofx(valor)
        memo_marker = limpar_memo_pix_marker(valor)
        if memo_marker is not None:
            tratado = memo_marker

        if valor != tratado:
            log(f"[MEMO] '{valor}'  -->  '{tratado}'")

        return f"{abertura}{tratado}{fechamento}"

    # padrão com fechamento explícito
    ofx_texto = re.sub(
        r"(<NAME>)(.*?)(</NAME>)",
        repl_name,
        ofx_texto,
        flags=re.IGNORECASE | re.DOTALL,
    )

    ofx_texto = re.sub(
        r"(<MEMO>)(.*?)(</MEMO>)",
        repl_memo,
        ofx_texto,
        flags=re.IGNORECASE | re.DOTALL,
    )

    return ofx_texto


# =========================================================
# ARQUIVOS
# =========================================================

def achar_arquivo_mais_recente(pasta: Path) -> Path:
    arquivos = list(pasta.glob("*.ofx"))
    if not arquivos:
        raise FileNotFoundError(f"Nenhum arquivo .ofx encontrado em: {pasta}")
    return max(arquivos, key=lambda p: p.stat().st_mtime)


def montar_caminhos() -> tuple[Path, Path]:
    input_file_env = os.getenv(ENV_INPUT_FILE, "").strip()
    output_file_env = os.getenv(ENV_OUTPUT_FILE, "").strip()

    if input_file_env:
        input_path = Path(input_file_env)
    else:
        input_dir = Path(os.getenv(ENV_INPUT_DIR, INPUT_DIR_DEFAULT))
        input_path = achar_arquivo_mais_recente(input_dir)

    if output_file_env:
        output_path = Path(output_file_env)
    else:
        output_dir = Path(os.getenv(ENV_OUTPUT_DIR, OUTPUT_DIR_DEFAULT))
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / f"{input_path.stem}_tratado.ofx"

    return input_path, output_path


def ler_texto_ofx(path: Path) -> str:
    tentativas = ["utf-8", "latin-1", "cp1252"]

    for enc in tentativas:
        try:
            return path.read_text(encoding=enc)
        except UnicodeDecodeError:
            continue

    return path.read_text(encoding="latin-1", errors="ignore")


def salvar_texto_ofx(path: Path, conteudo: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(conteudo, encoding="utf-8")


# =========================================================
# EXECUÇÃO
# =========================================================

def main() -> None:
    log("=" * 90)
    log("TRATADOR OFX")
    log("=" * 90)

    input_path, output_path = montar_caminhos()

    log(f"Arquivo de entrada : {input_path}")
    log(f"Arquivo de saída   : {output_path}")

    if not input_path.exists():
        raise FileNotFoundError(f"Arquivo de entrada não encontrado: {input_path}")

    log("Lendo OFX...")
    bruto = ler_texto_ofx(input_path)

    log("Tratando descrições...")
    tratado = substituir_tags_ofx(bruto)

    log("Salvando OFX tratado...")
    salvar_texto_ofx(output_path, tratado)

    log("Concluído com sucesso.")
    log("=" * 90)


def encontrar_ofx_mais_recente(pasta_entrada) -> Path:
    """
    Compatibilidade com o selenium_cashtrack.
    Recebe a pasta de entrada e devolve o .ofx mais recente.
    """
    pasta = Path(pasta_entrada)
    if not pasta.exists():
        raise FileNotFoundError(f"Pasta de entrada não encontrada: {pasta}")

    arquivos = list(pasta.glob("*.ofx"))
    if not arquivos:
        raise FileNotFoundError(f"Nenhum arquivo .ofx encontrado em: {pasta}")

    return max(arquivos, key=lambda p: p.stat().st_mtime)


def tratar_arquivo_ofx(caminho_bruto, pasta_saida) -> Path:
    """
    Compatibilidade com o selenium_cashtrack.
    Lê o OFX bruto, trata NAME/MEMO e salva o OFX tratado na pasta de saída.
    """
    input_path = Path(caminho_bruto)
    output_dir = Path(pasta_saida)

    if not input_path.exists():
        raise FileNotFoundError(f"Arquivo OFX não encontrado: {input_path}")

    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{input_path.stem}_tratado.ofx"

    bruto = ler_texto_ofx(input_path)
    tratado = substituir_tags_ofx(bruto)
    salvar_texto_ofx(output_path, tratado)

    return output_path    


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        log("Processo interrompido pelo usuário.")
    except Exception as e:
        log(f"Erro: {type(e).__name__}: {e}")
        raise
