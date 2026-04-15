# selenium_cashtrack.py
# Python 3.10+
#
# Dependências:
#   pip install selenium python-dotenv pyyaml
#
# O que faz:
# - Login no Cashtrack
# - (Opcional) Importa o OFX mais recente da pasta 01_EntradaOFX/ofx
# - Abre /ofxreview
# - Para cada linha (N primeiras):
#     Ações -> "Gasto"
#     Lê "detalhes" (histórico)
#     Aplica regras YAML (when_all) -> seta IDs (tipo_id, categoria_id, fornecedor_id, centro_id, forma_pagamento)
#     Preenche os campos (Virtual Select vscomp) na ORDEM correta: Tipo -> Categoria -> Fornecedor -> Pagamento -> Centro
#     Espera o botão "Salvar" (Livewire wire:click=salvarGasto) habilitar e clica
#
# .env esperado (exemplos):
#   CASH_EMAIL=seuemail
#   CASH_SENHA=suasenha
#   EDGE_DRIVER_PATH=C:\drivers_edge\msedgedriver.exe
#   CASH_RULES_YAML=C:\Users\Usuario\Desktop\PYTHON TRABALHOS\concilia_cashtrack\Regras\regras_auto.yaml
#   CASH_USE_YAML_RULES=true
#   CASH_MAX_LINHAS=20
#   CASH_DO_IMPORT_OFX=true
#   CASH_BANCO=SICOOB WAGNER
#
# Labels (se no seu Cashtrack estiver diferente, ajuste no .env):
#   CASH_LABEL_TIPO=Tipo de gasto
#   CASH_LABEL_CATEGORIA=Categoria
#   CASH_LABEL_FORNECEDOR=Fornecedor
#   CASH_LABEL_FORMA_PGTO=Forma de pagamento
#   CASH_LABEL_CENTRO_CUSTO=Centro de custo
#
# IMPORTANTE (Cashtrack):
# - Categoria depende do Tipo de gasto. Se tentar setar categoria sem setar tipo, dá timeout.
# - Por isso, se houver categoria_id na regra, esta automação EXIGE tipo_id.
#
# ---- Estrutura recomendada do YAML ----
# rules:
#   - id: R005
#     when_all: ["STG", "PECAS"]
#     set:
#       tipo_id: "2"           # fixo/variavel/impostos/pessoal (ID do Cashtrack)
#       categoria_id: "130946"
#       fornecedor_id: "12365"
#       centro_id: "1624"
#       forma_pagamento: "1"   # ex: 1=PIX / 2=BOLETO (ajuste conforme seus IDs)

import os, re, json, traceback
import time
import signal
import re
import sys
from pathlib import Path
from typing import Optional, Dict, List, Any
import datetime
import unicodedata
from typing import Dict
from dotenv import load_dotenv
import yaml  # pip install pyyaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from selenium import webdriver
from selenium.webdriver.edge.service import Service as EdgeService
from selenium.webdriver.edge.options import Options as EdgeOptions
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import StaleElementReferenceException
from selenium.common.exceptions import (
    TimeoutException,
    WebDriverException,
    ElementClickInterceptedException,
    StaleElementReferenceException,
)

from engine_regras.coletor_aprendizado import (
    ColetorAprendizado,
    montar_payload_coleta,
)

from engine_regras.tratador_ofx import (
    encontrar_ofx_mais_recente,
    tratar_arquivo_ofx,
)

# =========================
# PATHS / ENV
# =========================

ENV_PATH = Path(__file__).resolve().parent / ".env"
load_dotenv(ENV_PATH)
APRENDIZADO_DIR = PROJECT_ROOT / "aprendizado"

URL_LOGIN = "https://cashtrack.com.br/login"
LANCA_URL = "https://cashtrack.com.br/lancamento"
OFXREVIEW_URL = "https://cashtrack.com.br/ofxreview"

EMAIL = (os.getenv("CASH_EMAIL") or "").strip()
SENHA = (os.getenv("CASH_SENHA") or "").strip()

EDGE_DRIVER_PATH = os.getenv("EDGE_DRIVER_PATH") or r"C:\drivers_edge\msedgedriver.exe"

DO_IMPORT_OFX = (os.getenv("CASH_DO_IMPORT_OFX") or "true").lower() in ("1", "true", "yes", "y")
KEEP_BROWSER_OPEN = (os.getenv("CASH_KEEP_BROWSER_OPEN") or "true").lower() in ("1","true","yes","y")
BANCO_NOME = os.getenv("CASH_BANCO") or "SICOOB WAGNER"

TIMEOUT = int(os.getenv("CASH_TIMEOUT") or "20")
PAGELOAD_TIMEOUT = int(os.getenv("CASH_PAGELOAD_TIMEOUT") or "60")
MAX_LINHAS = int(os.getenv("CASH_MAX_LINHAS") or "10")

AUTO_PREENCHER_E_SALVAR = (os.getenv("CASH_AUTO_SALVAR") or "true").lower() in ("1", "true", "yes", "y")
PULAR_SE_SALVAR_NAO_HABILITAR = (os.getenv("CASH_PULAR_SE_NAO_HABILITAR") or "true").lower() in ("1", "true", "yes", "y")

RULES_YAML_PATH = (os.getenv("CASH_RULES_YAML") or "").strip()
USE_YAML_RULES = (os.getenv("CASH_USE_YAML_RULES") or "true").lower() in ("1", "true", "yes", "y")

# Export opcional: salva o resultado do match (uma linha por transação) para uso na conversão do OFX
EXPORT_MATCHES_CSV = False
EXPORT_MATCHES_CSV_PATH = "export_matches.csv"


# Mapa opcional: nome extraído do PIX -> fornecedor_id
FORNECEDOR_MAP_XLSX = (os.getenv("CASH_FORNECEDOR_MAP_XLSX") or "").strip()
# Categoria padrão de abastecimento (do seu histórico): 130950
ABAST_CATEGORIA_ID = (os.getenv("CASH_ABAST_CATEGORIA_ID") or "130950").strip()
ABAST_CENTRO_ID = (os.getenv("CASH_ABAST_CENTRO_ID") or "1626").strip()
ABAST_TIPO_ID = (os.getenv("CASH_ABAST_TIPO_ID") or "1").strip()
ABAST_FORMA_PGTO = (os.getenv("CASH_ABAST_FORMA_PGTO") or "1").strip()
ABAST_FORNECEDOR_MOVIDA_CD = os.getenv("CASH_ABAST_FORNECEDOR_MOVIDA_CD_ID", "").strip()
ABAST_FORNECEDOR_STG = os.getenv("CASH_ABAST_FORNECEDOR_STG_ID", "").strip()
ABAST_MATCH_TOKENS = [t.strip().upper() for t in (os.getenv("CASH_ABAST_MATCH_TOKENS") or "ABASTECIMENTO,GALAO").split(',') if t.strip()]
ABAST_ANOTAR_DETALHES = (os.getenv("CASH_ABAST_ANOTAR_DETALHES") or "false").lower() in ("1","true","yes","y")

LABEL_TIPO = os.getenv("CASH_LABEL_TIPO") or "Tipo de gasto"
LABEL_CATEGORIA = os.getenv("CASH_LABEL_CATEGORIA") or "Categoria"
LABEL_FORNECEDOR = os.getenv("CASH_LABEL_FORNECEDOR") or "Fornecedor"
LABEL_FORMA_PGTO = os.getenv("CASH_LABEL_FORMA_PGTO") or "Forma de pagamento"
LABEL_CENTRO_CUSTO = os.getenv("CASH_LABEL_CENTRO_CUSTO") or "Centro de custo"

# Defaults (fallback apenas para texto; para automação robusta use IDs no YAML)
VAL_CATEGORIA = os.getenv("CASH_VAL_CATEGORIA") or ""
VAL_FORNECEDOR = os.getenv("CASH_VAL_FORNECEDOR") or ""
VAL_FORMA_PGTO = os.getenv("CASH_VAL_FORMA_PGTO") or ""
VAL_CENTRO_CUSTO = os.getenv("CASH_VAL_CENTRO_CUSTO") or ""

BTN_SALVAR_LIVEWIRE = (By.CSS_SELECTOR, "button[wire\\:click^='salvarGasto']")

# =========================
# LOG
# =========================

def alpine_select_by_data_value(driver, button_id: str, option_value: str, timeout: int = 12, label: str = ""):
    """
    Dropdown Alpine/Livewire:
    - clica no botão (id fixo)
    - acha opção pelo data-value
    - clica e espera aplicar
    """
    btn_xpath = f"//*[@id='{button_id}']"
    opt_xpath = f"//*[@data-value='{option_value}']"

    # 1) abre dropdown
    btn = WebDriverWait(driver, timeout).until(EC.element_to_be_clickable((By.XPATH, btn_xpath)))
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", btn)
    time.sleep(0.15)
    try:
        btn.click()
    except Exception:
        driver.execute_script("arguments[0].click();", btn)

    # 2) espera opção aparecer
    opt = WebDriverWait(driver, timeout).until(EC.presence_of_element_located((By.XPATH, opt_xpath)))
    WebDriverWait(driver, timeout).until(lambda d: opt.is_displayed())

    # 3) clica na opção
    try:
        opt.click()
    except Exception:
        driver.execute_script("arguments[0].click();", opt)

    # 4) dá tempo do Alpine/Livewire atualizar o texto selecionado e re-render
    time.sleep(0.25)

    if label:
        print(f"✅ {label} selecionado: {option_value}")

    return True

def clicar_salvar_livewire(driver, timeout: int = 25, valores: Optional[Dict[str, str]] = None) -> bool:
    try:
        btn = wait_btn_salvar_habilitar(driver, timeout=timeout)
    except Exception:
        sync = sync_gasto_livewire_state(driver, valores=valores)
        log(f"⚠️ Salvar desabilitado; após sync Livewire: {sync}")
        try:
            time.sleep(0.5)
            btn = wait_btn_salvar_habilitar(driver, timeout=min(8, timeout))
        except Exception as e2:
            log(f"❌ Salvar NÃO habilitou: {type(e2).__name__} | {e2}")
            return False

    for t in range(1, 4):
        try:
            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", btn)
            driver.execute_script("arguments[0].click();", btn)
            break
        except (StaleElementReferenceException, ElementClickInterceptedException) as e:
            log(f"⚠️ Clique Salvar falhou {t}/3: {type(e).__name__} | {e}")
            time.sleep(0.5)
            try:
                btn = wait_btn_salvar_habilitar(driver, timeout=timeout)
            except Exception:
                pass

    try:
        WebDriverWait(driver, 10).until(EC.staleness_of(btn))
        log("✅ Salvar (re-render detectado).")
    except Exception:
        log("✅ Salvar clicado.")
    time.sleep(0.4)
    return True

def log(msg: str) -> None:
    print(msg, flush=True)

 
def _safe_filename(s: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9._-]+", "_", str(s))
    return s[:140]

def dump_diag(driver, tag: str, context: dict, out_dir="diagnostics"):
    os.makedirs(out_dir, exist_ok=True)
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    tag = _safe_filename(tag)
    base = os.path.join(out_dir, f"{ts}__{tag}")

    # context
    payload = {
        "ts": ts,
        "tag": tag,
        "url": getattr(driver, "current_url", None),
        "title": getattr(driver, "title", None),
        "context": context,
    }
    with open(base + "__context.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    # screenshot
    try:
        driver.save_screenshot(base + "__screen.png")
    except Exception as e:
        with open(base + "__screenshot_error.txt", "w", encoding="utf-8") as f:
            f.write(str(e))

    # page html
    try:
        with open(base + "__page.html", "w", encoding="utf-8") as f:
            f.write(driver.page_source)
    except Exception as e:
        with open(base + "__page_error.txt", "w", encoding="utf-8") as f:
            f.write(str(e))

    # row html (opcional)
    row_xpath = context.get("row_xpath")
    if row_xpath:
        try:
            rows = driver.find_elements(By.XPATH, row_xpath)
            if rows:
                with open(base + "__row.html", "w", encoding="utf-8") as f:
                    f.write(rows[0].get_attribute("outerHTML"))
            else:
                with open(base + "__row_not_found.txt", "w", encoding="utf-8") as f:
                    f.write(row_xpath)
        except Exception as e:
            with open(base + "__row_error.txt", "w", encoding="utf-8") as f:
                f.write(str(e))

    # erro / stack (opcional)
    err = context.get("exception")
    if err:
        with open(base + "__error.txt", "w", encoding="utf-8") as f:
            f.write("".join(traceback.format_exception(type(err), err, err.__traceback__)))

    return base    

# =========================
# SIGNAL
# =========================

_SIGINT_HIT = {"hit": False, "when": None}

def _sigint_handler(signum, frame):
    _SIGINT_HIT["hit"] = True
    _SIGINT_HIT["when"] = time.strftime("%H:%M:%S")
    print(f"🚨 SIGINT recebido às {_SIGINT_HIT['when']} (Ctrl+C).", flush=True)

def install_sigint_debug():
    signal.signal(signal.SIGINT, _sigint_handler)

# =========================
# DRIVER
# =========================

def start_driver_edge() -> webdriver.Edge:
    log("🌐 Criando Edge driver (driver local)...")
    if not os.path.exists(EDGE_DRIVER_PATH):
        raise FileNotFoundError(f"msedgedriver.exe não encontrado em: {EDGE_DRIVER_PATH}")

    options = EdgeOptions()
    options.add_argument("--start-maximized")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-extensions")
    options.add_argument("--disable-background-networking")
    options.set_capability("browserName", "MicrosoftEdge")

    service = EdgeService(executable_path=EDGE_DRIVER_PATH)
    driver = webdriver.Edge(service=service, options=options)

    driver.set_page_load_timeout(PAGELOAD_TIMEOUT)
    driver.set_script_timeout(30)
    driver.implicitly_wait(0)

    log("✅ Edge driver iniciado com sucesso!")
    return driver

# =========================
# HELPERS
# =========================

FORNECEDOR_MAP: Dict[str, str] = {}

def _norm_txt(s: str) -> str:
    import unicodedata, re
    if s is None:
        return ""
    s = str(s).strip().upper()
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = re.sub(r"\s+", " ", s)
    return s

_DOC_PAT = re.compile(r"(\d{2,3}[.\s]?\d{3}[.\s]?\d{3}[/-]?\d{2,4}|\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}|\*{2,}\.?\d{2,3}\.?\d{3}\.?\d{3}[- ]\*{2,})")


def normalizar_texto(s: str) -> str:
    if not s:
        return ""
    s = s.upper().strip()
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))  # remove acentos
    s = " ".join(s.split())  # remove espaços duplicados
    return s


def extrair_nome_pix(detalhes: str) -> str:
    """
    Tenta extrair o 'nome' que aparece no texto do OFX/linha, depois do documento,
    nos padrões comuns do Cashtrack/OFX:
      - '... PAGAMENTO PIX <doc> NOME - PIX'
      - '... PAGAMENTO PIX ***.123.456-** NOME - PIX'
    Retorna string normalizada (MAIÚSCULA).
    """
    d = _norm_txt(detalhes)
    if "PAGAMENTO PIX" in d:
        part = d.split("PAGAMENTO PIX", 1)[1].strip()
    else:
        # fallback: tenta após 'PIX ' (última ocorrência)
        idx = d.rfind("PIX")
        part = d[idx+3:].strip() if idx >= 0 else d

    # remove docs/códigos no início
    part = re.sub(r"^[0-9.\-\/ ]{5,}\s+", "", part).strip()
    part = re.sub(r"^\*+[\d.\-\/ ]+\*+\s+", "", part).strip()
    part = _DOC_PAT.sub("", part, count=1).strip()

    # corta antes de "- PIX" ou "-"
    part = re.split(r"\s+-\s+PIX|\s+-\s+|\s+PIX$", part)[0].strip()

    # limpa chars
    part = re.sub(r"[^A-Z0-9 ]+", " ", part)
    part = re.sub(r"\s+", " ", part).strip()

    # remove tokens lixo
    if part in ("PIX", "PAGAMENTO", "PAGTO"):
        return ""
    if len(part) < 3:
        return ""
    return part[:60]


def extrair_descricao_usuario_para_detalhes(detalhes: str) -> str:
    """
    Extrai somente a descrição digitada pelo usuário no pagamento PIX,
    removendo o prefixo do banco, CPF/CNPJ e o sufixo '- PIX'.

    Exemplos:
      'PIX EMITIDO ... ***.025.653-** ROSE SEMANAL - PIX' -> 'ROSE SEMANAL'
      'PIX EMITIDO ... 10.861.044 0001-60 CASA DO PINTOR - PIX' -> 'CASA DO PINTOR'

    Se não houver descrição útil após o documento, devolve vazio para
    deixar o preenchimento manual.
    """
    bruto = (detalhes or "").strip()
    if not bruto:
        return ""

    s = normalizar_texto(bruto)

    if "PIX EMITIDO" not in s or "PAGAMENTO PIX" not in s:
        return ""

    part = s.split("PAGAMENTO PIX", 1)[1].strip()
    part = re.sub(r"\s*-\s*PIX\s*$", "", part, flags=re.IGNORECASE).strip()

    # remove documento mascarado ou numérico do início
    patterns = [
        r"^\*{3}\.\d{3}\.\d{3}-\*{2}\s+",
        r"^\d{2}\.\d{3}\.\d{3}\s+\d{4}-\d{2}\s+",
        r"^\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}\s+",
        r"^\d{2,3}\.\d{3}\.\d{3}-\d{2}\s+",
    ]
    original_part = part
    for pat in patterns:
        novo = re.sub(pat, "", part).strip()
        if novo != part:
            part = novo
            break

    # fallback usando o mesmo extrator do nome PIX
    if part == original_part:
        part = extrair_nome_pix(bruto)

    part = re.sub(r"\s*-\s*PIX\s*$", "", part, flags=re.IGNORECASE).strip()
    part = re.sub(r"\s+", " ", part).strip()

    # se não sobrou descrição útil, deixa manual
    if not part:
        return ""
    if _DOC_PAT.fullmatch(part):
        return ""
    if len(part) < 3:
        return ""

    return part[:120]


def preencher_detalhes_exatos(driver, texto: str) -> bool:
    """Substitui o campo detalhes pelo texto limpo do usuário."""
    texto = (texto or "").strip()
    if not texto:
        return False
    try:
        ta = WebDriverWait(driver, 8).until(
            EC.visibility_of_element_located((By.ID, "detalhes"))
        )
        driver.execute_script(
            "arguments[0].value = arguments[1]; arguments[0].dispatchEvent(new Event('input', {bubbles:true}));",
            ta,
            texto,
        )
        return True
    except Exception:
        return False

def carregar_mapa_fornecedor() -> None:
    """
    Carrega um XLSX (duas colunas) com:
      - nome_extraido_pix
      - fornecedor_id_mode
    Gerado a partir do seu histórico.
    """
    global FORNECEDOR_MAP
    if not FORNECEDOR_MAP_XLSX:
        return
    try:
        import pandas as pd
        df = pd.read_excel(FORNECEDOR_MAP_XLSX)
        cols = [c.strip().lower() for c in df.columns]
        df.columns = cols
        if "nome_extraido_pix" not in cols or "fornecedor_id_mode" not in cols:
            log("⚠️ Mapa XLSX não tem colunas esperadas: nome_extraido_pix, fornecedor_id_mode")
            return
        m = {}
        for _, r in df.iterrows():
            k = _norm_txt(r["nome_extraido_pix"])
            v = str(r["fornecedor_id_mode"]).replace(".0","").strip()
            if k and v:
                m[k] = v
        FORNECEDOR_MAP = m
        log(f"✅ Mapa fornecedor PIX carregado: {len(FORNECEDOR_MAP)} entradas")
    except Exception as e:
        log(f"⚠️ Falha ao carregar mapa fornecedor PIX: {type(e).__name__} | {e}")

def infer_fornecedor_id_por_pix(detalhes: str) -> str:
    """
    Usa o mapa histórico para converter o nome extraído do PIX em fornecedor_id.
    """
    if not FORNECEDOR_MAP:
        return ""
    nome = extrair_nome_pix(detalhes)
    if not nome:
        return ""
    return FORNECEDOR_MAP.get(_norm_txt(nome), "")

def anotar_detalhes(driver, texto: str) -> None:
    """
    Acrescenta observação no campo 'detalhes' para auditoria (sem apagar o original).
    """
    if not texto:
        return
    try:
        ta = driver.find_element(By.ID, "detalhes")
        atual = (ta.get_attribute("value") or "").strip()
        if texto in atual:
            return
        novo = (atual + " | " + texto).strip() if atual else texto
        driver.execute_script("arguments[0].value = arguments[1]; arguments[0].dispatchEvent(new Event('input', {bubbles:true}));", ta, novo)
    except Exception:
        pass

def wait_ready(driver, timeout: int = 30) -> None:
    WebDriverWait(driver, timeout).until(
        lambda d: d.execute_script("return document.readyState") in ("interactive", "complete")
    )

def safe_click(driver, el, pause: float = 0.10) -> None:
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", el)
    try:
        ActionChains(driver).move_to_element(el).pause(pause).click(el).perform()
        return
    except (ElementClickInterceptedException, StaleElementReferenceException):
        pass
    try:
        el.click()
        return
    except Exception:
        driver.execute_script("arguments[0].click();", el)

def close_overlays(driver) -> None:
    xpaths = [
        "//button[contains(.,'Aceitar')]",
        "//button[contains(.,'Entendi')]",
        "//button[contains(.,'OK')]",
        "//button[contains(.,'Fechar')]",
        "//*[@role='dialog']//button[normalize-space()='×' or normalize-space()='x' or normalize-space()='X']",
        "//*[@role='dialog']//*[@aria-label='Close' or @aria-label='Fechar']",
    ]
    for xp in xpaths:
        try:
            el = WebDriverWait(driver, 1).until(EC.element_to_be_clickable((By.XPATH, xp)))
            driver.execute_script("arguments[0].click();", el)
            time.sleep(0.15)
        except Exception:
            pass

def accept_cookies(driver, timeout: int = 3) -> None:
    try:
        btn = WebDriverWait(driver, timeout).until(
            EC.element_to_be_clickable((By.XPATH, "//button[contains(., 'Aceitar')]"))
        )
        safe_click(driver, btn)
        log("✅ Cookies aceitos")
    except Exception:
        pass

def get_current_url_safe(driver) -> Optional[str]:
    try:
        return driver.current_url
    except WebDriverException:
        return None
    

def get_visible_txids(driver):
    """Retorna lista de txids visíveis na tabela /ofxreview, na ordem."""
    rows = driver.find_elements(By.XPATH, "//tr[@*[name()='wire:key'] and starts-with(@*[name()='wire:key'],'row-')]")
    txids = []
    for r in rows:
        k = r.get_attribute("wire:key") or r.get_attribute("wire:key".replace(":", "\\:"))
        # às vezes o selenium pega pelo get_attribute normal; se não, tenta via JS
        if not k:
            try:
                k = driver.execute_script("return arguments[0].getAttribute('wire:key')", r)
            except Exception:
                k = None
        if not k:
            continue
        m = re.search(r"row-(\d+)", k)
        if m:
            txids.append(int(m.group(1)))
    return txids

def scroll_row_into_view(driver, txid: int):
    row_xpath = f"//tr[@*[name()='wire:key']='row-{txid}']"
    row = WebDriverWait(driver, 8).until(EC.presence_of_element_located((By.XPATH, row_xpath)))
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", row)
    return row

def get_row_details_text(driver, txid: int):
    """
    Ajuste o xpath se necessário.
    Pega o texto da coluna 'Detalhes' da linha.
    """
    row_xpath = f"//tr[@*[name()='wire:key']='row-{txid}']"
    # tenta pegar a primeira célula de texto (detalhes) – ajuste se sua tabela mudar
    el = WebDriverWait(driver, 6).until(
        EC.presence_of_element_located((By.XPATH, row_xpath + "//td[2]"))
    )
    return (el.text or "").strip()

def has_gasto_action(driver, txid: int):
    """Checa se existe botão/ação 'Gasto' para esse txid."""
    action_value = f"openTransaction({txid}, 'gasto')"
    xpath = f"//*[@*[name()='wire:click']=\"{action_value}\"]"
    els = driver.find_elements(By.XPATH, xpath)
    return any(e.is_displayed() for e in els) if els else False


def limpar_descricao_pix(texto: str) -> str:
    """
    Limpa a descrição PIX sem mexer na lógica principal do fluxo.
    Prioriza a extração do texto digitado pelo usuário; se não encontrar,
    aplica apenas uma limpeza conservadora.
    """
    texto = (texto or "").strip()
    if not texto:
        return ""

    extraido = extrair_descricao_usuario_para_detalhes(texto)
    if extraido:
        return extraido

    texto = re.sub(r'^PIX EMITIDO.*?PAGAMENTO PIX\s*', '', texto, flags=re.IGNORECASE)
    texto = re.sub(r'^\*{3}\.\d{3}\.\d{3}-\*{2}\s*', '', texto)
    texto = re.sub(r'^\d{2}\.\d{3}\.\d{3}[ /]?\d{4}-\d{2}\s*', '', texto)
    texto = re.sub(r'^\d{2,3}\.\d{3}\.\d{3}-\d{2}\s*', '', texto)
    texto = re.sub(r"\s*-\s*PIX\s*$", "", texto, flags=re.IGNORECASE)
    texto = re.sub(r"\s+", " ", texto).strip()
    return texto


# =========================
# Dropdown: Ações -> openTransaction(txid,'gasto')
# =========================

def open_transaction_dropdown_action(driver, txid: int, tipo: str, timeout: int = 12):
    """
    Abre o menu de ações da linha e seleciona a ação correta,
    esperando o menu realmente abrir antes de clicar.

    Suporta variações de tipo:
      - gasto <-> movimentacao
      - receita
      - transferencia
    """
    row_xpath = f"//tr[@*[name()='wire:key']='row-{txid}']"
    btn_xpath = row_xpath + "//td[@id='acao']//button[@type='button' and contains(@class,'inline-flex')]"

    # aceita alias para não quebrar quando o sistema trocar o nome interno
    aliases_map = {
        "gasto": ["gasto", "movimentacao"],
        "movimentacao": ["movimentacao", "gasto"],
        "receita": ["receita"],
        "transferencia": ["transferencia"],
    }
    tipos_candidatos = aliases_map.get(tipo, [tipo])

    last_err = None

    for attempt in range(1, 4):
        try:
            # 1) relocaliza a row a cada tentativa
            row = WebDriverWait(driver, timeout).until(
                EC.presence_of_element_located((By.XPATH, row_xpath))
            )
            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", row)
            time.sleep(0.20)

            # 2) fecha menu anterior
            try:
                driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ESCAPE)
            except Exception:
                pass
            time.sleep(0.10)

            # 3) botão da setinha
            btn = WebDriverWait(driver, timeout).until(
                EC.element_to_be_clickable((By.XPATH, btn_xpath))
            )

            try:
                btn.click()
            except Exception:
                driver.execute_script("arguments[0].click();", btn)

            # 4) espera o menu da própria linha abrir
            menu = WebDriverWait(driver, timeout).until(
                lambda d: _find_visible_action_menu_for_row(d, txid)
            )

            # 5) tenta achar a ação correta dentro do menu aberto
            action_btn = _find_action_button_in_menu(menu, txid, tipos_candidatos)

            if action_btn is None:
                disponiveis = _list_menu_actions(menu)
                raise TimeoutException(
                    f"Ação não encontrada para txid={txid} tipo={tipo}. Disponíveis: {disponiveis}"
                )
            # fallback: se não abriu, chama direto via Livewire
            try:
                driver.execute_script(f"""
                    Livewire.all().forEach(component => {{
                        try {{
                            component.call('openTransaction', {txid}, '{tipo}');
                        }} catch(e) {{}}
                    }});
                """)
                time.sleep(1.0)
            except Exception:
                pass
            
        except Exception as e:
            last_err = e
            print(f"⚠️ Tentativa {attempt}/3 falhou em open_transaction_dropdown_action: {type(e).__name__} | {e}", flush=True)
            time.sleep(0.40)

    raise last_err if last_err else TimeoutException(
        f"Falha ao abrir ação '{tipo}' para txid={txid}"
    )


def _find_visible_action_menu_for_row(driver, txid: int):
    """
    Procura o menu visível da própria linha.
    Estrutura observada:
      td#acao -> div.inline-block.text-left -> button(seta) + div(menu)
    """
    candidates = driver.find_elements(
        By.XPATH,
        f"//tr[@*[name()='wire:key']='row-{txid}']//td[@id='acao']//div[contains(@class,'inline-block')]//div[@role='menu' or contains(@class,'shadow-lg')]"
    )

    for el in candidates:
        try:
            if el.is_displayed():
                return el
        except Exception:
            pass

    # fallback: menu visível dentro da célula de ação da linha
    candidates = driver.find_elements(
        By.XPATH,
        f"//tr[@*[name()='wire:key']='row-{txid}']//td[@id='acao']//*[self::div or self::section][@role='menu' or contains(@class,'shadow-lg')]"
    )
    for el in candidates:
        try:
            if el.is_displayed():
                return el
        except Exception:
            pass

    return False


def _find_action_button_in_menu(menu, txid: int, tipos_candidatos: list[str]):
    """
    Acha o botão certo dentro do menu aberto.
    Usa @*[name()='wire:click'] para evitar erro de namespace no XPath.
    """
    for tipo in tipos_candidatos:
        xpath = (
            f".//*[@role='menuitem' and "
            f"contains(@*[name()='wire:click'], \"openTransaction({txid}, '{tipo}')\")]"
        )

        els = menu.find_elements(By.XPATH, xpath)
        for el in els:
            try:
                if el.is_displayed():
                    return el
            except Exception:
                pass

    return None


def _list_menu_actions(menu):
    """
    Retorna lista para debug:
    texto + wire:click disponível no menu.
    """
    out = []
    try:
        items = menu.find_elements(By.XPATH, ".//*[@role='menuitem']")
        for it in items:
            try:
                txt = (it.text or "").strip()
                wc = (it.get_attribute("wire:click") or "").strip()
                out.append({"texto": txt, "wire:click": wc})
            except Exception:
                pass
    except Exception:
        pass
    return out


# =========================
# YAML RULES
# =========================

def normalize_text(s: str) -> str:
    import unicodedata
    import re

    if s is None:
        return ""
    s = str(s).strip().upper()

    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))

    s = re.sub(r"\s+", " ", s)
    return s


def load_yaml_rules(path: str) -> List[Dict[str, Any]]:
    if not os.path.exists(path):
        log(f"⚠️ YAML não encontrado em: {path}")
        return []

    try:
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        rules = data.get("rules") or []
        normalized: List[Dict[str, Any]] = []

        for i, r in enumerate(rules, start=1):
            if not isinstance(r, dict):
                continue
            nr = dict(r)
            nr.setdefault("id", f"R{i:03d}")

            wa = nr.get("when_all") or []
            wa = [str(t).strip() for t in wa if str(t).strip()]
            nr["when_all"] = wa

            setv = nr.get("set") or {}
            nset: Dict[str, str] = {}
            if isinstance(setv, dict):
                for k, v in setv.items():
                    if v is None:
                        continue
                    s = str(v).strip()
                    if s.endswith(".0"):
                        s = s[:-2]
                    nset[str(k)] = s
            nr["set"] = nset

            normalized.append(nr)

        def _stats_n(rule: Dict[str, Any]) -> float:
            st = rule.get("stats") or {}
            try:
                return float(st.get("n", 0))
            except Exception:
                return 0.0

        normalized.sort(key=lambda r: (len(r.get("when_all") or []), _stats_n(r)), reverse=True)
        log(f"📘 YAML carregado: {len(normalized)} regras (ordenadas por especificidade).")
        return normalized

    except Exception as e:
        log(f"❌ Falha ao ler YAML: {e}")
        return []


def match_rule(detalhes: str, rules: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    if not detalhes or not rules:
        return None

    nd = normalize_text(detalhes)
    best = None
    best_score = -1

    for r in rules:
        tokens = r.get("when_all") or []
        if not tokens:
            continue

        ok = True
        for t in tokens:
            nt = normalize_text(str(t))
            if nt and nt not in nd:
                ok = False
                break
        if not ok:
            continue

        score = len(tokens)
        st = r.get("stats") or {}
        try:
            score = score * 100000 + int(float(st.get("n", 0)))
        except Exception:
            score = score * 100000

        if score > best_score:
            best = r
            best_score = score

    return best

# =========================
# LOGIN
# =========================

def do_login(driver) -> None:
    if not EMAIL or not SENHA:
        raise RuntimeError("CASH_EMAIL ou CASH_SENHA não carregou do .env")

    log("🔐 Abrindo login...")
    driver.get(URL_LOGIN)
    wait_ready(driver, timeout=PAGELOAD_TIMEOUT)
    accept_cookies(driver)

    email_input = WebDriverWait(driver, TIMEOUT).until(
        EC.element_to_be_clickable((By.CSS_SELECTOR, "input[type='email']"))
    )
    senha_input = WebDriverWait(driver, TIMEOUT).until(
        EC.element_to_be_clickable((By.CSS_SELECTOR, "input[type='password']"))
    )

    email_input.clear()
    email_input.send_keys(EMAIL)
    senha_input.clear()
    senha_input.send_keys(SENHA)

    entrar_btn = WebDriverWait(driver, TIMEOUT).until(
        EC.element_to_be_clickable((By.CSS_SELECTOR, "button[type='submit']"))
    )
    driver.execute_script("arguments[0].click();", entrar_btn)
    log("✅ Cliquei em Entrar")

    WebDriverWait(driver, 60).until(
        EC.any_of(
            EC.url_contains("dashboard"),
            EC.url_contains("/lancamento"),
            EC.url_contains("/ofxreview"),
            EC.presence_of_element_located((By.XPATH, "//*[contains(.,'Lançamentos') or contains(.,'Lancamentos')]")),
        )
    )
    log(f"✅ Pós-login. URL: {get_current_url_safe(driver)}")

# =========================
# IMPORT OFX (opcional)
# =========================

def find_latest_ofx() -> str:
    """
    Agora não devolve mais o OFX bruto.
    Localiza o OFX bruto mais recente, gera o tratado e devolve o caminho do tratado.
    """
    pasta_entrada = PROJECT_ROOT / "01_EntradaOFX" / "ofx"
    pasta_saida = PROJECT_ROOT / "01_EntradaOFX" / "ofx_tratado"

    caminho_bruto = encontrar_ofx_mais_recente(pasta_entrada)
    log(f"📂 OFX bruto encontrado: {caminho_bruto}")

    caminho_tratado = tratar_arquivo_ofx(caminho_bruto, pasta_saida)
    log(f"📂 OFX tratado que será importado: {caminho_tratado}")

    return str(caminho_tratado)


def abrir_importar(driver, timeout: int = 30) -> None:
    log("📂 Abrindo Importar...")
    for by, sel in [
        (By.XPATH, "//button[contains(., 'Importar')]"),
        (By.XPATH, "//a[contains(., 'Importar')]"),
        (By.XPATH, "//*[self::button or self::a][contains(normalize-space(.), 'Importar')]"),
    ]:
        try:
            el = WebDriverWait(driver, 5).until(EC.element_to_be_clickable((by, sel)))
            safe_click(driver, el)
            break
        except Exception:
            pass

    WebDriverWait(driver, timeout).until(
        EC.presence_of_element_located((By.XPATH, "//button[contains(normalize-space(.), 'Novo OFX')]"))
    )
    log("✅ Importar pronto (Novo OFX visível)")


def abrir_modal_novo_ofx(driver, timeout: int = 30) -> None:
    for _ in range(3):
        btn = WebDriverWait(driver, timeout).until(
            EC.presence_of_element_located((By.XPATH, "//button[contains(normalize-space(.), 'Novo OFX')]"))
        )
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", btn)
        driver.execute_script("arguments[0].click();", btn)
        try:
            WebDriverWait(driver, 8).until(
                EC.presence_of_element_located((By.ID, "selectBanco"))
            )
            log("✅ Modal Novo OFX abriu")
            return
        except Exception:
            try:
                driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ESCAPE)
            except Exception:
                pass
            time.sleep(0.6)

    raise TimeoutException("Não consegui abrir modal Novo OFX")


def selecionar_banco(driver, banco_nome: str, timeout: int = 20) -> None:
    log(f"🏦 Selecionando banco: {banco_nome}")
    gatilho = WebDriverWait(driver, timeout).until(EC.presence_of_element_located((By.ID, "selectBanco")))
    driver.execute_script("arguments[0].click();", gatilho)
    WebDriverWait(driver, timeout).until(
        EC.visibility_of_element_located((By.XPATH, "//ul[@role='listbox' and not(contains(@style,'display: none'))]"))
    )
    opcao = WebDriverWait(driver, timeout).until(
        EC.presence_of_element_located((By.XPATH, f"//ul[@role='listbox']//li[@role='option'][.//span[normalize-space()='{banco_nome}']]"))
    )
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", opcao)
    driver.execute_script("arguments[0].click();", opcao)
    log("✅ Banco selecionado")

def anexar_ofx(driver, caminho_arquivo: str, timeout: int = 20) -> None:
    input_file = WebDriverWait(driver, timeout).until(
        EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='file']"))
    )
    input_file.send_keys(caminho_arquivo)
    log("✅ OFX anexado")

def importar_ofx(driver, banco_nome: str, caminho_ofx: str) -> None:
    driver.get(LANCA_URL)
    wait_ready(driver, timeout=PAGELOAD_TIMEOUT)
    abrir_importar(driver)
    abrir_modal_novo_ofx(driver)
    selecionar_banco(driver, banco_nome)
    anexar_ofx(driver, caminho_ofx)

    log("💾 Clicando Salvar do modal...")
    btn_salvar = WebDriverWait(driver, 20).until(
        EC.element_to_be_clickable((By.XPATH, "//button[contains(., 'Salvar')]"))
    )
    driver.execute_script("arguments[0].click();", btn_salvar)

    time.sleep(2)
    driver.get(OFXREVIEW_URL)
    WebDriverWait(driver, 60).until(EC.presence_of_element_located((By.CSS_SELECTOR, "tbody tr")))
    log("✅ /ofxreview carregado")

# =========================
# Row utils
# =========================

def limpar_descricao_pix(texto: str) -> str:
    """
    Limpa a descrição PIX sem mexer na lógica principal do fluxo.
    Prioriza a extração do texto digitado pelo usuário; se não encontrar,
    aplica apenas uma limpeza conservadora.
    """
    texto = (texto or "").strip()
    if not texto:
        return ""

    extraido = extrair_descricao_usuario_para_detalhes(texto)
    if extraido:
        return extraido

    texto = re.sub(r'^PIX EMITIDO.*?PAGAMENTO PIX\s*', '', texto, flags=re.IGNORECASE)
    texto = re.sub(r'^\*{3}\.\d{3}\.\d{3}-\*{2}\s*', '', texto)
    texto = re.sub(r'^\d{2}\.\d{3}\.\d{3}[ /]?\d{4}-\d{2}\s*', '', texto)
    texto = re.sub(r'^\d{2,3}\.\d{3}\.\d{3}-\d{2}\s*', '', texto)
    texto = re.sub(r"\s*-\s*PIX\s*$", "", texto, flags=re.IGNORECASE)
    texto = re.sub(r"\s+", " ", texto).strip()
    return texto


def extract_row_data(row) -> Dict[str, str]:
    tds = row.find_elements(By.CSS_SELECTOR, "td")

    def safe_text(i: int) -> str:
        try:
            return (tds[i].get_attribute("title") or tds[i].text or "").strip()
        except Exception:
            return ""

    descricao_raw = safe_text(1)
    descricao_limpa = limpar_descricao_pix(descricao_raw)

    return {
        "descricao_raw": descricao_raw,
        "descricao": descricao_limpa,
        "valor": safe_text(2),
        "data": safe_text(3),
        "conta": safe_text(4),
    }

def preencher_detalhes_limpo(driver, texto: str, timeout: int = 10):
    campo = WebDriverWait(driver, timeout).until(
        EC.presence_of_element_located((By.ID, "detalhes"))
    )

    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", campo)
    driver.execute_script("arguments[0].value = '';", campo)
    campo.clear()
    campo.send_keys(texto)

    driver.execute_script("""
        arguments[0].dispatchEvent(new Event('input', { bubbles: true }));
        arguments[0].dispatchEvent(new Event('change', { bubbles: true }));
        arguments[0].dispatchEvent(new Event('blur', { bubbles: true }));
    """, campo)


def get_txid_from_row(row) -> int:
    wk = row.get_attribute("wire:key") or ""
    m = re.search(r"row-(\d+)", wk)
    if not m:
        raise RuntimeError(f"wire:key não encontrado na row: {wk}")
    return int(m.group(1))


def row_tem_acao_gasto(driver, txid: int) -> bool:
    """
    Se a linha NÃO tiver o botão openTransaction(txid,'gasto'), é quase certo que é receita
    (ou um tipo diferente). Assim a gente pula antes de tentar abrir modal.
    """
    row_xpath = f"//tr[@*[name()='wire:key']='row-{txid}']"
    action_value = f"openTransaction({txid}, 'gasto')"
    btn_xpath = row_xpath + f"//button[@*[name()='wire:click']=\"{action_value}\"]"
    try:
        els = driver.find_elements(By.XPATH, btn_xpath)
        return len(els) > 0
    except Exception:
        return False
    

# =========================
# Form wait
# =========================

def wait_formulario_detalhes(driver, timeout: int = 30):
    """
    Espera o formulário da movimentação abrir.
    Não depende só do #detalhes.
    """
    def _achar_form(d):
        candidatos = [
            (By.ID, "detalhes"),
            (By.XPATH, "//textarea[@id='detalhes' or @name='detalhes']"),
            (By.XPATH, "//input[@id='detalhes' or @name='detalhes']"),
            (By.XPATH, "//*[self::textarea or self::input][contains(@wire:model,'detalhes')]"),
            (By.XPATH, "//button[@wire:click and contains(@wire:click,'salvarGasto')]"),
            (By.XPATH, "//label[contains(normalize-space(.), 'Tipo')]/following::*[1]"),
        ]

        for by, sel in candidatos:
            try:
                els = d.find_elements(by, sel)
                for el in els:
                    try:
                        if el.is_displayed():
                            return el
                    except Exception:
                        pass
            except Exception:
                pass
        return False

    return WebDriverWait(driver, timeout).until(_achar_form)


def perf_now() -> float:
    return time.perf_counter()

def perf_elapsed(start: float) -> float:
    return time.perf_counter() - start

def perf_log(label: str, start: float, bucket: Optional[Dict[str, float]] = None, key: Optional[str] = None) -> float:
    sec = perf_elapsed(start)
    log(f"⏱️ {label}: {sec:.2f}s")
    if bucket is not None and key:
        bucket[key] = sec
    return sec

def _norm_money(s: str) -> str:
    if not s:
        return ""
    s = str(s).strip()
    s = s.replace("R$", "").replace("\u00a0", " ").strip()
    s = s.replace(".", "").replace(",", ".")
    s = s.replace(" ", "")
    return s

_STOP_CONTEXT = {
    "PIX", "EMITIDO", "RECEBIDO", "OUTRA", "MESMA", "IF", "PAGAMENTO", "RECEBIMENTO",
    "TRANSFERENCIA", "TRANSF", "CONTA", "CONTAS", "BANCO", "OUTRO", "OUTRAIF", "PESSOA",
    "PAGTO", "TED", "DOC", "CHAVE", "CPF", "CNPJ", "LTDA", "S", "A"
}

_STOP_CONTEXT_GENERIC = {
    "PRODUCAO", "PREPARADOR", "PINTOR", "LANTERNAGEM", "LANTERNEIRO", "EMPAPELADOR",
    "MECANICO", "LAVA", "JATO", "ADM", "NOTE", "CARRO", "CARROS", "ABASTECIMENTO",
    "ABAST", "SERV", "EXTRA", "MESADA", "COMPRA", "CARTAO", "CONTROLE", "OFICINA"
}

WRAPPER_LABEL_KEYS = {
    "categoria": [LABEL_CATEGORIA, "Categoria"],
    "fornecedor": [LABEL_FORNECEDOR, "Fornecedor"],
    "forma_pgto": [LABEL_FORMA_PGTO, "Forma de pagamento", "Forma Pgto"],
    "centro": [LABEL_CENTRO_CUSTO, "Centro de custo", "Centro"],
}
WRAPPER_INDEX_CACHE: Dict[str, int] = {}

def extrair_tokens_fortes_contexto(texto: str) -> List[str]:
    toks = re.findall(r"[A-Z0-9]+", normalizar_texto(texto))
    fortes: List[str] = []
    has_alpha = any(any(ch.isalpha() for ch in t) for t in toks)

    for t in toks:
        if t in _STOP_CONTEXT:
            continue
        if t.isdigit():
            if has_alpha:
                # Quando a descrição já possui texto forte, ignorar números curtos/data
                continue
            if len(t) >= 5:
                fortes.append(t)
        else:
            if t in _STOP_CONTEXT_GENERIC:
                continue
            if len(t) >= 4:
                fortes.append(t)

    return fortes[:8]

def _tokens_distintivos_contexto(texto: str) -> List[str]:
    toks = re.findall(r"[A-Z0-9]+", normalizar_texto(texto))
    out: List[str] = []
    for t in toks:
        if t in _STOP_CONTEXT or t in _STOP_CONTEXT_GENERIC:
            continue
        if t.isdigit():
            continue
        if len(t) >= 4:
            out.append(t)
    return out[:6]

def contexto_form_confere(desc_tabela: str, detalhes_form: str) -> bool:
    dt = normalizar_texto(desc_tabela)
    df = normalizar_texto(detalhes_form)
    if not dt or not df:
        return False
    if dt in df:
        return True

    distintivos = _tokens_distintivos_contexto(desc_tabela)
    if distintivos:
        hits_dist = [t for t in distintivos if t in df]
        # Exige pelo menos um token distintivo (nome, fornecedor, marca)
        return len(hits_dist) >= 1

    fortes = extrair_tokens_fortes_contexto(desc_tabela)
    if not fortes:
        return False
    hits = [t for t in fortes if t in df]
    needed = 1 if len(fortes) <= 2 else 2
    return len(hits) >= needed

def ler_form_detalhes_e_valor(driver) -> tuple[str, str]:
    """
    Lê detalhes e valor do formulário de forma tolerante ao layout novo.
    """
    detalhes = ""
    valor_form = ""

    # detalhes
    candidatos_detalhes = [
        (By.ID, "detalhes"),
        (By.XPATH, "//textarea[@id='detalhes' or @name='detalhes']"),
        (By.XPATH, "//input[@id='detalhes' or @name='detalhes']"),
        (By.XPATH, "//*[self::textarea or self::input][contains(@wire:model,'detalhes')]"),
    ]

    for by, sel in candidatos_detalhes:
        try:
            els = driver.find_elements(by, sel)
            for el in els:
                if el.is_displayed():
                    detalhes = (el.get_attribute("value") or el.text or "").strip()
                    if detalhes:
                        break
            if detalhes:
                break
        except Exception:
            pass

    # valor
    candidatos_valor = [
        (By.XPATH, "//input[contains(@id,'valor') or contains(@name,'valor')]"),
        (By.XPATH, "//*[self::input][contains(@wire:model,'valor')]"),
    ]

    for by, sel in candidatos_valor:
        try:
            els = driver.find_elements(by, sel)
            for el in els:
                if el.is_displayed():
                    valor_form = (el.get_attribute("value") or "").strip()
                    if valor_form:
                        break
            if valor_form:
                break
        except Exception:
            pass

    return detalhes, valor_form


def fechar_formulario_aberto(driver) -> None:
    try:
        body = driver.find_element(By.TAG_NAME, "body")
        body.send_keys(Keys.ESCAPE)
        time.sleep(0.12)
        body.send_keys(Keys.ESCAPE)
    except Exception:
        pass
    time.sleep(0.12)

def abrir_gasto_confirmado(driver, txid: int, desc_tabela: str, valor_linha: str, timeout: int = TIMEOUT, tentativas: int = 3) -> Dict[str, str]:
    last_err: Optional[Exception] = None

    for attempt in range(1, tentativas + 1):
        try:
            fechar_formulario_aberto(driver)

            row_xpath = f"//tr[@*[name()='wire:key']='row-{txid}']"
            row = WebDriverWait(driver, timeout).until(
                EC.presence_of_element_located((By.XPATH, row_xpath))
            )
            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", row)
            time.sleep(0.15)

            open_transaction_dropdown_action(driver, txid, "movimentacao")

            # espera algum sinal de formulário aberto
            wait_formulario_detalhes(driver, timeout=timeout)
            time.sleep(0.60)  # dá tempo para Livewire terminar o render

            detalhes, valor_form = ler_form_detalhes_e_valor(driver)

            if not detalhes:
                # fallback: tenta achar algum texto do formulário aberto
                try:
                    painel = driver.find_element(By.XPATH, "//button[contains(@wire:click,'salvarGasto')]/ancestor::*[self::div or self::form][1]")
                    painel_txt = (painel.text or "").strip()
                    detalhes = painel_txt[:200]
                except Exception:
                    pass

            if not contexto_form_confere(desc_tabela, detalhes):
                raise RuntimeError(f"contexto_descricao_divergente | tabela='{desc_tabela}' | form='{detalhes}'")

            if valor_linha and valor_form and _norm_money(valor_linha) != _norm_money(valor_form):
                raise RuntimeError(f"contexto_valor_divergente | tabela='{valor_linha}' | form='{valor_form}'")

            return {
                "detalhes": detalhes,
                "valor_form": valor_form,
                "attempt": str(attempt),
            }

        except Exception as e:
            last_err = e
            log(f"⚠️ Contexto do formulário não confirmou para txid={txid} (tentativa {attempt}/{tentativas}): {type(e).__name__}")

            try:
                detalhes_atual, valor_atual = ler_form_detalhes_e_valor(driver)
                log(f"🧾 Form(detalhes lido): {detalhes_atual[:180] if detalhes_atual else '[vazio]'}")
                log(f"💰 Form(valor lido): {valor_atual if valor_atual else '[vazio]'}")
            except Exception:
                pass

            fechar_formulario_aberto(driver)
            time.sleep(0.40 * attempt)

    raise last_err if last_err else TimeoutException("Falha ao confirmar contexto do formulário")


def novo_perfil_linha(txid: int, step: int) -> Dict[str, Any]:
    return {
        "txid": txid,
        "step": step,
        "abrir_form_total": 0.0,
        "match_regra_total": 0.0,
        "tipo_total": 0.0,
        "categoria_total": 0.0,
        "fornecedor_total": 0.0,
        "wrapper_lookup_total": 0.0,
        "forma_pgto_total": 0.0,
        "centro_total": 0.0,
        "preencher_total": 0.0,
        "salvar_total": 0.0,
        "linha_total": 0.0,
        "status": "",
        "rule_id": "",
    }

def log_resumo_linha(perfil: Dict[str, Any]) -> None:
    log("📊 RESUMO DA LINHA")
    for key, label in [
        ("abrir_form_total", "Abrir/confirmar form"),
        ("match_regra_total", "Match regra"),
        ("tipo_total", "Tipo"),
        ("categoria_total", "Categoria"),
        ("fornecedor_total", "Fornecedor"),
        ("wrapper_lookup_total", "Localizar wrappers"),
        ("forma_pgto_total", "Forma pgto"),
        ("centro_total", "Centro"),
        ("preencher_total", "Preencher total"),
        ("salvar_total", "Salvar"),
        ("linha_total", "Linha total"),
    ]:
        val = float(perfil.get(key) or 0.0)
        log(f"   ⏱️ {label}: {val:.2f}s")
    if perfil.get("status"):
        log(f"   📌 Status: {perfil['status']}")
    if perfil.get("rule_id"):
        log(f"   🧩 Regra: {perfil['rule_id']}")


# =========================
# VSComp (Virtual Select)
# =========================

def _get_visible_vscomp_wrappers(driver):
    try:
        wrappers = driver.find_elements(By.CSS_SELECTOR, "div.vscomp-ele-wrapper")
        return [w for w in wrappers if w.is_displayed()]
    except Exception:
        return []

def _cache_wrapper_index(driver, label_key: str, wrapper) -> None:
    try:
        wrappers = _get_visible_vscomp_wrappers(driver)
        wid = getattr(wrapper, "id", None)
        for idx, item in enumerate(wrappers):
            if getattr(item, "id", None) == wid:
                WRAPPER_INDEX_CACHE[label_key] = idx
                return
    except Exception:
        return

def _get_wrapper_by_cached_index(driver, label_key: str):
    idx = WRAPPER_INDEX_CACHE.get(label_key)
    if idx is None:
        return None
    wrappers = _get_visible_vscomp_wrappers(driver)
    if 0 <= idx < len(wrappers):
        return wrappers[idx]
    return None

def _find_wrapper_fast_by_labels(driver, labels: List[str]):
    # Busca sem waits longos, limitada ao formulário aberto
    search_xpaths = []
    for lb in labels:
        search_xpaths.extend([
            f"//label[normalize-space()='{lb}']",
            f"//label[contains(normalize-space(), '{lb}')]",
            f"//span[normalize-space()='{lb}']",
            f"//span[contains(normalize-space(), '{lb}')]",
            f"//*[self::div or self::p or self::strong or self::b][normalize-space()='{lb}']",
            f"//*[self::div or self::p or self::strong or self::b][contains(normalize-space(), '{lb}')]",
        ])

    for xp in search_xpaths:
        try:
            anchors = driver.find_elements(By.XPATH, xp)
        except Exception:
            anchors = []
        for anchor in anchors:
            try:
                if not anchor.is_displayed():
                    continue
            except Exception:
                continue
            for up in [".", "..", "../..", "../../..", "../../../.."]:
                try:
                    container = anchor.find_element(By.XPATH, f"{up}//div[contains(@class,'vscomp-ele-wrapper')][1]")
                    if container.is_displayed():
                        return container
                except Exception:
                    pass
            try:
                container = anchor.find_element(By.XPATH, ".//following::div[contains(@class,'vscomp-ele-wrapper')][1]")
                if container.is_displayed():
                    return container
            except Exception:
                pass
    return None

def _get_wrapper_by_key(driver, label_key: str, timeout_each: int = 1):
    cached = _get_wrapper_by_cached_index(driver, label_key)
    if cached is not None:
        return cached, f"cache:{label_key}"

    labels = WRAPPER_LABEL_KEYS.get(label_key, [])
    fast = _find_wrapper_fast_by_labels(driver, labels)
    if fast is not None:
        _cache_wrapper_index(driver, label_key, fast)
        return fast, f"fast:{label_key}"

    wrapper, src = _get_wrapper_any_label(driver, labels, timeout_each=timeout_each)
    if wrapper is not None:
        _cache_wrapper_index(driver, label_key, wrapper)
    return wrapper, src

def get_vscomp_container_by_label_text(driver, label_text: str, timeout: int = 20):
    if not label_text or not label_text.strip():
        raise ValueError("label_text vazio")

    wait = WebDriverWait(driver, timeout)
    xpaths = [
        f"//label[normalize-space()='{label_text}']",
        f"//label[contains(normalize-space(), '{label_text}')]",
        f"//span[normalize-space()='{label_text}']",
        f"//span[contains(normalize-space(), '{label_text}')]",
        f"//*[self::div or self::p or self::strong or self::b][normalize-space()='{label_text}']",
        f"//*[self::div or self::p or self::strong or self::b][contains(normalize-space(), '{label_text}')]",
    ]

    anchor = None
    last_err = None
    for xp in xpaths:
        try:
            anchor = wait.until(EC.presence_of_element_located((By.XPATH, xp)))
            break
        except Exception as e:
            last_err = e

    if anchor is None:
        raise TimeoutException(f"Não encontrei label/span/texto para: '{label_text}'") from last_err

    for up in [".", "..", "../..", "../../..", "../../../.."]:
        try:
            container = anchor.find_element(By.XPATH, f"{up}//div[contains(@class,'vscomp-ele-wrapper')][1]")
            return container
        except Exception:
            pass

    return anchor.find_element(By.XPATH, ".//following::div[contains(@class,'vscomp-ele-wrapper')][1]")

def _get_visible_vscomp_dropbox(driver, timeout: int = 10):
    """
    VSComp cria um container do dropdown FORA do wrapper:
      <div class="vscomp-dropbox-container"> ... options ... </div>
    Aqui pegamos o que estiver visível (display != none).
    """
    def _visible(el):
        try:
            return el.is_displayed()
        except Exception:
            return False

    end = time.time() + timeout
    last = None
    while time.time() < end:
        boxes = driver.find_elements(By.CSS_SELECTOR, "div.vscomp-dropbox-container")
        vis = [b for b in boxes if _visible(b)]
        if vis:
            # normalmente só tem 1 visível
            return vis[-1]
        last = boxes
        time.sleep(0.15)

    raise TimeoutException("Não encontrei vscomp-dropbox visível (dropdown não abriu).")

def open_vscomp(driver, wrapper, timeout: int = 10):
    close_overlays(driver)
    toggle = wrapper.find_element(By.CSS_SELECTOR, ".vscomp-toggle-button")
    safe_click(driver, toggle)
    # espera aparecer um dropbox visível
    _get_visible_vscomp_dropbox(driver, timeout=timeout)

def _close_vscomp(driver):
    try:
        driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ESCAPE)
    except Exception:
        pass
    time.sleep(0.2)


def close_vscomp(driver, wrapper=None):
    """
    Alias para compatibilidade com versões antigas do script.
    Fecha o dropdown do VSComp via ESC.
    """
    _close_vscomp(driver)


def _set_select_via_js(driver, wrapper, value: str) -> bool:
    # tenta setar direto no <select> interno (quando existir)
    try:
        select = wrapper.find_element(By.TAG_NAME, "select")
        # valida se o value existe nas options do select
        exists = driver.execute_script(
            "return Array.from(arguments[0].options||[]).some(o => (o.value||'')==arguments[1]);",
            select, value
        )
        if not exists:
            return False

        driver.execute_script(
            """
            arguments[0].value = arguments[1];
            arguments[0].dispatchEvent(new Event('input', { bubbles: true }));
            arguments[0].dispatchEvent(new Event('change', { bubbles: true }));
            """,
            select,
            value,
        )
        return True
    except Exception:
        return False


def select_vscomp_value(driver, wrapper, value, timeout=20):
    value = str(value).strip()
    candidates = [value]
    # alguns ids aparecem como "13145.0"
    if value.isdigit():
        candidates.append(f"{value}.0")

    # 1) tenta via JS no <select> (mais rápido)
    for v in candidates:
        if _set_select_via_js(driver, wrapper, v):
            return

    # 2) abre o VSComp (às vezes só depois de abrir as opções aparecem)
    open_vscomp(driver, wrapper, timeout=timeout)
    time.sleep(0.12)

    # 2.1) tenta de novo via JS (safe e rápido)
    for v in candidates:
        if _set_select_via_js(driver, wrapper, v):
            close_vscomp(driver)
            return

    # 3) acha o container de opções VISÍVEL (dropdown aberto)
    end_time = time.time() + timeout
    last_seen = {"values": [], "texts": []}

    while time.time() < end_time:
        try:
            containers = driver.find_elements(By.CSS_SELECTOR, ".vscomp-options-container")
            containers = [c for c in containers if c.is_displayed()]
            if not containers:
                time.sleep(0.08)
                continue

            cont = containers[-1]

            # tenta encontrar a opção por data-value (visível)
            found = None
            for v in candidates:
                opts = cont.find_elements(By.CSS_SELECTOR, f".vscomp-option[data-value='{v}']")
                opts = [o for o in opts if o.is_displayed()]
                if opts:
                    found = opts[0]
                    break

            # guarda amostra p/ debug
            try:
                vis_opts = cont.find_elements(By.CSS_SELECTOR, ".vscomp-option")
                vis_opts = [o for o in vis_opts if o.is_displayed()]
                last_seen["values"] = [o.get_attribute("data-value") for o in vis_opts[:12]]
                last_seen["texts"] = [(o.text or "").strip() for o in vis_opts[:12]]
            except Exception:
                pass

            if found:
                try:
                    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", found)
                except Exception:
                    pass
                try:
                    driver.execute_script("arguments[0].click();", found)
                except Exception:
                    try:
                        found.click()
                    except Exception:
                        driver.execute_script("arguments[0].click();", found)

                time.sleep(0.08)
                close_vscomp(driver)
                return

            # scroll incremental (necessário para carregar listas grandes)
            try:
                driver.execute_script("arguments[0].scrollTop = arguments[0].scrollTop + 260;", cont)
            except Exception:
                pass

            time.sleep(0.10)
        except Exception:
            time.sleep(0.10)

    close_vscomp(driver)
    raise TimeoutException(
        f"Não encontrei opção data-value={value} (tentou {candidates}) em {timeout}s | "
        f"amostra_values={last_seen['values']} | amostra_texts={last_seen['texts']}"
    )


def get_vscomp_selected_text(wrapper) -> str:
    try:
        return (wrapper.find_element(By.CSS_SELECTOR, ".vscomp-value").text or "").strip()
    except Exception:
        try:
            return (wrapper.text or "").strip()
        except Exception:
            return ""
        

TIPO_ID_TO_TEXTO = {
    "1": "Fixo",
    "2": "Variável",
    "3": "Impostos",
    "4": "Pessoal",
}

def get_vscomp_wrapper_by_field_id(driver, field_id: str, timeout: int = 10):
    """
    Localiza o host do campo VSComp pelo id fixo do campo e,
    dentro dele, pega o wrapper real do componente.
    
    Exemplo:
      field_id='categorias'
    """
    host = WebDriverWait(driver, timeout).until(
        EC.presence_of_element_located((By.ID, field_id))
    )

    wrapper = host.find_element(By.CSS_SELECTOR, ".vscomp-ele-wrapper")
    return host, wrapper


def open_vscomp_by_field_id(driver, field_id: str, timeout: int = 10):
    """
    Abre um VSComp a partir do id fixo do campo.
    """
    host, wrapper = get_vscomp_wrapper_by_field_id(driver, field_id, timeout=timeout)

    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", host)
    time.sleep(0.12)

    toggle = wrapper.find_element(By.CSS_SELECTOR, ".vscomp-toggle-button")

    try:
        toggle.click()
    except Exception:
        driver.execute_script("arguments[0].click();", toggle)

    def _dropdown_abriu(d):
        try:
            expanded = (wrapper.get_attribute("aria-expanded") or "").lower()
            if expanded == "true":
                return True

            boxes = d.find_elements(By.CSS_SELECTOR, ".vscomp-dropbox-container")
            return any(b.is_displayed() for b in boxes)
        except Exception:
            return False

    WebDriverWait(driver, timeout).until(_dropdown_abriu)

    return host, wrapper


def select_vscomp_value_by_field_id(driver, field_id: str, value: str, timeout: int = 15):
    """
    Seleciona uma opção do VSComp usando o id fixo do campo + data-value da opção.

    Exemplo:
      select_vscomp_value_by_field_id(driver, "categorias", "130950")
    """
    value = str(value).replace(".0", "").strip()

    host, wrapper = open_vscomp_by_field_id(driver, field_id, timeout=timeout)

    end_time = time.time() + timeout
    last_seen = []

    while time.time() < end_time:
        try:
            boxes = driver.find_elements(By.CSS_SELECTOR, ".vscomp-dropbox-container")
            visible_boxes = [b for b in boxes if b.is_displayed()]

            if visible_boxes:
                box = visible_boxes[-1]

                opts = box.find_elements(By.CSS_SELECTOR, f".vscomp-option[data-value='{value}']")
                opts = [o for o in opts if o.is_displayed()]

                if opts:
                    opt = opts[0]
                    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", opt)

                    try:
                        opt.click()
                    except Exception:
                        driver.execute_script("arguments[0].click();", opt)

                    time.sleep(0.20)

                    try:
                        driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ESCAPE)
                    except Exception:
                        pass

                    return True

                # amostra para debug
                try:
                    amostra = box.find_elements(By.CSS_SELECTOR, ".vscomp-option")
                    last_seen = [
                        ((o.get_attribute("data-value") or "").strip(), (o.text or "").strip())
                        for o in amostra[:10]
                    ]
                except Exception:
                    pass

                # scroll na lista
                try:
                    scroll_area = box.find_element(By.CSS_SELECTOR, ".vscomp-options-container")
                    driver.execute_script(
                        "arguments[0].scrollTop = arguments[0].scrollTop + 260;",
                        scroll_area
                    )
                except Exception:
                    pass

            time.sleep(0.10)

        except Exception:
            time.sleep(0.10)

    try:
        driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ESCAPE)
    except Exception:
        pass

    raise TimeoutException(
        f"Não encontrei value={value} no campo '{field_id}' | amostra={last_seen}"
    )


def select_tipo_gasto_listbox(driver, tipo_id: str, timeout: int = 15) -> None:
    """
    Seleciona o Tipo de gasto num listbox (Alpine/Tailwind), ex:
    <button id="selectTipoGasto" aria-haspopup="listbox" aria-expanded="...">...</button>
    Opções aparecem como <ul role="listbox"> ... <li role="option">TEXTO</li>
    """
    tipo_id = str(tipo_id).replace(".0", "").strip()
    texto = TIPO_ID_TO_TEXTO.get(tipo_id, "").strip()
    if not texto:
        raise ValueError(f"tipo_id inválido/sem mapeamento: {tipo_id}")

    btn = WebDriverWait(driver, timeout).until(
        EC.element_to_be_clickable((By.ID, "selectTipoGasto"))
    )
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", btn)
    safe_click(driver, btn)

    # espera abrir o listbox
    WebDriverWait(driver, timeout).until(
        EC.presence_of_element_located((By.XPATH, "//*[@role='listbox']"))
    )

    # clica na opção pelo texto
    opt_xpath = (
        "//*[@role='listbox']"
        f"//*[(@role='option' or self::li or self::button or self::div)"
        f" and normalize-space(.)='{texto}']"
    )
    opt = WebDriverWait(driver, timeout).until(
        EC.element_to_be_clickable((By.XPATH, opt_xpath))
    )
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", opt)
    driver.execute_script("arguments[0].click();", opt)

    # confirma que fechou (opcional, mas deixa mais estável)
    WebDriverWait(driver, timeout).until(
        lambda d: (d.find_element(By.ID, "selectTipoGasto").get_attribute("aria-expanded") in (None, "false"))
    )


def selecionar_tipo_e_categoria(driver, tipo_wrapper, cat_wrapper, tipo_value: str, categoria_value: str, timeout: int = 12):
    """
    Seleciona Tipo e depois Categoria no VSComp sem esperar 60s.
    Estratégia:
      1) seleciona tipo
      2) espera curta pela categoria ficar "pronta" (habilitada / opções disponíveis)
      3) seleciona categoria com retry rápido
    """
    # 1) seleciona tipo (normal)
    select_vscomp_value(driver, tipo_wrapper, tipo_value, timeout=timeout)

    # 2) espera categoria "pronta": tenta 3 sinais rápidos (sem depender de texto mudar)
    def _categoria_pronta(_d):
        try:
            # sinal A: wrapper ainda existe
            if cat_wrapper is None:
                return False

            # sinal B: botão do vscomp da categoria está habilitado/clicável
            btn = cat_wrapper.find_element(By.CSS_SELECTOR, "button")
            if not btn.is_enabled():
                return False

            # sinal C: ao abrir, aparece lista/opções (muitos VSComp geram div[role=listbox] / li[role=option])
            # Tentativa leve: abre e fecha rápido
            try:
                btn.click()
            except Exception:
                driver.execute_script("arguments[0].click();", btn)
            time.sleep(0.15)

            opts = driver.find_elements(By.CSS_SELECTOR, "[role='option'], li[role='option']")
            # fecha clicando fora (evita menu preso)
            driver.execute_script("document.body.click();")
            return len(opts) > 0
        except Exception:
            return False

    try:
        WebDriverWait(driver, min(timeout, 8)).until(_categoria_pronta)
    except TimeoutException:
        # não trava: só segue e tenta selecionar mesmo assim (com retry)
        print("⚠️ Categoria demorou para ficar pronta — tentando selecionar mesmo assim...")

    # 3) selecionar categoria com retry rápido
    last = None
    for attempt in range(1, 3):
        try:
            select_vscomp_value(driver, cat_wrapper, categoria_value, timeout=min(timeout, 8))
            return
        except (TimeoutException, StaleElementReferenceException) as e:
            last = e
            print(f"⚠️ Falha selecionando Categoria (tentativa {attempt}/2) — retry rápido...")
            time.sleep(0.25 * attempt)

    raise TimeoutException(f"Falha ao selecionar categoria após retries: {last}")


def _get_wrapper_any_label(driver, labels: List[str], timeout_each: int = 3):
    last_err = None
    for lb in labels:
        try:
            wrapper = get_vscomp_container_by_label_text(driver, lb, timeout=timeout_each)
            return wrapper, lb
        except Exception as e:
            last_err = e
    return None, last_err

# =========================
# Salvar Livewire
# =========================

def wait_btn_salvar_habilitar(driver, timeout: int = 25):
    btn = WebDriverWait(driver, timeout).until(EC.presence_of_element_located(BTN_SALVAR_LIVEWIRE))

    def _enabled(_):
        try:
            disabled = btn.get_attribute("disabled")
            return disabled in (None, "", "false")
        except StaleElementReferenceException:
            return False

    WebDriverWait(driver, timeout).until(_enabled)
    return btn

def sync_gasto_livewire_state(driver, valores: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    valores = valores or {}
    payload = {
        "tipo_id": str(valores.get("tipo_id") or "").strip(),
        "categoria_id": str(valores.get("categoria_id") or "").strip(),
        "fornecedor_id": str(valores.get("fornecedor_id") or "").strip(),
        "forma_pagamento": str(valores.get("forma_pagamento") or "").strip(),
        "centro_id": str(valores.get("centro_id") or "").strip(),
        "detalhe": str(valores.get("_detalhes") or "").strip(),
    }
    try:
        out = driver.execute_script(
            """
            const vals = arguments[0] || {};
            const asIntOrNull = (v) => {
              const s = String(v ?? '').trim();
              if (!s) return null;
              const n = Number(s);
              return Number.isFinite(n) ? n : s;
            };
            const comp = (window.Livewire && Livewire.all)
              ? Livewire.all().find(c => {
                  const d = (c && c.snapshot && c.snapshot.data) ? c.snapshot.data : {};
                  return d && Object.prototype.hasOwnProperty.call(d, 'openedTransaction')
                    && Object.prototype.hasOwnProperty.call(d, 'centro')
                    && Object.prototype.hasOwnProperty.call(d, 'fornecedores');
                })
              : null;

            const setOnComp = (key, value) => {
              if (!comp || value === null || value === undefined || value === '') return;
              try { comp.$wire.set(key, value); } catch (e) {}
            };

            const dispatchHost = (id, value) => {
              const host = document.getElementById(id);
              if (!host) return false;
              try {
                if (typeof host.setValue === 'function' && value !== null && value !== undefined && value !== '') {
                  host.setValue(String(value));
                } else if ('value' in host && value !== null && value !== undefined) {
                  host.value = String(value);
                }
                host.dispatchEvent(new Event('input', { bubbles: true }));
                host.dispatchEvent(new Event('change', { bubbles: true }));
                return true;
              } catch (e) {
                return false;
              }
            };

            dispatchHost('categorias', vals.categoria_id);
            dispatchHost('categoria', vals.categoria_id);
            dispatchHost('fornecedores', vals.fornecedor_id);
            dispatchHost('fornecedor', vals.fornecedor_id);
            dispatchHost('selectCentro', vals.centro_id);
            dispatchHost('centros', vals.centro_id);
            dispatchHost('centro', vals.centro_id);
            dispatchHost('selectFormaPagamento', vals.forma_pagamento);

            const setMany = (keys, value) => {
              for (const k of (keys || [])) setOnComp(k, value);
            };
            setMany(['categoriaGasto', 'categoria', 'categoriaId', 'categoria_id'], asIntOrNull(vals.categoria_id));
            setMany(['fornecedor', 'fornecedorId', 'fornecedor_id'], asIntOrNull(vals.fornecedor_id));
            setMany(['formaPagamento', 'forma_pagamento', 'formaPagamentoId'], asIntOrNull(vals.forma_pagamento));
            setMany(['centro', 'centroId', 'centro_id'], (vals.centro_id || '').trim() || null);
            setMany(['tipogasto', 'tipoGasto', 'tipo_id', 'tipoGastoId'], asIntOrNull(vals.tipo_id));
            setMany(['form.categoria', 'form.categoria_id'], asIntOrNull(vals.categoria_id));
            setMany(['form.fornecedor', 'form.fornecedor_id'], asIntOrNull(vals.fornecedor_id));
            setMany(['form.formapagamento', 'form.formaPagamento'], asIntOrNull(vals.forma_pagamento));
            setMany(['form.centro_id', 'form.centro', 'form.centroId'], (vals.centro_id || '').trim() || null);
            setMany(['form.tipodoGasto', 'form.tipoGasto', 'form.tipogasto', 'form.tipo_id'], asIntOrNull(vals.tipo_id));
            if ((vals.detalhe || '').trim()) {
              setMany(['detalhe', 'detalhes'], String(vals.detalhe));
              setMany(['form.detalhe', 'form.detalhes'], String(vals.detalhe));
            }

            const btn = document.querySelector("button[wire\\:click*='salvarGasto']");
            const disabledAttr = btn ? btn.getAttribute('disabled') : null;
            const disabledExpr = btn ? (btn.getAttribute(':disabled') || btn.getAttribute('x-bind:disabled') || '') : '';
            const data = (comp && comp.snapshot && comp.snapshot.data) ? comp.snapshot.data : {};
            return {
              ok: !!comp,
              disabledAttr,
              disabledExpr,
              livewire: {
                tipogasto: data.tipogasto ?? null,
                categoriaGasto: data.categoriaGasto ?? null,
                fornecedor: data.fornecedor ?? null,
                formaPagamento: data.formaPagamento ?? null,
                centro: data.centro ?? null,
                detalhe: data.detalhe ?? null,
              }
            };
            """,
            payload,
        )
        return out if isinstance(out, dict) else {}
    except Exception as e:
        return {"ok": False, "erro": f"{type(e).__name__}: {e}"}

def clicar_salvar_livewire(driver, timeout: int = 25, valores: Optional[Dict[str, str]] = None) -> bool:
    try:
        btn = wait_btn_salvar_habilitar(driver, timeout=timeout)
    except Exception as e:
        log(f"❌ Salvar NÃO habilitou: {type(e).__name__} | {e}")
        return False

    for t in range(1, 4):
        try:
            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", btn)
            driver.execute_script("arguments[0].click();", btn)
            break
        except (StaleElementReferenceException, ElementClickInterceptedException) as e:
            log(f"⚠️ Clique Salvar falhou {t}/3: {type(e).__name__} | {e}")
            time.sleep(0.5)
            try:
                btn = wait_btn_salvar_habilitar(driver, timeout=timeout)
            except Exception:
                pass

    try:
        WebDriverWait(driver, 10).until(EC.staleness_of(btn))
        log("✅ Salvar (re-render detectado).")
    except Exception:
        log("✅ Salvar clicado.")
    time.sleep(0.4)
    return True

def clicar_salvar_livewire(driver, timeout: int = 25, valores: Optional[Dict[str, str]] = None) -> bool:
    try:
        btn = wait_btn_salvar_habilitar(driver, timeout=timeout)
    except Exception:
        sync = sync_gasto_livewire_state(driver, valores=valores)
        log(f"⚠️ Salvar desabilitado; após sync Livewire: {sync}")
        try:
            time.sleep(0.5)
            btn = wait_btn_salvar_habilitar(driver, timeout=min(8, timeout))
        except Exception as e2:
            log(f"❌ Salvar NÃO habilitou: {type(e2).__name__} | {e2}")
            return False

    for t in range(1, 4):
        try:
            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", btn)
            driver.execute_script("arguments[0].click();", btn)
            break
        except (StaleElementReferenceException, ElementClickInterceptedException) as e:
            log(f"⚠️ Clique Salvar falhou {t}/3: {type(e).__name__} | {e}")
            time.sleep(0.5)
            try:
                btn = wait_btn_salvar_habilitar(driver, timeout=timeout)
            except Exception:
                pass

    try:
        WebDriverWait(driver, 10).until(EC.staleness_of(btn))
        log("✅ Salvar (re-render detectado).")
    except Exception:
        log("✅ Salvar clicado.")
    time.sleep(0.4)
    return True

# =========================
# Preencher form via YAML
# =========================

def build_valores_por_regra(detalhes: str, yaml_rules: List[Dict[str, Any]]) -> Dict[str, str]:
    """
    Converte o set do YAML para as chaves usadas no preenchimento e devolve também rule_id.
    Suporta chaves alternativas para tipo:
      - tipo_id
      - tipo_gasto_id
      - tipo (se vier id)
    """

    valores: Dict[str, str] = {
        "categoria": VAL_CATEGORIA,
        "fornecedor": VAL_FORNECEDOR,
        "forma_pgto": VAL_FORMA_PGTO,
        "centro_custo": VAL_CENTRO_CUSTO,
        "rule_id": "",
    }  # ✅ FECHOU O DICIONÁRIO AQUI (esse era o erro)

    # ==========================
    # Regra "ABASTECIMENTO" (sempre automática)
    # - Mantém o campo detalhes exatamente como está no OFX (não mexe no texto)
    # - Fornecedor vem de quem você pagou no PIX (inferido depois no preencher_form_gasto)
    # - Categoria/Centro/Tipo/Forma são padrões de abastecimento veicular
    # ==========================
    det_norm = normalize_text(detalhes)
    if any(tok in det_norm for tok in ABAST_MATCH_TOKENS) and "ABASTEC" in det_norm:
        valores["tipo_id"] = ABAST_TIPO_ID
        valores["categoria_id"] = ABAST_CATEGORIA_ID
        valores["centro_id"] = ABAST_CENTRO_ID
        valores["forma_pagamento"] = ABAST_FORMA_PGTO
        valores["rule_id"] = "AUTO_ABAST"
        return valores

    # Sem YAML? volta defaults
    if not yaml_rules:
        return valores

    r = match_rule(detalhes, yaml_rules)
    if not r:
        log("ℹ️ Nenhuma regra YAML bateu — usando defaults.")
        return valores

    setv = r.get("set") or {}

    def _clean(x: Any) -> str:
        s = str(x or "").strip()
        return s[:-2] if s.endswith(".0") else s

    # IDs principais (robusto)
    valores["tipo_id"] = _clean(setv.get("tipo_id") or setv.get("tipo_gasto_id") or setv.get("tipo"))
    valores["categoria_id"] = _clean(setv.get("categoria_id"))
    valores["fornecedor_id"] = _clean(setv.get("fornecedor_id"))
    valores["forma_pagamento"] = _clean(setv.get("forma_pagamento"))
    valores["centro_id"] = _clean(setv.get("centro_id"))    
    valores["rule_id"] = str(r.get("id") or "")

    log(f"🎯 Regra YAML aplicada: id={valores['rule_id']} when_all={r.get('when_all')} set={setv}")
    return valores



def select_forma_pagamento_alpine(driver, forma_id: str, timeout: int = TIMEOUT) -> None:
    '''
    Seleciona Forma de pagamento no componente Alpine (botão id=selectFormaPagamento).
    Estratégia:
      1) Clica no botão.
      2) Procura lista visível (role=listbox) e opções (role=option).
      3) Tenta casar por data-value/data-id == forma_id.
      4) Se não existir data-*, usa heurística:
         - forma_id == '1' -> tenta opção contendo 'PIX' (senão 1ª opção visível)
         - forma_id numérico -> tenta posição (int-1) se existir
    '''
    forma_id = str(forma_id).strip()
    if not forma_id:
        return

    btn = WebDriverWait(driver, timeout).until(
        EC.element_to_be_clickable((By.ID, "selectFormaPagamento"))
    )
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", btn)
    time.sleep(0.15)
    try:
        btn.click()
    except Exception:
        driver.execute_script("arguments[0].click();", btn)

    # espera uma lista/option aparecer
    def _visible_options(d):
        opts = d.find_elements(By.XPATH, "//*[@role='option']")
        opts = [o for o in opts if o.is_displayed()]
        return opts if opts else False

    opts = WebDriverWait(driver, timeout).until(_visible_options)

    # 1) tenta por data-value/data-id
    for attr in ("data-value", "data-id", "data-key"):
        cand = [o for o in opts if (o.get_attribute(attr) or "").strip() == forma_id]
        if cand:
            driver.execute_script("arguments[0].click();", cand[0])
            time.sleep(0.25)
            return

    # 2) tenta por texto (PIX) quando id=1
    texts = [(o.text or "").strip().upper() for o in opts]
    if forma_id == "1":
        for i, t in enumerate(texts):
            if "PIX" in t:
                driver.execute_script("arguments[0].click();", opts[i])
                time.sleep(0.25)
                return

    # 3) tenta por posição (id numérico)
    if forma_id.isdigit():
        idx = int(forma_id) - 1
        if 0 <= idx < len(opts):
            driver.execute_script("arguments[0].click();", opts[idx])
            time.sleep(0.25)
            return

    # 4) fallback: primeira opção visível
    if opts:
        driver.execute_script("arguments[0].click();", opts[0])
        time.sleep(0.25)
        return

    raise TimeoutException(f"Forma de pagamento: não encontrei opções visíveis (forma_id={forma_id}).")



def preencher_form_gasto(driver, valores: Dict[str, str]) -> Dict[str, float]:
    """
    Preenche campos na ordem correta e devolve tempos reais por etapa.
    """
    perfil: Dict[str, float] = {
        "tipo_total": 0.0,
        "categoria_total": 0.0,
        "fornecedor_total": 0.0,
        "wrapper_lookup_total": 0.0,
        "forma_pgto_total": 0.0,
        "centro_total": 0.0,
        "detalhes_total": 0.0,
        "preencher_total": 0.0,
    }
    inicio_preencher = perf_now()

    close_overlays(driver)

    detalhes_ctx = valores.get("_detalhes", "") or ""
    detalhes_usuario = extrair_descricao_usuario_para_detalhes(detalhes_ctx)
    det_norm = _norm_txt(detalhes_ctx)
    is_abast = ("ABASTEC" in det_norm) and any(tok in det_norm for tok in ABAST_MATCH_TOKENS)

    tipo_id = (valores.get("tipo_id") or "").strip()
    categoria_id = (valores.get("categoria_id") or "").strip()
    fornecedor_id = (valores.get("fornecedor_id") or "").strip()
    forma_pagamento = (valores.get("forma_pagamento") or "").strip()
    centro_id = (valores.get("centro_id") or "").strip()

    log(f"➡️ Selecionando TIPO: {tipo_id}")
    log(f"➡️ Selecionando CATEGORIA: {categoria_id}")
    log(f"➡️ Selecionando FORNECEDOR: {fornecedor_id}")
    log(f"➡️ Selecionando FORMA PGTO: {forma_pagamento}")
    log(f"➡️ Selecionando CENTRO: {centro_id}")

    if is_abast:
        valores["tipo_id"] = tipo_id = (tipo_id or ABAST_TIPO_ID)
        valores["categoria_id"] = categoria_id = ABAST_CATEGORIA_ID
        valores["forma_pagamento"] = forma_pagamento = (forma_pagamento or ABAST_FORMA_PGTO)
        valores["centro_id"] = centro_id = (centro_id or ABAST_CENTRO_ID)

        nd = det_norm
        fornecedor_id_fixo = ""

        if ("CD" in nd) and ("ABASTECIMENTO" in nd) and ("CARRO" in nd) and ("STG" not in nd):
            fornecedor_id_fixo = ABAST_FORNECEDOR_MOVIDA_CD
            if fornecedor_id_fixo:
                log(f"⛽ Abastecimento (CD) detectado — fornecedor fixo: {fornecedor_id_fixo}")

        if (not fornecedor_id_fixo) and ("STG" in nd) and (("ABASTECIMENTO" in nd) or ("GALAO" in nd)):
            fornecedor_id_fixo = ABAST_FORNECEDOR_STG
            if fornecedor_id_fixo:
                log(f"⛽ Abastecimento (STG) detectado — fornecedor fixo: {fornecedor_id_fixo}")

        if fornecedor_id_fixo:
            fornecedor_id = fornecedor_id_fixo
            valores["fornecedor_id"] = fornecedor_id
        else:
            fornecedor_inferido = infer_fornecedor_id_por_pix(detalhes_ctx)
            if fornecedor_inferido:
                fornecedor_id = fornecedor_inferido
                valores["fornecedor_id"] = fornecedor_id
                log(f"🧠 Fornecedor inferido no abastecimento: {fornecedor_id}")
            else:
                log("⚠️ Abastecimento detectado, mas não consegui inferir fornecedor (fixo/PIX) — ficará manual.")

    if categoria_id and not tipo_id:
        raise TimeoutException(
            "Regra inválida: veio categoria_id mas não veio tipo_id. "
            "No Cashtrack, Categoria depende do Tipo de gasto."
        )

    if tipo_id:
        t0 = perf_now()
        select_tipo_gasto_listbox(driver, tipo_id, timeout=TIMEOUT)
        log(f"✅ Tipo de gasto (listbox): {tipo_id}")
        time.sleep(0.35)
        close_overlays(driver)
        perf_log("Tempo TIPO", t0, perfil, "tipo_total")

    if detalhes_usuario:
        t0 = perf_now()
        ok_detalhes = False
        try:
            ok_detalhes = preencher_detalhes_exatos(driver, detalhes_usuario)
            if not ok_detalhes:
                preencher_detalhes_limpo(driver, detalhes_usuario, timeout=TIMEOUT)
                ok_detalhes = True
        except Exception as e:
            log(f"⚠️ Falha ao preencher detalhes limpos: {type(e).__name__} | {e}")
        if ok_detalhes:
            log(f"✅ Detalhes limpos aplicados: {detalhes_usuario}")
        perf_log("Tempo DETALHES", t0, perfil, "detalhes_total")

    wrappers_start = perf_now()
    cat_wrapper, err_cat = _get_wrapper_by_key(driver, "categoria", timeout_each=1)
    if not cat_wrapper:
        raise TimeoutException(f"Campo obrigatório não encontrado: {LABEL_CATEGORIA}") from err_cat

    forn_wrapper, err_f = _get_wrapper_by_key(driver, "fornecedor", timeout_each=1)
    if not forn_wrapper:
        raise TimeoutException(f"Campo obrigatório não encontrado: {LABEL_FORNECEDOR}") from err_f

    pg_wrapper, _ = _get_wrapper_by_key(driver, "forma_pgto", timeout_each=1)
    cc_wrapper, _ = _get_wrapper_by_key(driver, "centro", timeout_each=1)
    perf_log("Tempo localizar wrappers", wrappers_start, perfil, "wrapper_lookup_total")

    if categoria_id:
        t0 = perf_now()
        last = None
        for attempt in range(1, 4):
            try:
                select_vscomp_value_by_field_id(driver, "categorias", categoria_id, timeout=TIMEOUT)
                log(f"✅ {LABEL_CATEGORIA} (ID): {categoria_id}")
                break
            except (TimeoutException, StaleElementReferenceException, ElementClickInterceptedException) as e:
                last = e
                close_overlays(driver)
                time.sleep(0.30)
                if attempt == 3:
                    raise TimeoutException(f"Falha em CATEGORIA: {type(last).__name__} | {last}")
        perf_log("Tempo CATEGORIA", t0, perfil, "categoria_total")

    if fornecedor_id:
        t0 = perf_now()
        last = None
        for attempt in range(1, 4):
            try:
                select_vscomp_value(driver, forn_wrapper, fornecedor_id, timeout=TIMEOUT)
                log(f"✅ {LABEL_FORNECEDOR} (ID): {fornecedor_id}")
                if ABAST_ANOTAR_DETALHES and is_abast:
                    nome_pix = extrair_nome_pix(detalhes_ctx)
                    if nome_pix:
                        anotar_detalhes(driver, f"Abasteceu: {nome_pix}")
                break
            except (TimeoutException, StaleElementReferenceException, ElementClickInterceptedException) as e:
                last = e
                close_overlays(driver)
                time.sleep(0.30)
                forn_wrapper, err_f = _get_wrapper_by_key(driver, "fornecedor", timeout_each=1)
                if not forn_wrapper:
                    raise TimeoutException(f"Campo obrigatório não encontrado: {LABEL_FORNECEDOR}") from err_f
                if attempt == 3:
                    raise TimeoutException(f"Falha em FORNECEDOR: {type(last).__name__} | {last}")
        perf_log("Tempo FORNECEDOR", t0, perfil, "fornecedor_total")
    else:
        val_txt = (valores.get("fornecedor") or "").strip()
        if not val_txt:
            raise TimeoutException("Fornecedor obrigatório: não veio fornecedor_id nem fornecedor (texto).")
        t0 = perf_now()
        log(f"⚠️ {LABEL_FORNECEDOR}: sem ID no YAML (texto='{val_txt}').")
        open_vscomp(driver, forn_wrapper, timeout=TIMEOUT)
        try:
            inp = WebDriverWait(driver, 6).until(
                EC.visibility_of_element_located((By.CSS_SELECTOR, "input.vscomp-search-input"))
            )
            inp.clear()
            inp.send_keys(val_txt)
            time.sleep(0.25)

            opt = WebDriverWait(driver, 8).until(
                EC.element_to_be_clickable((
                    By.XPATH,
                    f"//span[contains(@class,'vscomp-option-text') and contains(normalize-space(), '{val_txt}')]"
                ))
            )
            driver.execute_script("arguments[0].click();", opt)
            log(f"✅ {LABEL_FORNECEDOR} (texto): {val_txt}")
        finally:
            close_vscomp(driver)
        perf_log("Tempo FORNECEDOR", t0, perfil, "fornecedor_total")

    if forma_pagamento:
        t0 = perf_now()
        try:
            if driver.find_elements(By.ID, "selectFormaPagamento"):
                select_forma_pagamento_alpine(driver, forma_pagamento, timeout=TIMEOUT)
                log(f"✅ {LABEL_FORMA_PGTO} (Alpine): {forma_pagamento}")
            elif pg_wrapper:
                select_vscomp_value(driver, pg_wrapper, forma_pagamento, timeout=TIMEOUT)
                log(f"✅ {LABEL_FORMA_PGTO} (VSComp ID): {forma_pagamento}")
        except Exception as e:
            try:
                opts = driver.find_elements(By.XPATH, "//*[@role='option']")
                opts = [o for o in opts if o.is_displayed()]
                amostra_txt = [(o.text or "").strip() for o in opts[:10]]
            except Exception:
                amostra_txt = []
            raise TimeoutException(
                f"Falha em FORMA DE PAGAMENTO: {type(e).__name__} | {e} | opcoes_visiveis(amostra)={amostra_txt}"
            )
        perf_log("Tempo FORMA PGTO", t0, perfil, "forma_pgto_total")

    if cc_wrapper and centro_id:
        t0 = perf_now()
        select_vscomp_value(driver, cc_wrapper, centro_id, timeout=TIMEOUT)
        log(f"✅ {LABEL_CENTRO_CUSTO} (ID): {centro_id}")
        perf_log("Tempo CENTRO", t0, perfil, "centro_total")

    perfil["preencher_total"] = perf_elapsed(inicio_preencher)
    log(f"⏱️ Tempo PREENCHER TOTAL: {perfil['preencher_total']:.2f}s")
    return perfil



def _paginacao_candidatos_next(driver):
    xpaths = [
        "//a[@rel='next' or contains(@aria-label,'Próx') or contains(@aria-label,'próx') or contains(@aria-label,'Next') or normalize-space()='Próximo' or normalize-space()='Proximo' or normalize-space()='Next' or normalize-space()='›' or normalize-space()='»']",
        "//button[contains(@aria-label,'Próx') or contains(@aria-label,'próx') or contains(@aria-label,'Next') or normalize-space()='Próximo' or normalize-space()='Proximo' or normalize-space()='Next' or normalize-space()='›' or normalize-space()='»']",
        "//*[self::a or self::button][contains(@class,'pagination') and (contains(.,'Próximo') or contains(.,'Proximo') or contains(.,'Next') or contains(.,'›') or contains(.,'»'))]",
    ]
    els = []
    for xp in xpaths:
        try:
            els.extend(driver.find_elements(By.XPATH, xp))
        except Exception:
            pass
    uniq = []
    seen = set()
    for el in els:
        try:
            rid = el.id
            if rid in seen or not el.is_displayed():
                continue
            seen.add(rid)
            cls = (el.get_attribute("class") or "").lower()
            aria = (el.get_attribute("aria-disabled") or "").lower()
            disabled = el.get_attribute("disabled")
            if "disabled" in cls or aria == "true" or disabled not in (None, "", "false"):
                continue
            uniq.append(el)
        except Exception:
            continue
    return uniq

def tentar_ir_proxima_pagina_ofxreview(driver, processed_txids: set[int], timeout: int = 12) -> bool:
    try:
        linhas_antes = driver.find_elements(By.XPATH, "//tbody//tr[@*[name()='wire:key'] and starts-with(@*[name()='wire:key'],'row-')]")
        txids_antes = []
        for r in linhas_antes:
            try:
                tx = get_txid_from_row(r)
                if tx:
                    txids_antes.append(tx)
            except Exception:
                pass
        primeiro_antes = txids_antes[0] if txids_antes else None
    except Exception:
        primeiro_antes = None

    candidatos = _paginacao_candidatos_next(driver)
    if not candidatos:
        return False

    for btn in candidatos:
        try:
            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", btn)
            time.sleep(0.15)
            try:
                safe_click(driver, btn)
            except Exception:
                driver.execute_script("arguments[0].click();", btn)

            WebDriverWait(driver, timeout).until(
                lambda d: len(d.find_elements(By.XPATH, "//tbody//tr[@*[name()='wire:key'] and starts-with(@*[name()='wire:key'],'row-')]")) > 0
            )

            def _mudou(d):
                try:
                    rows = d.find_elements(By.XPATH, "//tbody//tr[@*[name()='wire:key'] and starts-with(@*[name()='wire:key'],'row-')]")
                    novos = []
                    for rr in rows:
                        try:
                            tx = get_txid_from_row(rr)
                            if tx:
                                novos.append(tx)
                        except Exception:
                            pass
                    if not novos:
                        return False
                    if primeiro_antes is not None and novos[0] != primeiro_antes:
                        return True
                    return any(tx not in processed_txids for tx in novos)
                except Exception:
                    return False

            WebDriverWait(driver, timeout).until(_mudou)
            log("➡️ Avançou para a próxima página do /ofxreview.")
            return True
        except Exception:
            continue
    return False

def processar_conciliacao_ofx(driver) -> None:
    coletor = ColetorAprendizado(APRENDIZADO_DIR)
    arquivo_ofx_origem = ""

    log("🧾 Abrindo /ofxreview...")
    driver.get(OFXREVIEW_URL)
    wait_ready(driver, timeout=PAGELOAD_TIMEOUT)
    WebDriverWait(driver, 60).until(EC.presence_of_element_located((By.CSS_SELECTOR, "tbody tr")))
    log("✅ /ofxreview pronto")

    yaml_rules: List[Dict[str, Any]] = []
    if USE_YAML_RULES and RULES_YAML_PATH:
        yaml_rules = load_yaml_rules(RULES_YAML_PATH)
        log(f"✅ Regras YAML carregadas: {len(yaml_rules)}")

    export_rows: List[Dict[str, str]] = []

    processed_txids: set[int] = set()
    idle_rounds = 0
    MAX_IDLE = 3
    perf_lote_start = perf_now()
    perf_linhas: List[Dict[str, Any]] = []

    for step in range(1, MAX_LINHAS + 1):
        log(f"\n--- 📌 Passo {step}/{MAX_LINHAS} ---")

        try:
            linhas = driver.find_elements(
                By.XPATH,
                "//tbody//tr[@*[name()='wire:key'] and starts-with(@*[name()='wire:key'],'row-')]"
            )
        except Exception as e:
            msg = str(e).lower()
            if "no such window" in msg or "web view not found" in msg:
                log("🛑 Janela do navegador fechou. Encerrando processamento para evitar crash.")
                return
            raise

        if not linhas:
            log("✅ Não há mais linhas visíveis.")
            break

        next_row = None
        next_txid = None
        for r in linhas:
            try:
                tx = get_txid_from_row(r)
            except Exception:
                continue
            if tx and tx not in processed_txids:
                next_row = r
                next_txid = tx
                break

        if next_txid is None:
            idle_rounds += 1
            if idle_rounds >= MAX_IDLE:
                if tentar_ir_proxima_pagina_ofxreview(driver, processed_txids, timeout=TIMEOUT):
                    idle_rounds = 0
                    time.sleep(0.50)
                    continue
                log("✅ Não há mais linhas novas visíveis.")
                break
            try:
                driver.execute_script("arguments[0].scrollIntoView({block:'end'});", linhas[-1])
            except Exception:
                pass
            time.sleep(0.25)
            continue

        idle_rounds = 0
        txid = next_txid
        row = next_row
        processed_txids.add(txid)

        perfil = novo_perfil_linha(txid, step)
        linha_start = perf_now()

        try:
            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", row)
            time.sleep(0.15)
        except Exception:
            pass

        try:
            row_data = extract_row_data(row)
        except Exception:
            row_data = {}

        valor_linha = (row_data.get("valor") or "").strip() if isinstance(row_data, dict) else ""
        data_linha = (row_data.get("data") or "").strip() if isinstance(row_data, dict) else ""
        desc_tabela = (row_data.get("descricao") or "").strip() if isinstance(row_data, dict) else ""
        conta_tabela = (row_data.get("conta") or "").strip() if isinstance(row_data, dict) else ""

        if valor_linha or data_linha or desc_tabela:
            log(f"💰 Valor tabela: {valor_linha} | 📅 Data: {data_linha} | 🆔 TXID: {txid}")
            if desc_tabela:
                log(f"🧾 Tabela(desc): {desc_tabela[:140]}")

        if not row_tem_acao_gasto(driver, txid):
            log("⏭️ Linha parece RECEITA (sem ação 'Gasto'). Pulando.")
            perfil["status"] = "receita_pulada"

            try:
                payload = montar_payload_coleta(
                    arquivo_ofx=arquivo_ofx_origem,
                    txid=txid,
                    row_data=row_data,
                    resultado_regra={},
                    status="receita_pulada",
                    observacao="linha sem ação gasto",
                )
                coletor.registrar(payload)
            except Exception as e:
                log(f"⚠️ Falha ao registrar aprendizado (receita_pulada): {type(e).__name__} | {e}")

            perfil["linha_total"] = perf_elapsed(linha_start)
            log_resumo_linha(perfil)
            perf_linhas.append(perfil)
            continue

        detalhes = ""
        valor_form = ""
        try:
            t0 = perf_now()
            ctx = abrir_gasto_confirmado(driver, txid, desc_tabela, valor_linha, timeout=TIMEOUT, tentativas=3)
            perfil["abrir_form_total"] = perf_elapsed(t0)
            log(f"🧾 Form(detalhes): {ctx['detalhes'][:140]}")
            if ctx.get("valor_form"):
                log(f"🔎 Conferência valor → Tabela: {valor_linha} | Form: {ctx['valor_form']}")
            detalhes = ctx["detalhes"]
            valor_form = ctx.get("valor_form", "")
        except Exception as e:
            log(f"⚠️ Falha abrindo/confirmando Gasto do txid={txid}: {type(e).__name__} | {e}")
            perfil["status"] = "erro_contexto_form"

            try:
                payload = montar_payload_coleta(
                    arquivo_ofx=arquivo_ofx_origem,
                    txid=txid,
                    row_data=row_data,
                    resultado_regra={},
                    status="erro",
                    observacao=f"erro_contexto_form: {type(e).__name__} | {e}",
                )
                coletor.registrar(payload)
            except Exception as reg_err:
                log(f"⚠️ Falha ao registrar aprendizado (erro): {type(reg_err).__name__} | {reg_err}")

            fechar_formulario_aberto(driver)
            perfil["linha_total"] = perf_elapsed(linha_start)
            log_resumo_linha(perfil)
            perf_linhas.append(perfil)
            continue

        if not AUTO_PREENCHER_E_SALVAR:
            log("⏭️ AUTO_PREENCHER_E_SALVAR=false (não vai preencher/salvar).")
            perfil["status"] = "somente_aberto"
            fechar_formulario_aberto(driver)
            perfil["linha_total"] = perf_elapsed(linha_start)
            log_resumo_linha(perfil)
            perf_linhas.append(perfil)
            continue

        texto_regra = detalhes
        if desc_tabela:
            up = texto_regra.upper()
            if (len(texto_regra) < 10) or ("PIX EMITIDO OUTRA IF" in up):
                texto_regra = f"{texto_regra} | {desc_tabela}".strip(" |")

        t0 = perf_now()
        valores = build_valores_por_regra(texto_regra, yaml_rules)
        perfil["match_regra_total"] = perf_elapsed(t0)
        valores["_detalhes"] = texto_regra
        perfil["rule_id"] = valores.get("rule_id", "")

        if not valores or not any(
            valores.get(k) for k in ("categoria_id", "fornecedor_id", "centro_id", "forma_pagamento", "tipo_id")
        ):
            log("⏭️ Sem regra aplicável (sem campos-chave). Pulando.")
            perfil["status"] = "sem_regra"

            try:
                payload = montar_payload_coleta(
                    arquivo_ofx=arquivo_ofx_origem,
                    txid=txid,
                    row_data=row_data,
                    resultado_regra=valores or {},
                    status="sem_regra",
                    observacao="nenhuma regra aplicável com campos-chave",
                )
                coletor.registrar(payload)
            except Exception as e:
                log(f"⚠️ Falha ao registrar aprendizado (sem_regra): {type(e).__name__} | {e}")

            fechar_formulario_aberto(driver)
            perfil["linha_total"] = perf_elapsed(linha_start)
            log_resumo_linha(perfil)
            perf_linhas.append(perfil)
            continue

        if (valores.get("categoria_id") or "").strip() and not (valores.get("tipo_id") or "").strip():
            log("⏭️ Regra tem categoria_id mas não tem tipo_id (Categoria depende do Tipo). Pulando.")
            perfil["status"] = "regra_invalida_sem_tipo"

            try:
                payload = montar_payload_coleta(
                    arquivo_ofx=arquivo_ofx_origem,
                    txid=txid,
                    row_data=row_data,
                    resultado_regra=valores or {},
                    status="erro",
                    observacao="regra inválida: categoria_id sem tipo_id",
                )
                coletor.registrar(payload)
            except Exception as e:
                log(f"⚠️ Falha ao registrar aprendizado (regra_invalida_sem_tipo): {type(e).__name__} | {e}")

            fechar_formulario_aberto(driver)
            perfil["linha_total"] = perf_elapsed(linha_start)
            log_resumo_linha(perfil)
            perf_linhas.append(perfil)
            continue

        export_rows.append({
            "passo": str(step),
            "transaction_id": str(txid),
            "descricao_tabela": desc_tabela,
            "detalhes_form": detalhes,
            "texto_regra": texto_regra,
            "valor": valor_linha,
            "data": data_linha,
            "conta": conta_tabela,
            "rule_id": valores.get("rule_id", ""),
            "tipo_id": valores.get("tipo_id", ""),
            "categoria_id": valores.get("categoria_id", ""),
            "fornecedor_id": valores.get("fornecedor_id", ""),
            "forma_pagamento": valores.get("forma_pagamento", ""),
            "centro_id": valores.get("centro_id", ""),
        })

        try:
            ok_preench = False
            for attempt in range(1, 4):
                try:
                    if attempt > 1:
                        log(f"🔁 Reabrindo contexto antes do retry {attempt}/3...")
                        ctx = abrir_gasto_confirmado(driver, txid, desc_tabela, valor_linha, timeout=TIMEOUT, tentativas=2)
                        detalhes = ctx["detalhes"]
                        valor_form = ctx.get("valor_form", "")
                    perfil_fill = preencher_form_gasto(driver, valores)
                    for k in (
                        "tipo_total",
                        "categoria_total",
                        "fornecedor_total",
                        "wrapper_lookup_total",
                        "forma_pgto_total",
                        "centro_total",
                        "preencher_total",
                    ):
                        perfil[k] = float(perfil_fill.get(k) or 0.0)
                    ok_preench = True
                    break

                except (TimeoutException, StaleElementReferenceException, RuntimeError) as e:
                    log(f"⚠️ Retry preencher_form_gasto ({attempt}/3) txid={txid}: {type(e).__name__} | {e}")
                    fechar_formulario_aberto(driver)
                    time.sleep(0.45)
                    continue

            if not ok_preench:
                raise TimeoutException("preencher_form_gasto falhou após 3 tentativas")

        except Exception as e:
            log(f"⚠️ Falha preenchendo form txid={txid}: {type(e).__name__} | {repr(e)}")
            perfil["status"] = "erro_preenchimento"

            try:
                payload = montar_payload_coleta(
                    arquivo_ofx=arquivo_ofx_origem,
                    txid=txid,
                    row_data=row_data,
                    resultado_regra=valores,
                    status="erro",
                    observacao=f"erro_preenchimento: {type(e).__name__} | {e}",
                )
                coletor.registrar(payload)
            except Exception as reg_err:
                log(f"⚠️ Falha ao registrar aprendizado (erro_preenchimento): {type(reg_err).__name__} | {reg_err}")

            fechar_formulario_aberto(driver)
            perfil["linha_total"] = perf_elapsed(linha_start)
            log_resumo_linha(perfil)
            perf_linhas.append(perfil)
            continue

        t0 = perf_now()
        ok = clicar_salvar_livewire(driver, timeout=TIMEOUT, valores=valores)
        perfil["salvar_total"] = perf_elapsed(t0)
        log(f"⏱️ Tempo SALVAR: {perfil['salvar_total']:.2f}s")

        if not ok:
            if PULAR_SE_SALVAR_NAO_HABILITAR:
                log("⏭️ Pulando linha (Salvar não habilitou).")
                perfil["status"] = "salvar_nao_habilitou"

                try:
                    payload = montar_payload_coleta(
                        arquivo_ofx=arquivo_ofx_origem,
                        txid=txid,
                        row_data=row_data,
                        resultado_regra=valores,
                        status="erro",
                        observacao="salvar nao habilitou",
                    )
                    coletor.registrar(payload)
                except Exception as e:
                    log(f"⚠️ Falha ao registrar aprendizado (erro_salvar): {type(e).__name__} | {e}")

                fechar_formulario_aberto(driver)
                time.sleep(0.6)
                fechar_formulario_aberto(driver)
                perfil["linha_total"] = perf_elapsed(linha_start)
                log_resumo_linha(perfil)
                perf_linhas.append(perfil)
                continue

            raise RuntimeError("Salvar não habilitou e PULAR_SE_SALVAR_NAO_HABILITAR=false")

        time.sleep(0.8)
        perfil["status"] = "match_ok"

        try:
            payload = montar_payload_coleta(
                arquivo_ofx=arquivo_ofx_origem,
                txid=txid,
                row_data=row_data,
                resultado_regra=valores,
                status="match_ok",
                observacao="salvo com regra automatica",
            )
            coletor.registrar(payload)
        except Exception as e:
            log(f"⚠️ Falha ao registrar aprendizado (match_ok): {type(e).__name__} | {e}")

        perfil["linha_total"] = perf_elapsed(linha_start)
        log_resumo_linha(perfil)
        perf_linhas.append(perfil)

    if EXPORT_MATCHES_CSV and export_rows:
        try:
            import csv
            with open(EXPORT_MATCHES_CSV_PATH, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=list(export_rows[0].keys()), delimiter=";")
                w.writeheader()
                w.writerows(export_rows)
            log(f"🧾 CSV exportado: {EXPORT_MATCHES_CSV_PATH} ({len(export_rows)} linhas)")
        except Exception as e:
            log(f"⚠️ Falha exportando CSV: {e}")

    if perf_linhas:
        total_lote = perf_elapsed(perf_lote_start)
        salvas = [p for p in perf_linhas if p.get("status") in ("salvo", "match_ok")]

        def media(chave: str) -> float:
            vals = [float(p.get(chave) or 0.0) for p in perf_linhas if float(p.get(chave) or 0.0) > 0]
            return (sum(vals) / len(vals)) if vals else 0.0

        pior = max(perf_linhas, key=lambda p: float(p.get("linha_total") or 0.0))
        log("\n📈 RESUMO DO LOTE")
        log(f"   Linhas avaliadas: {len(perf_linhas)}")
        log(f"   Linhas salvas: {len(salvas)}")
        log(f"   Tempo total lote: {total_lote:.2f}s")
        log(f"   Média abrir/confirmar form: {media('abrir_form_total'):.2f}s")
        log(f"   Média categoria: {media('categoria_total'):.2f}s")
        log(f"   Média fornecedor: {media('fornecedor_total'):.2f}s")
        log(f"   Média localizar wrappers: {media('wrapper_lookup_total'):.2f}s")
        log(f"   Média centro: {media('centro_total'):.2f}s")
        log(f"   Média preencher total: {media('preencher_total'):.2f}s")
        log(f"   Média salvar: {media('salvar_total'):.2f}s")
        log(f"   Média linha total: {media('linha_total'):.2f}s")
        log(
            f"   Pior linha: TXID {pior.get('txid')} com "
            f"{float(pior.get('linha_total') or 0.0):.2f}s ({pior.get('status')})"
        )


def main() -> None:
    install_sigint_debug()
    print("CWD (onde vai salvar diagnostics):", os.getcwd())

    if not EMAIL or not SENHA:
        raise RuntimeError("CASH_EMAIL ou CASH_SENHA não carregou do .env")

    log("script iniciou")
    log(f"Email carregado? {bool(EMAIL)} | Senha carregada? {bool(SENHA)}")
    log(f"EDGE_DRIVER_PATH: {EDGE_DRIVER_PATH}")
    log(f"DO_IMPORT_OFX: {DO_IMPORT_OFX} | BANCO: {BANCO_NOME}")
    log(f"USE_YAML_RULES: {USE_YAML_RULES} | YAML: {RULES_YAML_PATH}")

    driver = start_driver_edge()
    try:
        do_login(driver)

        if DO_IMPORT_OFX:
            caminho = find_latest_ofx()
            log(f"📂 OFX tratado pronto para importação: {caminho}")
            importar_ofx(driver, BANCO_NOME, caminho)

        processar_conciliacao_ofx(driver)
        input("\n✅ Processo terminou. Vá no navegador, clique em CONVERTER e faça suas exclusões.\n"
      "Quando terminar, volte aqui e aperte ENTER para fechar o navegador...")
        log("✅ Processo finalizado com sucesso.")
    finally:
        if KEEP_BROWSER_OPEN:
            log("🧷 KEEP_BROWSER_OPEN=true — navegador ficará aberto.")
            return
        try:
            driver.quit()
        except Exception:
            pass

if __name__ == "__main__":
    main()
