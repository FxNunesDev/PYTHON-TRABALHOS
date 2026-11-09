# -*- coding: utf-8 -*-
"""Conector base do Numera OS (novo CashTrack).

O Numera OS (atualmente em https://www.cashtrack.com.br) e um app Laravel +
Inertia/Vue. Nao existe
mais Livewire. Este modulo mantem uma sessao autenticada via perfil persistente
do Playwright e expoe chamadas JSON usando o ``APIRequestContext`` do proprio
contexto do navegador (cookies compartilhados).

Regras importantes (ver HANDOFF/AGENTS):
    * CSRF: header ``X-XSRF-TOKEN`` = cookie ``XSRF-TOKEN`` (url-decoded).
    * Escritas usam ``max_redirects=0``. O sucesso e 200/201/204/302; seguir o
      302 gera 405. Nao seguir.
    * ``Accept: application/json`` + ``X-Requested-With: XMLHttpRequest``.

Nada aqui grava credenciais em disco: usuario/senha vem do ambiente/.env.
"""

from __future__ import annotations

import html
import json
import os
import re
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional
from urllib.parse import unquote, urlparse

from dotenv import load_dotenv

try:
    from playwright.sync_api import (
        APIResponse,
        BrowserContext,
        Page,
        sync_playwright,
    )
    from playwright.sync_api import Error as PlaywrightError
    from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
except Exception as exc:  # pragma: no cover - dependencia obrigatoria
    raise RuntimeError(
        "Playwright nao esta instalado. Rode: pip install playwright && playwright install"
    ) from exc


PROJECT_ROOT = Path(__file__).resolve().parents[2]
_env_raiz = PROJECT_ROOT / ".env"
_env_rpa = PROJECT_ROOT / "rpa" / ".env"
if _env_raiz.exists():
    load_dotenv(_env_raiz, override=False)
if _env_rpa.exists():
    load_dotenv(_env_rpa, override=False)


URL_PADRAO = "https://www.cashtrack.com.br"
PERFIL_PADRAO = PROJECT_ROOT / ".perfis_playwright" / "cashtrack"

# Rotas confirmadas via Ziggy (pagina /login). Ver docs/HANDOFF_NUMERA_OFX.md.
ROTA_OFX_PREVIEW = "/transactions/import/ofx/preview"
ROTA_OFX_STORE = "/transactions/import/ofx"
ROTA_OFX_STATUS = "/transactions/import/ofx/{batch}/status"
ROTA_TRANSACOES = "/transactions"
ROTA_CONCILIADOR = "/conciliador"
ROTA_BULK_CLASSIFY = "/conciliador/bulk-classify"
ROTA_RECOGNITION_STATUS = "/conciliador/recognition-status"
ROTA_SETTLE = "/transactions/{id}/settle"
ROTA_DESFAZER_CONCILIACAO = "/transactions/desfazer-conciliacao"

STATUS_SUCESSO = (200, 201, 204, 302)

# O Inertia injeta o estado inicial no atributo ``data-page`` do ``#app``.
# Como o JSON vem com aspas escapadas (``&quot;``), o valor nao contem ``"``.
_DATA_PAGE_RE = re.compile(r'id="app"[^>]*data-page="([^"]*)"', re.IGNORECASE | re.DOTALL)


class NumeraErro(RuntimeError):
    """Erro controlado do conector Numera."""


def _primeiro(*valores: Optional[str]) -> str:
    for v in valores:
        if v is not None and str(v).strip():
            return str(v).strip()
    return ""


def _pasta_gravavel(caminho: str) -> bool:
    """Testa escrita real com ``os.mkdir``.

    Nao usa ``tempfile.mkdtemp``: em ``%TEMP%`` negado pelo sandbox o Windows
    pode demorar/travar no tratamento interno do erro, enquanto ``os.mkdir``
    devolve ``PermissionError`` imediatamente.
    """
    try:
        alvo = Path(caminho)
        if not alvo.is_dir():
            return False
        nome = alvo / f".pw-probe-{os.getpid()}-{time.time_ns()}"
        os.mkdir(nome)
        try:
            os.rmdir(nome)
        except OSError:
            pass
        return True
    except OSError:
        return False


def garantir_temp_playwright(
    log: Optional[Callable[[str], None]] = None,
) -> Optional[Path]:
    """Garante um TEMP gravavel para o driver Node do Playwright.

    O driver chama ``os.tmpdir()``/``mkdtemp`` ao abrir o navegador. Sob
    sandbox do tipo ``workspace-write`` (Windows), ``%TEMP%`` fica fora da
    area permitida e o launch falha com ``EPERM ... mkdtemp``. Quando isso
    acontece, redirecionamos TEMP/TMP/TMPDIR para ``diagnostics/_tmp_playwright``
    (dentro do projeto e ja ignorado pelo Git).

    Retorna o novo diretorio quando houve redirecionamento; ``None`` quando o
    temp padrao ja era gravavel.
    """
    logar = log or (lambda msg: print(msg, flush=True))
    candidato = (
        os.environ.get("TEMP")
        or os.environ.get("TMP")
        or os.environ.get("TMPDIR")
    )
    if candidato and _pasta_gravavel(candidato):
        return None

    destino = PROJECT_ROOT / "diagnostics" / "_tmp_playwright"
    try:
        destino.mkdir(parents=True, exist_ok=True)
        if not _pasta_gravavel(str(destino)):
            raise OSError(f"sem permissao de escrita em {destino}")
    except OSError as exc:
        raise NumeraErro(
            "Nao foi possivel preparar um diretorio temporario gravavel para "
            f"o Playwright. TEMP atual={candidato!r}; alternativa={destino}: {exc}"
        ) from exc

    for chave in ("TEMP", "TMP", "TMPDIR"):
        os.environ[chave] = str(destino)

    logar(
        "[temp] %TEMP% sem escrita neste contexto (sandbox). "
        f"Redirecionando TEMP/TMP para: {destino}"
    )
    return destino


class SessaoNumera:
    def __init__(
        self,
        base_url: Optional[str] = None,
        usuario: Optional[str] = None,
        senha: Optional[str] = None,
        perfil: Optional[str] = None,
        headless: Optional[bool] = None,
        timeout_seg: Optional[float] = None,
        log: Optional[Callable[[str], None]] = None,
    ) -> None:
        self._log = log or (lambda msg: print(msg, flush=True))
        self.base_url = (
            base_url
            or _primeiro(
                _env("NUMERA_URL"),
                _env("CASHTRACK_URL"),
            )
            or URL_PADRAO
        ).rstrip("/")

        self.usuario = usuario or _primeiro(
            _env("CASHTRACK_USUARIO"),
            _env("CASH_EMAIL"),
            _env("NUMERA_USUARIO"),
        )
        self.senha = senha or _primeiro(
            _env("CASHTRACK_SENHA"),
            _env("CASH_SENHA"),
            _env("NUMERA_SENHA"),
        )

        perfil_env = _primeiro(_env("CASHTRACK_PERFIL_PLAYWRIGHT"))
        self.perfil = Path(perfil or perfil_env) if (perfil or perfil_env) else PERFIL_PADRAO
        if not self.perfil.is_absolute():
            self.perfil = (PROJECT_ROOT / self.perfil).resolve()

        self.headless = _bool(_env("NUMERA_HEADLESS"), default=True) if headless is None else headless
        self.timeout_ms = int(float(timeout_seg or 45) * 1000)

        self._pw = None
        self.temp_playwright: Optional[Path] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self._data_page: Dict[str, Any] = {}

    # ------------------------------------------------------------------ ciclo
    def __enter__(self) -> "SessaoNumera":
        self.abrir()
        return self

    def __exit__(self, *_exc) -> None:
        self.fechar()

    def abrir(self) -> "SessaoNumera":
        if self.context is not None:
            return self
        if not self.usuario or not self.senha:
            raise NumeraErro(
                "Credenciais ausentes. Defina CASHTRACK_USUARIO/CASHTRACK_SENHA "
                "(ou CASH_EMAIL/CASH_SENHA) no .env."
            )

        self.temp_playwright = garantir_temp_playwright(self._log)
        self.perfil.mkdir(parents=True, exist_ok=True)
        self._pw = sync_playwright().start()
        self.context = self._pw.chromium.launch_persistent_context(
            user_data_dir=str(self.perfil),
            headless=self.headless,
            locale="pt-BR",
            viewport={"width": 1440, "height": 900},
            args=["--disable-blink-features=AutomationControlled"],
        )
        self.context.set_default_timeout(self.timeout_ms)
        self.page = self.context.pages[0] if self.context.pages else self.context.new_page()
        self._garantir_login()
        return self

    def fechar(self) -> None:
        try:
            if self.context is not None:
                self.context.close()
        except Exception:
            pass
        finally:
            self.context = None
            self.page = None
            try:
                if self._pw is not None:
                    self._pw.stop()
            except Exception:
                pass
            self._pw = None

    # ------------------------------------------------------------------ login
    def _garantir_login(self) -> None:
        assert self.page is not None
        pagina_login = f"{self.base_url}/login"
        self.page.goto(pagina_login, wait_until="domcontentloaded", timeout=self.timeout_ms)

        if self._componente_atual() != "Auth/Login":
            self._adotar_origem_canonica()  # sessao ja valida no perfil
            return

        self.page.fill("#email", self.usuario)
        self.page.fill("#password", self.senha)
        try:
            self.page.click("button[type=submit]")
        except PlaywrightError:
            self.page.press("#password", "Enter")

        try:
            self.page.wait_for_url(
                lambda url: "/login" not in url,
                timeout=self.timeout_ms,
            )
        except PlaywrightTimeoutError as exc:
            erro = self._erro_login()
            raise NumeraErro(
                "Nao foi possivel autenticar no Numera"
                + (f": {erro}" if erro else " (verifique usuario/senha)")
            ) from exc

        self._adotar_origem_canonica()

    def _adotar_origem_canonica(self) -> None:
        """Passa a usar o host real da aplicacao apos o login.

        O dominio pode mudar (ex.: ``os.numera.co`` responde 301 para
        ``www.cashtrack.com.br``). Como o ``page.goto`` segue o redirect, apos o
        login a pagina esta no host canonico; as chamadas de API precisam usar
        essa origem (os cookies de sessao pertencem a ela).
        """
        assert self.page is not None
        origem = _origem(self.page.url)
        if origem and origem != self.base_url:
            self.base_url = origem

    def _componente_atual(self) -> str:
        dados = self._ler_data_page()
        return str(dados.get("component") or "")

    def _erro_login(self) -> str:
        try:
            props = self._ler_data_page().get("props") or {}
            erros = props.get("errors") or {}
            if isinstance(erros, dict) and erros:
                return "; ".join(f"{k}: {v}" for k, v in erros.items())
        except Exception:
            pass
        return ""

    # ------------------------------------------------------------- data-page
    def _data_page_http(self, url: str) -> Dict[str, Any]:
        """Le as props Inertia via HTTP (sem depender do renderer do navegador).

        O ``get_attribute`` do Playwright trava indefinidamente se o renderer
        da pagina travar; o request HTTP respeita ``timeout_ms`` e devolve o
        mesmo HTML com o ``data-page``.
        """
        caminho = url if url.startswith("http") else f"{self.base_url}{url}"
        resp = self._fetch(
            "GET",
            caminho,
            headers={"Accept": "text/html, application/xhtml+xml"},
            enviar_csrf=False,
            max_redirects=5,
        )
        if resp.status not in STATUS_SUCESSO:
            raise NumeraErro(f"GET {caminho} falhou (HTTP {resp.status})")
        dados = _extrair_data_page(resp.text() or "")
        if not dados:
            raise NumeraErro(f"data-page Inertia nao encontrado em {caminho}")
        return dados

    def _ler_data_page(self, recarregar: bool = True) -> Dict[str, Any]:
        assert self.page is not None
        try:
            dados = self._data_page_http(self.page.url)
            if dados:
                self._data_page = dados
                return dados
        except Exception:
            pass
        for tentativa in range(3):
            try:
                self.page.wait_for_selector("#app", timeout=self.timeout_ms)
                bruto = self.page.locator("#app").get_attribute("data-page", timeout=self.timeout_ms)
                if bruto:
                    self._data_page = json.loads(html.unescape(bruto))
                    return self._data_page
            except PlaywrightTimeoutError:
                pass
            if tentativa < 2:
                try:
                    if recarregar:
                        self.page.reload(wait_until="domcontentloaded", timeout=self.timeout_ms)
                    time.sleep(1.0)
                except Exception:
                    time.sleep(1.5)
        raise NumeraErro(
            f"Nao consegui ler as props Inertia em {self.page.url!r} (componente nao carregou)."
        )

    def props_completas(self, url: str) -> Dict[str, Any]:
        """Devolve o estado Inertia completo (``component``/``props``/``version``)."""
        try:
            dados = self._data_page_http(url)
            self._data_page = dados
            return dados
        except Exception:
            assert self.page is not None
            destino = url if url.startswith("http") else f"{self.base_url}{url}"
            self.page.goto(destino, wait_until="domcontentloaded", timeout=self.timeout_ms)
            return self._ler_data_page()

    def props(self, url: str) -> Dict[str, Any]:
        """Props Inertia de ``url`` (leitura via HTTP; DOM como fallback)."""
        return self.props_completas(url).get("props") or {}

    # ------------------------------------------------------------------- csrf
    def csrf_token(self) -> str:
        assert self.context is not None
        host = urlparse(self.base_url).hostname or ""
        candidatos = [c for c in self.context.cookies() if c.get("name") == "XSRF-TOKEN"]
        # Pode existir mais de um XSRF-TOKEN (ex.: cashtrack antigo). Prioriza o
        # cookie do host atual (www.cashtrack.com.br), senao a escrita da 419.
        for cookie in candidatos:
            dominio = (cookie.get("domain") or "").lstrip(".")
            if dominio and (host == dominio or host.endswith("." + dominio)):
                return unquote(cookie.get("value") or "")
        return unquote(candidatos[0].get("value") or "") if candidatos else ""

    def _headers(self, extra: Optional[Dict[str, str]] = None) -> Dict[str, str]:
        headers = {
            "Accept": "application/json",
            "X-Requested-With": "XMLHttpRequest",
            "Referer": f"{self.base_url}/",
        }
        token = self.csrf_token()
        if token:
            headers["X-XSRF-TOKEN"] = token
        if extra:
            headers.update(extra)
        return headers

    # ---------------------------------------------------------------- request
    def _fetch(
        self,
        method: str,
        caminho: str,
        *,
        data: Any = None,
        multipart: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        max_redirects: int = 0,
        enviar_csrf: bool = True,
    ) -> APIResponse:
        if self.context is None:
            raise NumeraErro("Sessao nao iniciada. Chame abrir() primeiro.")
        url = caminho if caminho.startswith("http") else f"{self.base_url}{caminho}"
        if enviar_csrf:
            h = self._headers()
        else:
            h = {"Accept": "application/json", "X-Requested-With": "XMLHttpRequest"}
        if headers:
            h.update(headers)
        kwargs: Dict[str, Any] = {
            "method": method,
            "headers": h,
            "max_redirects": max_redirects,
            "fail_on_status_code": False,
            "timeout": self.timeout_ms,
        }
        if multipart is not None:
            kwargs["multipart"] = multipart
        elif data is not None:
            kwargs["data"] = data
        return self.context.request.fetch(url, **kwargs)

    def _json_ou_erro(self, resp: APIResponse, contexto: str) -> Dict[str, Any]:
        status = resp.status
        if status not in STATUS_SUCESSO:
            trecho = ""
            try:
                trecho = (resp.text() or "")[:500]
            except Exception:
                pass
            raise NumeraErro(f"{contexto} falhou (HTTP {status}): {trecho}")
        try:
            corpo = resp.json()
        except Exception:
            return {}
        return corpo if isinstance(corpo, dict) else {"data": corpo}

    def get_json(self, caminho: str, headers: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
        resp = self._fetch("GET", caminho, headers=headers)
        return self._json_ou_erro(resp, f"GET {caminho}")

    def get_inertia(self, caminho: str) -> Dict[str, Any]:
        """GET que espera resposta JSON do Inertia (usa cabecalho X-Inertia)."""
        resp = self._fetch(
            "GET",
            caminho,
            headers={"X-Inertia": "true", "Accept": "text/html, application/xhtml+xml"},
            enviar_csrf=False,
        )
        if resp.status == 409:
            # Versao do asset mudou: recarrega a pagina e refaz.
            if self.page is not None:
                self.page.reload(wait_until="domcontentloaded")
            raise NumeraErro("Inertia version mismatch (409). Recarregue a pagina.")
        return self._json_ou_erro(resp, f"GET (inertia) {caminho}")

    def post_json(self, caminho: str, body: Dict[str, Any]) -> Dict[str, Any]:
        resp = self._fetch("POST", caminho, data=body)
        return self._json_ou_erro(resp, f"POST {caminho}")

    def post_multipart(self, caminho: str, campos: Dict[str, Any]) -> Dict[str, Any]:
        resp = self._fetch("POST", caminho, multipart=campos)
        return self._json_ou_erro(resp, f"POST (multipart) {caminho}")

    def put_json(self, caminho: str, body: Dict[str, Any]) -> Dict[str, Any]:
        resp = self._fetch("PUT", caminho, data=body)
        return self._json_ou_erro(resp, f"PUT {caminho}")

    # ------------------------------------------------------------- operacoes
    def pagina_transacoes(self, filtros: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Devolve o paginador de transacoes (props.report.transactions)."""
        query = _querystring(filtros or {})
        props = self.props(f"{ROTA_TRANSACOES}{query}")
        report = props.get("report") or {}
        transacoes = report.get("transactions") or {}
        return transacoes if isinstance(transacoes, dict) else {}

    def listar_transacoes(
        self,
        filtros: Optional[Dict[str, Any]] = None,
        *,
        max_paginas: int = 50,
    ) -> List[Dict[str, Any]]:
        """Le as transacoes pagina a pagina via props Inertia de /transactions."""
        filtros = dict(filtros or {})
        itens: List[Dict[str, Any]] = []
        pagina = int(filtros.pop("page", 1) or 1)
        while pagina <= max_paginas:
            paginador = self.pagina_transacoes({**filtros, "page": pagina})
            dados = paginador.get("data")
            rows = [r for r in dados if isinstance(r, dict)] if isinstance(dados, list) else []
            if not rows:
                break
            itens.extend(rows)
            total = paginador.get("total")
            ultima = paginador.get("last_page")
            if isinstance(ultima, int) and pagina >= ultima:
                break
            if isinstance(total, int) and total > 0 and len(itens) >= total:
                break
            if len(rows) < int(paginador.get("per_page") or len(rows) or 1):
                break
            pagina += 1
        return itens

    def edit_data(self, transacao_id: Any) -> Dict[str, Any]:
        """Dados completos do formulario de edicao de uma transacao."""
        resp = self._fetch(
            "GET", f"{ROTA_TRANSACOES}/{transacao_id}/edit-data",
            headers={"Accept": "application/json"},
        )
        return _desembrulhar(self._json_ou_erro(resp, "GET edit-data"))

    def buscar_texto(self, termo: str, **filtros: Any) -> List[Dict[str, Any]]:
        filtros = dict(filtros)
        filtros["search"] = termo
        return self.listar_transacoes(filtros)

    def buscar_nota(self, numero: str, **filtros: Any) -> List[Dict[str, Any]]:
        return self.buscar_texto(str(numero), **filtros)

    def settle(
        self,
        transacao_id: Any,
        *,
        amount_cents: Optional[int] = None,
        paid_at: Optional[str] = None,
        bank_account_id: Optional[int] = None,
        payment_method_id: Optional[int] = None,
        close_remainder: bool = True,
    ) -> Dict[str, Any]:
        body: Dict[str, Any] = {"close_remainder": close_remainder}
        if amount_cents is not None:
            body["amount"] = amount_cents
        if paid_at:
            body["paid_at"] = paid_at
        if bank_account_id is not None:
            body["bank_account_id"] = bank_account_id
        if payment_method_id is not None:
            body["payment_method_id"] = payment_method_id
        caminho = ROTA_SETTLE.format(id=transacao_id)
        return self.post_json(caminho, body)

    def desfazer_conciliacao(self, transacao_ids: Any) -> Dict[str, Any]:
        """Devolve lancamentos para 'A conciliar' (limpa a classificacao)."""
        ids = transacao_ids if isinstance(transacao_ids, (list, tuple, set)) else [transacao_ids]
        return self.post_json(ROTA_DESFAZER_CONCILIACAO, {"transaction_ids": list(ids)})

    def atualizar_transacao(self, transacao_id: Any, campos: Dict[str, Any]) -> Dict[str, Any]:
        return self.put_json(f"{ROTA_TRANSACOES}/{transacao_id}", campos)

    def criar_transacao(self, campos: Dict[str, Any]) -> Dict[str, Any]:
        return self.post_json(ROTA_TRANSACOES, campos)

    def listar_bancos(self) -> List[Dict[str, Any]]:
        """Descobre as contas bancarias a partir das props de alguma pagina."""
        candidatos = [ROTA_TRANSACOES, ROTA_CONCILIADOR, "/"]
        for caminho in candidatos:
            try:
                props = self.props(caminho)
            except Exception:
                continue
            achado = _procurar_chave(props, "bankAccounts") or _procurar_chave(props, "bank_accounts")
            if isinstance(achado, list) and achado:
                return [b for b in achado if isinstance(b, dict)]
        return []


# ------------------------------------------------------------------ utilidades
def _env(nome: str) -> str:
    import os

    return os.getenv(nome, "")


def _bool(valor: str, default: bool = False) -> bool:
    if valor is None or str(valor).strip() == "":
        return default
    return str(valor).strip().lower() in ("1", "true", "sim", "yes", "on")


def _origem(url: str) -> str:
    partes = urlparse(url)
    if partes.scheme and partes.netloc:
        return f"{partes.scheme}://{partes.netloc}"
    return ""


def _querystring(filtros: Dict[str, Any]) -> str:
    from urllib.parse import urlencode

    limpos = {k: v for k, v in filtros.items() if v is not None and v != ""}
    if not limpos:
        return ""
    return "?" + urlencode(limpos, doseq=True)


def _desembrulhar(corpo: Any) -> Dict[str, Any]:
    """Alguns endpoints envelopam a resposta em {"data": {...}}."""
    if isinstance(corpo, dict) and set(corpo.keys()) == {"data"} and isinstance(corpo["data"], dict):
        return corpo["data"]
    return corpo if isinstance(corpo, dict) else {}


def _extrair_data_page(html_texto: str) -> Optional[Dict[str, Any]]:
    """Extrai o JSON do atributo ``data-page`` do HTML server-side do Inertia."""
    match = _DATA_PAGE_RE.search(html_texto or "")
    if not match:
        return None
    try:
        dados = json.loads(html.unescape(match.group(1)))
    except (TypeError, ValueError):
        return None
    return dados if isinstance(dados, dict) else None


def _procurar_chave(obj: Any, chave: str) -> Any:
    if isinstance(obj, dict):
        if chave in obj:
            return obj[chave]
        for v in obj.values():
            achado = _procurar_chave(v, chave)
            if achado is not None:
                return achado
    elif isinstance(obj, list):
        for item in obj:
            achado = _procurar_chave(item, chave)
            if achado is not None:
                return achado
    return None
