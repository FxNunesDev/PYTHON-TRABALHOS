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
from pathlib import Path
from typing import Optional, Dict, List, Any
import datetime
import unicodedata

from dotenv import load_dotenv
import yaml  # pip install pyyaml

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

# =========================
# PATHS / ENV
# =========================

PROJECT_ROOT = Path(__file__).resolve().parents[1]  # rpa -> concilia_cashtrack (se estiver dentro /rpa)
ENV_PATH = Path(__file__).resolve().parent / ".env"
load_dotenv(ENV_PATH)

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

    # remove prefixo do banco
    texto = re.sub(r'PIX EMITIDO.*?PAGAMENTO PIX', '', texto)

    # remove CPF mascarado
    texto = re.sub(r'\*\*\*.\d{3}.\d{3}-\*\*', '', texto)

    # remove final - PIX
    texto = texto.replace("- PIX", "")

    return texto.strip()
    

# =========================
# Dropdown: Ações -> openTransaction(txid,'gasto')
# =========================

def open_transaction_dropdown_action(driver, txid: int, tipo: str, timeout: int = 12):
    """
    Abre o dropdown da linha (txid) e clica na ação (tipo: 'gasto' ou 'receita').
    Robusto para casos em que o menu é renderizado fora da <tr> (menu "teleportado").
    - 4 tentativas reais (retry)
    - espera "best effort" do menu renderizar (não derruba o fluxo)
    - fecha dropdown anterior com ESC antes de tentar (evita menu duplicado)
    - clique resiliente (normal + JS)
    """
    row_xpath = f"//tr[@*[name()='wire:key']='row-{txid}']"
    btn_xpath = row_xpath + "//td[@id='acao']//button[@type='button']"

    action_value = f"openTransaction({txid}, '{tipo}')"
    item_in_row_xpath = row_xpath + f"//*[@*[name()='wire:click']=\"{action_value}\"]"
    item_global_xpath = f"//*[@*[name()='wire:click']=\"{action_value}\"]"

    last_err = None

    for attempt in range(1, 5):
        try:
            # 0) garante row presente e centraliza
            row = WebDriverWait(driver, timeout).until(
                EC.presence_of_element_located((By.XPATH, row_xpath))
            )
            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", row)
            time.sleep(0.12)

            # 0.1) fecha qualquer dropdown/menu anterior (evita overlay/múltiplos menus)
            try:
                from selenium.webdriver.common.keys import Keys
                driver.switch_to.active_element.send_keys(Keys.ESCAPE)
            except Exception:
                pass
            time.sleep(0.03)

            # 1) abre o dropdown (setinha)
            btn = WebDriverWait(driver, timeout).until(
                EC.element_to_be_clickable((By.XPATH, btn_xpath))
            )
            try:
                btn.click()
            except Exception:
                driver.execute_script("arguments[0].click();", btn)

            # 2) espera o menu renderizar (best effort: ajuda muito em Livewire/teleport)
            time.sleep(0.05)
            try:
                WebDriverWait(driver, 2).until(
                    lambda d: any(
                        e.is_displayed()
                        for e in d.find_elements(By.XPATH, item_global_xpath)
                    )
                )
            except Exception:
                pass

            # 3) tenta clicar no item (prioriza o global — menu teleportado costuma ficar fora da row)
            clicked = False
            for candidate_xpath in (item_global_xpath, item_in_row_xpath):
                els = driver.find_elements(By.XPATH, candidate_xpath)
                if not els:
                    continue

                # pega o primeiro visível; se nenhum visível, pega o primeiro mesmo
                el = next((e for e in els if e.is_displayed()), els[0])

                # tenta esperar clicável (às vezes falha por overlay; não derruba)
                try:
                    WebDriverWait(driver, 2).until(
                        EC.element_to_be_clickable((By.XPATH, candidate_xpath))
                    )
                except Exception:
                    pass

                # clique resiliente
                try:
                    el.click()
                except Exception:
                    driver.execute_script("arguments[0].click();", el)

                clicked = True
                break

            if not clicked:
                raise TimeoutException(f"Item '{tipo}' não apareceu (txid={txid}).")

            return  # ✅ sucesso

        except Exception as e:
            last_err = e

            # tenta salvar diagnóstico, mas não deixa a falha do diag mascarar o erro real
            try:
                base = dump_diag(
                    driver,
                    tag=f"dropdown_fail_txid_{txid}_{tipo}_attempt_{attempt}",
                    context={
                        "attempt": attempt,
                        "txid": txid,
                        "tipo": tipo,
                        "row_xpath": row_xpath,
                        "btn_xpath": btn_xpath,
                        "action_value": action_value,
                        "item_in_row_xpath": item_in_row_xpath,
                        "item_global_xpath": item_global_xpath,
                        "exception": repr(e),
                    },
                    out_dir="diagnostics",
                )
                print(f"🧪 DIAG salvo em: {base}__*")
            except Exception:
                pass

            # retry real
            if attempt < 4:
                time.sleep(0.35)
                continue

            raise last_err
        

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
    pasta_ofx = PROJECT_ROOT / "01_EntradaOFX" / "ofx"
    arquivos = list(pasta_ofx.glob("*.ofx"))
    if not arquivos:
        raise FileNotFoundError(f"Nenhum .ofx encontrado em: {pasta_ofx}")
    caminho = max(arquivos, key=lambda p: p.stat().st_mtime)
    return str(caminho)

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
            WebDriverWait(driver, 8).until(EC.presence_of_element_located((By.ID, "selectBanco")))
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

def extract_row_data(row) -> Dict[str, str]:
    tds = row.find_elements(By.CSS_SELECTOR, "td")

    def safe_text(i: int) -> str:
        try:
            return (tds[i].get_attribute("title") or tds[i].text or "").strip()
        except Exception:
            return ""

    # pega descrição original
    descricao_raw = safe_text(1)
    print("Descricao capturada:", descricao_raw)

    # limpa texto do banco
    descricao_limpa = limpar_descricao_pix(descricao_raw)
    print("Descricao limpa:", descricao_limpa)
    
    return {
        "descricao": descricao_limpa,
        "valor": safe_text(2),
        "data": safe_text(3),
        "conta": safe_text(4),
    }

    
    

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
    return WebDriverWait(driver, timeout).until(
        EC.visibility_of_element_located((By.ID, "detalhes"))
    )

# =========================
# VSComp (Virtual Select)
# =========================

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

def clicar_salvar_livewire(driver, timeout: int = 25) -> bool:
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


def preencher_form_gasto(driver, valores: Dict[str, str]) -> None:
    """
    Preenche campos na ordem correta:
      Tipo (listbox) -> Categoria (VSComp) -> Fornecedor (VSComp) -> Pagamento (Alpine/VSComp) -> Centro (VSComp)

    Regras:
    - Se houver categoria_id, exige tipo_id (Categoria depende do Tipo no Cashtrack).
    - Fornecedor é obrigatório para salvar.
    - Abastecimento: mantém 'detalhes' igual ao OFX; categoria/centro/tipo/forma padrão;
      fornecedor vem de regra fixa (CD x STG) ou inferido por PIX.
    """
    close_overlays(driver)

    detalhes_ctx = valores.get("_detalhes", "") or ""
    det_norm = _norm_txt(detalhes_ctx)
    is_abast = ("ABASTEC" in det_norm) and any(tok in det_norm for tok in ABAST_MATCH_TOKENS)

    tipo_id = (valores.get("tipo_id") or "").strip()
    log(f"➡️ Selecionando TIPO: {tipo_id}")
    categoria_id = (valores.get("categoria_id") or "").strip()
    log(f"➡️ Selecionando CATEGORIA: {categoria_id}")
    fornecedor_id = (valores.get("fornecedor_id") or "").strip()
    log(f"➡️ Selecionando FORNECEDOR: {fornecedor_id}")
    forma_pagamento = (valores.get("forma_pagamento") or "").strip()
    log(f"➡️ Selecionando FORMA PGTO: {forma_pagamento}")
    centro_id = (valores.get("centro_id") or "").strip()
    log(f"➡️ Selecionando CENTRO: {centro_id}")

    # Abastecimento: força template e tenta inferir fornecedor (fixo CD/STG ou por PIX)
    if is_abast:
        valores["tipo_id"] = tipo_id = (tipo_id or ABAST_TIPO_ID)
        valores["categoria_id"] = categoria_id = ABAST_CATEGORIA_ID
        valores["forma_pagamento"] = forma_pagamento = (forma_pagamento or ABAST_FORMA_PGTO)
        valores["centro_id"] = centro_id = (centro_id or ABAST_CENTRO_ID)

        # Regra fixa CD x STG (usa a MESMA normalização)
        nd = det_norm
        fornecedor_id_fixo = ""

        # Caso 1: CD + ABASTECIMENTO + CARRO (sem STG) => Movida CD
        if ("CD" in nd) and ("ABASTECIMENTO" in nd) and ("CARRO" in nd) and ("STG" not in nd):
            fornecedor_id_fixo = ABAST_FORNECEDOR_MOVIDA_CD
            if fornecedor_id_fixo:
                log(f"⛽ Abastecimento (CD) detectado — fornecedor fixo: {fornecedor_id_fixo}")

        # Caso 2: STG + ABASTECIMENTO (ou GALAO) => Abastecimento STG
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

    # 0) Tipo (listbox)
    if tipo_id:
        select_tipo_gasto_listbox(driver, tipo_id, timeout=TIMEOUT)
        log(f"✅ Tipo de gasto (listbox): {tipo_id}")
        time.sleep(0.35)  # aguarda lista de categorias re-render
        close_overlays(driver)

    # wrappers
    cat_wrapper, err_cat = _get_wrapper_any_label(driver, [LABEL_CATEGORIA, "Categoria"], timeout_each=3)
    if not cat_wrapper:
        raise TimeoutException(f"Campo obrigatório não encontrado: {LABEL_CATEGORIA}") from err_cat

    forn_wrapper, err_f = _get_wrapper_any_label(driver, [LABEL_FORNECEDOR, "Fornecedor"], timeout_each=3)
    if not forn_wrapper:
        raise TimeoutException(f"Campo obrigatório não encontrado: {LABEL_FORNECEDOR}") from err_f

    pg_wrapper, _ = _get_wrapper_any_label(driver, [LABEL_FORMA_PGTO, "Forma de pagamento", "Forma Pgto"], timeout_each=3)
    cc_wrapper, _ = _get_wrapper_any_label(driver, [LABEL_CENTRO_CUSTO, "Centro de custo", "Centro"], timeout_each=3)

    # 1) Categoria (retry porque a lista pode re-render após escolher o tipo)
    if categoria_id:
        last = None
        for attempt in range(1, 4):
            try:
                select_vscomp_value(driver, cat_wrapper, categoria_id, timeout=TIMEOUT)
                log(f"✅ {LABEL_CATEGORIA} (ID): {categoria_id}")
                break
            except (TimeoutException, StaleElementReferenceException, ElementClickInterceptedException) as e:
                last = e
                close_overlays(driver)
                time.sleep(0.30)
                cat_wrapper, err_cat = _get_wrapper_any_label(driver, [LABEL_CATEGORIA, "Categoria"], timeout_each=3)
                if not cat_wrapper:
                    raise TimeoutException(f"Campo obrigatório não encontrado: {LABEL_CATEGORIA}") from err_cat
                if attempt == 3:
                    raise last

    # 2) Fornecedor (obrigatório)
    if fornecedor_id:
        select_vscomp_value(driver, forn_wrapper, fornecedor_id, timeout=TIMEOUT)
        log(f"✅ {LABEL_FORNECEDOR} (ID): {fornecedor_id}")
        if ABAST_ANOTAR_DETALHES and is_abast:
            nome_pix = extrair_nome_pix(detalhes_ctx)
            if nome_pix:
                anotar_detalhes(driver, f"Abasteceu: {nome_pix}")
    else:
        val_txt = (valores.get("fornecedor") or "").strip()
        if not val_txt:
            raise TimeoutException("Fornecedor obrigatório: não veio fornecedor_id nem fornecedor (texto).")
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

    # 3) Forma de pagamento — antes do Centro
    if forma_pagamento:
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
                f"Falha ao selecionar Forma de pagamento: {type(e).__name__} | {e} | opcoes_visiveis(amostra)={amostra_txt}"
            )

    # 4) Centro de custo
    if cc_wrapper and centro_id:
        select_vscomp_value(driver, cc_wrapper, centro_id, timeout=TIMEOUT)
        log(f"✅ {LABEL_CENTRO_CUSTO} (ID): {centro_id}")


def processar_conciliacao_ofx(driver) -> None:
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
    MAX_IDLE = 3  # quantas rodadas sem txid novo antes de encerrar

    # Helper local: normaliza valor (tabela vs form) para comparar sem erro de vírgula/ponto
    def _norm_money(s: str) -> str:
        if not s:
            return ""
        s = str(s).strip()
        s = s.replace("R$", "").replace("\u00a0", " ").strip()
        s = s.replace(".", "").replace(",", ".")  # "1.234,56" -> "1234.56"
        s = s.replace(" ", "")
        return s  # mantém sinal se existir

    for step in range(1, MAX_LINHAS + 1):
        log(f"\n--- 📌 Passo {step}/{MAX_LINHAS} ---")

        # captura linhas visíveis (Livewire pode re-renderizar a cada salvar/pular)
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

        # escolhe o próximo txid visível ainda não processado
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
                log("✅ Não há mais linhas novas visíveis.")
                break

            # força scroll até o fim para tentar “puxar” novas linhas
            try:
                driver.execute_script("arguments[0].scrollIntoView({block:'end'});", linhas[-1])
            except Exception:
                pass
            time.sleep(0.25)
            continue

        idle_rounds = 0
        txid = next_txid
        row = next_row
        processed_txids.add(txid)  # CRÍTICO: marca já no início para não repetir quando pular/falhar

        # centraliza a linha atual (reduz cliques em linha errada após re-render)
        try:
            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", row)
            time.sleep(0.15)
        except Exception:
            pass

        # lê dados da tabela (para export)
        try:
            row_data = extract_row_data(row)
        except Exception:
            row_data = {}

        # logs úteis: tabela
        valor_linha = (row_data.get("valor") or "").strip() if isinstance(row_data, dict) else ""
        data_linha = (row_data.get("data") or "").strip() if isinstance(row_data, dict) else ""
        desc_tabela = (row_data.get("descricao") or "").strip() if isinstance(row_data, dict) else ""
        conta_tabela = (row_data.get("conta") or "").strip() if isinstance(row_data, dict) else ""

        if valor_linha or data_linha or desc_tabela:
            log(f"💰 Valor tabela: {valor_linha} | 📅 Data: {data_linha} | 🆔 TXID: {txid}")
            if desc_tabela:
                log(f"🧾 Tabela(desc): {desc_tabela[:140]}")

        # Pula receitas / linhas sem ação 'Gasto'
        if not row_tem_acao_gasto(driver, txid):
            log("⏭️ Linha parece RECEITA (sem ação 'Gasto'). Pulando.")
            continue

        # abre o gasto e captura detalhes DO FORM + confere valor tabela vs form (anti-stale + sem detalhes_prev)
        detalhes = ""
        valor_form = ""
        try:
            for attempt in range(1, 4):
                try:
                    open_transaction_dropdown_action(driver, txid, "gasto")

                    detalhes_el = wait_formulario_detalhes(driver, timeout=TIMEOUT)

                    # --- aguarda o FORM realmente trocar para a linha certa (anti-cache) ---

                    # pega uma palavra "forte" da descrição da tabela (ex: MICROLATAS / GUINCHO / TARIFA / FIBRA / PURA)
                    stop = {
                        "PIX", "EMITIDO", "RECEBIDO", "OUTRA", "IF", "MESMA", "TIT", "PAGAMENTO", "RECEBIMENTO",
                        "TRANSFERENCIA", "TRANSF", "CONTAS", "DIF", "TIT", "FAV", "REDE", "SERVICE"
                    }

                    tokens = re.findall(r"[A-Z0-9]+", (desc_tabela or "").upper())
                    anchor_word = ""
                    for t in reversed(tokens):
                        if len(t) >= 5 and t not in stop:
                            anchor_word = t
                            break

                    def _form_ok(d):
                        try:
                            v = (detalhes_el.get_attribute("value") or "").strip()
                            if not v:
                                return False
                            if anchor_word and anchor_word not in v.upper():
                                return False
                            return True
                        except Exception:
                            return False

                    try:
                        WebDriverWait(driver, 10).until(_form_ok)
                    except Exception:
                        pass

                    detalhes = (detalhes_el.get_attribute("value") or "").strip()
                    log(f"🧾 Form(detalhes): {detalhes[:140]}")

                    # Valor no formulário (best effort)
                    try:
                        el_val = driver.find_element(
                            By.XPATH,
                            "//input[contains(@id,'valor') or contains(@name,'valor')]"
                        )
                        valor_form = (el_val.get_attribute("value") or "").strip()
                    except Exception:
                        valor_form = ""

                    if valor_form:
                        log(f"🔎 Conferência valor → Tabela: {valor_linha} | Form: {valor_form}")

                        # 🔒 BLINDAGEM: compara valores normalizados (vírgula/ponto)
                        if valor_linha and valor_form and _norm_money(valor_linha) != _norm_money(valor_form):
                            log("❌ VALOR DIFERENTE entre tabela e formulário! Cancelando esta linha para evitar erro.")
                            try:
                                driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ESCAPE)
                            except Exception:
                                pass
                            raise RuntimeError("valor_divergente")

                    break  # sucesso
                except StaleElementReferenceException:
                    log(f"⚠️ STALE ao abrir/ler form (tentativa {attempt}/3) txid={txid}. Retentando...")
                    time.sleep(0.35)
                    continue
            else:
                raise RuntimeError("Stale persistente ao abrir/ler formulário")

        except Exception as e:
            if str(e) == "valor_divergente":
                continue

            log(f"⚠️ Falha abrindo Gasto do txid={txid}: {type(e).__name__} | {e}")
            try:
                driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ESCAPE)
            except Exception:
                pass
            continue

        if not AUTO_PREENCHER_E_SALVAR:
            log("⏭️ AUTO_PREENCHER_E_SALVAR=false (não vai preencher/salvar).")
            try:
                driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ESCAPE)
            except Exception:
                pass
            continue

        # melhora matching: usa detalhes do form + (quando útil) descrição da tabela
        texto_regra = detalhes
        if desc_tabela:
            up = texto_regra.upper()
            if (len(texto_regra) < 10) or ("PIX EMITIDO OUTRA IF" in up):
                texto_regra = f"{texto_regra} | {desc_tabela}".strip(" |")

        texto_regra_norm = normalizar_texto(texto_regra)
        valores = build_valores_por_regra(texto_regra, yaml_rules)
        valores["_detalhes"] = texto_regra  # contexto do texto original para inferências

        # Se não tem regra útil, fecha e pula
        if not valores or not any(valores.get(k) for k in ("categoria_id", "fornecedor_id", "centro_id", "forma_pagamento", "tipo_id")):
            log("⏭️ Sem regra aplicável (sem campos-chave). Pulando.")
            try:
                driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ESCAPE)
            except Exception:
                pass
            continue

        # Dependência: se tem categoria_id precisa ter tipo_id
        if (valores.get("categoria_id") or "").strip() and not (valores.get("tipo_id") or "").strip():
            log("⏭️ Regra tem categoria_id mas não tem tipo_id (Categoria depende do Tipo). Pulando.")
            try:
                driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ESCAPE)
            except Exception:
                pass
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

        # preencher com retry (Livewire re-render pode matar os selects e dar Timeout)
        try:
            ok_preench = False
            for attempt in range(1, 4):
                try:
                    # segurança: reabre o txid antes de preencher (garante que o form está “vivo”)
                    open_transaction_dropdown_action(driver, txid, "gasto")
                    time.sleep(0.25)

                    preencher_form_gasto(driver, valores)
                    ok_preench = True
                    break

                except (TimeoutException, StaleElementReferenceException) as e:
                    log(f"⚠️ Retry preencher_form_gasto ({attempt}/3) txid={txid}: {type(e).__name__}")
                    try:
                        driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ESCAPE)
                    except Exception:
                        pass
                    time.sleep(0.45)
                    continue

            if not ok_preench:
                raise TimeoutException("preencher_form_gasto falhou após 3 tentativas")

        except Exception as e:
            log(f"⚠️ Falha preenchendo form txid={txid}: {type(e).__name__} | {repr(e)}")
            try:
                driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ESCAPE)
            except Exception:
                pass
            continue

        ok = clicar_salvar_livewire(driver, timeout=TIMEOUT)
        if not ok:
            if PULAR_SE_SALVAR_NAO_HABILITAR:
                log("⏭️ Pulando linha (Salvar não habilitou).")
                try:
                    driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ESCAPE)
                except Exception:
                    pass
                time.sleep(0.6)
                try:
                    driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ESCAPE)
                except Exception:
                    pass
                continue
            raise RuntimeError("Salvar não habilitou e PULAR_SE_SALVAR_NAO_HABILITAR=false")

        time.sleep(0.8)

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

    log("🏁 Fim do processamento.")


# =========================
# MAIN
# =========================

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
            log(f"📂 OFX mais recente: {caminho}")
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
