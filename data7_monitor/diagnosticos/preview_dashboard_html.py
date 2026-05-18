from __future__ import annotations

import argparse
import re
from datetime import datetime
from pathlib import Path
from typing import Iterable

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[1]
PASTA_SAIDA = ROOT_DIR / "saida"
CSV_BASE_PADRAO = "base_faturamento_os_*.csv"
CSV_FISCAL_PADRAO = "faturamento_fiscal_oficial_*.csv"
CSV_OS_PENDENTES_PADRAO = "os_pendentes_faturamento_*.csv"
CSV_AR_RESUMO_PADRAO = "contas_receber_aberto_*resumo*.csv"


def localizar_arquivo_mais_recente(pasta: Path, padrao: str) -> Path | None:
    arquivos = list(pasta.glob(padrao))
    if not arquivos:
        return None
    return max(arquivos, key=lambda f: f.stat().st_mtime)


def localizar_csv_base() -> Path:
    arquivo = localizar_arquivo_mais_recente(PASTA_SAIDA, CSV_BASE_PADRAO)
    if arquivo is None:
        raise FileNotFoundError("Nenhum CSV base_faturamento_os_*.csv encontrado em saida.")
    return arquivo


def to_float(valor) -> float:
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return 0.0
    if isinstance(valor, (int, float)):
        return float(valor)
    texto = str(valor).strip()
    if not texto:
        return 0.0
    texto = texto.replace("R$", "").strip()
    if "," in texto:
        texto = texto.replace(".", "").replace(",", ".")
    try:
        return float(texto)
    except ValueError:
        return 0.0


def fmt_brl(valor: float) -> str:
    texto = f"{valor:,.2f}"
    return "R$ " + texto.replace(",", "X").replace(".", ",").replace("X", ".")


def carregar_base(caminho: Path) -> pd.DataFrame:
    df = pd.read_csv(caminho, sep=";", encoding="utf-8-sig")
    df.columns = [c.strip().lower() for c in df.columns]
    return df


def parse_data_coluna(series: pd.Series) -> pd.Series:
    texto = series.astype(str).str.strip()
    iso_mask = texto.str.match(r"^\d{4}-\d{2}-\d{2}")
    resultado = pd.Series(pd.NaT, index=series.index, dtype="datetime64[ns]")

    if iso_mask.any():
        resultado.loc[iso_mask] = pd.to_datetime(texto.loc[iso_mask], errors="coerce")
    if (~iso_mask).any():
        resultado.loc[~iso_mask] = pd.to_datetime(texto.loc[~iso_mask], errors="coerce", dayfirst=True)
    return resultado


def extrair_coluna_valor(df: pd.DataFrame, candidatos: Iterable[str]) -> str | None:
    for coluna in candidatos:
        if coluna in df.columns:
            return coluna
    return None


def carregar_fonte_resumo(padrao: str) -> pd.DataFrame | None:
    arquivo = localizar_arquivo_mais_recente(PASTA_SAIDA, padrao)
    if arquivo is None:
        return None
    try:
        df = pd.read_csv(arquivo, sep=";", encoding="utf-8-sig")
    except Exception:
        df = pd.read_csv(arquivo, encoding="utf-8-sig")
    df.columns = [c.strip().lower() for c in df.columns]
    return df


def preparar_preview_operacional(base: pd.DataFrame) -> dict:
    base = base.copy()
    base["valortotalfaturado_num"] = base.get("valortotalfaturado", 0).apply(to_float)
    if "datafaturamento" in base.columns:
        base["datafaturamento_dt"] = parse_data_coluna(base["datafaturamento"])
    else:
        base["datafaturamento_dt"] = pd.NaT

    faturamento_total = float(base["valortotalfaturado_num"].sum())
    qtd_os = int(base["codordemservico"].nunique(dropna=True)) if "codordemservico" in base.columns else len(base)
    ticket_medio = faturamento_total / qtd_os if qtd_os else 0.0

    grupos = (
        base.groupby("grupo_cliente", dropna=False, as_index=False)["valortotalfaturado_num"]
        .sum()
        .sort_values("valortotalfaturado_num", ascending=False)
        .head(8)
        if "grupo_cliente" in base.columns
        else pd.DataFrame(columns=["grupo_cliente", "valortotalfaturado_num"])
    )
    status = (
        base.groupby("status", dropna=False, as_index=False)["valortotalfaturado_num"]
        .sum()
        .sort_values("valortotalfaturado_num", ascending=False)
        if "status" in base.columns
        else pd.DataFrame(columns=["status", "valortotalfaturado_num"])
    )
    diario = (
        base.assign(data_faturamento=base["datafaturamento_dt"].dt.date)
        .groupby("data_faturamento", dropna=False, as_index=False)["valortotalfaturado_num"]
        .sum()
        .sort_values("data_faturamento", ascending=True)
        if base["datafaturamento_dt"].notna().any()
        else pd.DataFrame(columns=["data_faturamento", "valortotalfaturado_num"])
    )
    duplicadas = (
        base.groupby("codordemservico", dropna=False, as_index=False)
        .agg(qtd_linhas=("codordemservico", "size"), faturamento=("valortotalfaturado_num", "sum"))
        .query("qtd_linhas > 1")
        .sort_values(["qtd_linhas", "faturamento"], ascending=[False, False])
        .head(20)
        if "codordemservico" in base.columns
        else pd.DataFrame(columns=["codordemservico", "qtd_linhas", "faturamento"])
    )

    periodos = pd.DataFrame(
        columns=["periodo", "faturamento", "ticket_medio", "qtd_os", "tipo", "ordem"]
    )
    if base["datafaturamento_dt"].notna().any():
        base_periodos = base.loc[base["datafaturamento_dt"].notna(), ["datafaturamento_dt", "codordemservico", "valortotalfaturado_num"]].copy()
        iso = base_periodos["datafaturamento_dt"].dt.isocalendar()

        def agrupar_periodo(coluna_periodo: str, tipo: str, coluna_ordem: str) -> pd.DataFrame:
            agrupado = (
                base_periodos.groupby(coluna_periodo, as_index=False)
                .agg(
                    faturamento=("valortotalfaturado_num", "sum"),
                    qtd_os=("codordemservico", "nunique"),
                    ordem=(coluna_ordem, "min"),
                )
                .sort_values("ordem", ascending=True)
            )
            agrupado["ticket_medio"] = agrupado["faturamento"] / agrupado["qtd_os"].where(agrupado["qtd_os"] != 0, 1)
            agrupado["tipo"] = tipo
            agrupado = agrupado.rename(columns={coluna_periodo: "periodo"})
            return agrupado

        base_periodos["periodo_dia"] = base_periodos["datafaturamento_dt"].dt.strftime("%d/%m/%Y")
        base_periodos["ordem_dia"] = base_periodos["datafaturamento_dt"]
        base_periodos["periodo_semana"] = (
            iso["year"].astype(str) + "-S" + iso["week"].astype(str).str.zfill(2)
        )
        base_periodos["ordem_semana"] = iso["year"].astype(int) * 100 + iso["week"].astype(int)
        base_periodos["periodo_mes"] = base_periodos["datafaturamento_dt"].dt.strftime("%m/%Y")
        base_periodos["ordem_mes"] = base_periodos["datafaturamento_dt"].dt.year.astype(int) * 100 + base_periodos["datafaturamento_dt"].dt.month.astype(int)
        base_periodos["periodo_trimestre"] = (
            base_periodos["datafaturamento_dt"].dt.year.astype(str)
            + "-T"
            + base_periodos["datafaturamento_dt"].dt.quarter.astype(str)
        )
        base_periodos["ordem_trimestre"] = base_periodos["datafaturamento_dt"].dt.year.astype(int) * 10 + base_periodos["datafaturamento_dt"].dt.quarter.astype(int)
        base_periodos["periodo_ano"] = base_periodos["datafaturamento_dt"].dt.year.astype(str)
        base_periodos["ordem_ano"] = base_periodos["datafaturamento_dt"].dt.year.astype(int)

        periodos = pd.concat(
            [
                agrupar_periodo("periodo_dia", "Diario", "ordem_dia"),
                agrupar_periodo("periodo_semana", "Semanal", "ordem_semana"),
                agrupar_periodo("periodo_mes", "Mensal", "ordem_mes"),
                agrupar_periodo("periodo_trimestre", "Trimestral", "ordem_trimestre"),
                agrupar_periodo("periodo_ano", "Anual", "ordem_ano"),
            ],
            ignore_index=True,
        )

    return {
        "base": base,
        "faturamento_total": faturamento_total,
        "qtd_os": qtd_os,
        "ticket_medio": ticket_medio,
        "grupos": grupos,
        "status": status,
        "diario": diario,
        "duplicadas": duplicadas,
        "periodos": periodos,
    }


def preparar_comparativos() -> dict:
    fiscal = carregar_fonte_resumo(CSV_FISCAL_PADRAO)
    os_pendentes = carregar_fonte_resumo(CSV_OS_PENDENTES_PADRAO)
    ar_resumo = carregar_fonte_resumo(CSV_AR_RESUMO_PADRAO)

    fiscal_total = None
    fiscal_coluna = None
    if fiscal is not None and not fiscal.empty:
        fiscal_coluna = extrair_coluna_valor(
            fiscal,
            ["valor_total", "valortotal", "valor_base_exportada", "valor_servico", "valortotalfaturado"],
        )
        if fiscal_coluna is not None:
            fiscal_total = float(fiscal[fiscal_coluna].apply(to_float).sum())

    pendentes_count = len(os_pendentes) if os_pendentes is not None else 0
    inadimplencia_count = 0
    inadimplencia_total = None
    if ar_resumo is not None and not ar_resumo.empty:
        if {"indicador", "valor"}.issubset(ar_resumo.columns):
            qtd_total = ar_resumo.loc[ar_resumo["indicador"] == "qtd_titulos_vencidos", "valor"]
            if not qtd_total.empty:
                inadimplencia_count = int(to_float(qtd_total.head(1).iloc[0]))
            valor_total = ar_resumo.loc[ar_resumo["indicador"] == "valor_total_inadimplencia", "valor"]
            if not valor_total.empty:
                inadimplencia_total = float(to_float(valor_total.head(1).iloc[0]))
        else:
            inadimplencia_count = len(ar_resumo)

    return {
        "fiscal_total": fiscal_total,
        "fiscal_coluna": fiscal_coluna,
        "pendentes_count": pendentes_count,
        "inadimplencia_count": inadimplencia_count,
        "inadimplencia_total": inadimplencia_total,
    }


def formatar_data(valor) -> str:
    if pd.isna(valor):
        return "-"
    if hasattr(valor, "strftime"):
        return valor.strftime("%d/%m/%Y")
    return str(valor)


def renderizar_linha_status(texto: str, valor: str, destaque: bool = False) -> str:
    classe = "metric highlight" if destaque else "metric"
    return f"""
    <div class="{classe}">
      <span>{texto}</span>
      <strong>{valor}</strong>
    </div>
    """


def renderizar_barras_periodo(periodos: pd.DataFrame, tipo: str, limite: int = 8) -> str:
    subset = periodos.loc[periodos["tipo"] == tipo].copy()
    if subset.empty:
        return "<div class='empty-chart'>Sem dados para este periodo.</div>"

    subset = subset.sort_values("ordem", ascending=False).head(limite).sort_values("ordem", ascending=True)
    max_valor = float(subset["faturamento"].max()) if not subset.empty else 0.0

    barras = []
    for _, row in subset.iterrows():
        largura = (float(row["faturamento"]) / max_valor * 100) if max_valor else 0
        barras.append(
            f"""
            <div class="trend-row">
              <div class="trend-label">{row['periodo']}</div>
              <div class="trend-track">
                <div class="trend-bar" style="width:{largura:.2f}%"></div>
              </div>
              <div class="trend-value">{fmt_brl(float(row['faturamento']))}</div>
              <div class="trend-ticket">Ticket {fmt_brl(float(row['ticket_medio']))}</div>
            </div>
            """
        )

    return "".join(barras)


def renderizar_html(payload: dict, comparativos: dict, arquivo_base: Path, titulo: str) -> str:
    base = payload["base"]
    faturamento_total = payload["faturamento_total"]
    fiscal_total = comparativos["fiscal_total"]
    diferenca_fiscal = None if fiscal_total is None else faturamento_total - fiscal_total
    diferenca_pct = None if fiscal_total in (None, 0) else (diferenca_fiscal / fiscal_total) * 100

    cards_html = f"""
    <div class="kpis">
      <div class="card"><span>Faturamento operacional</span><strong>{fmt_brl(faturamento_total)}</strong></div>
      <div class="card"><span>Qtd. OS</span><strong>{payload['qtd_os']}</strong></div>
      <div class="card"><span>Ticket medio OS</span><strong>{fmt_brl(payload['ticket_medio'])}</strong></div>
      <div class="card"><span>Linhas na base</span><strong>{len(base)}</strong></div>
    </div>
    """

    painel_validacao = [
        renderizar_linha_status("Fiscal oficial", fmt_brl(fiscal_total) if fiscal_total is not None else "Nao encontrado", destaque=True),
        renderizar_linha_status(
            "Diferenca operacional x fiscal",
            f"{fmt_brl(diferenca_fiscal)} ({diferenca_pct:.2f}%)" if diferenca_fiscal is not None and diferenca_pct is not None else "Nao calculado",
        ),
        renderizar_linha_status("OS pendentes", str(comparativos["pendentes_count"])),
        renderizar_linha_status(
            "Inadimplencia vencida",
            f"{comparativos['inadimplencia_count']} titulos | {fmt_brl(comparativos['inadimplencia_total']) if comparativos['inadimplencia_total'] is not None else 'Nao calculado'}",
        ),
    ]

    grupos_rows = "".join(
        f"<tr><td>{row['grupo_cliente']}</td><td>{fmt_brl(float(row['valortotalfaturado_num']))}</td></tr>"
        for _, row in payload["grupos"].iterrows()
    )
    status_rows = "".join(
        f"<tr><td>{row['status']}</td><td>{fmt_brl(float(row['valortotalfaturado_num']))}</td></tr>"
        for _, row in payload["status"].iterrows()
    )
    duplicadas_rows = "".join(
        f"<tr><td>{row['codordemservico']}</td><td>{int(row['qtd_linhas'])}</td><td>{fmt_brl(float(row['faturamento']))}</td></tr>"
        for _, row in payload["duplicadas"].iterrows()
    )

    if not grupos_rows:
        grupos_rows = "<tr><td colspan='2'>Sem grupos na base</td></tr>"
    if not status_rows:
        status_rows = "<tr><td colspan='2'>Sem status na base</td></tr>"
    if not duplicadas_rows:
        duplicadas_rows = "<tr><td colspan='3'>Nenhuma OS duplicada encontrada na base atual</td></tr>"

    html = f"""
<!doctype html>
<html lang="pt-br">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{titulo}</title>
  <style>
    :root {{
      --bg: #08111f;
      --panel: #0f1b2e;
      --panel-2: #13243b;
      --text: #e8eef7;
      --muted: #9db0c9;
      --accent: #52c7a8;
      --warn: #ffb547;
      --danger: #ff6b6b;
      --line: #23405f;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: "Segoe UI", Arial, sans-serif;
      background:
        radial-gradient(circle at top left, rgba(82,199,168,.16), transparent 30%),
        radial-gradient(circle at bottom right, rgba(255,181,71,.14), transparent 28%),
        var(--bg);
      color: var(--text);
    }}
    .wrap {{ max-width: 1320px; margin: 0 auto; padding: 28px; }}
    .hero {{
      display: grid;
      grid-template-columns: 1.65fr 1fr;
      gap: 18px;
      align-items: stretch;
    }}
    .hero-card, .panel, .card, .metric {{
      background: linear-gradient(180deg, rgba(255,255,255,.04), rgba(255,255,255,.02));
      border: 1px solid rgba(157,176,201,.18);
      border-radius: 18px;
      box-shadow: 0 18px 45px rgba(0,0,0,.28);
      backdrop-filter: blur(6px);
    }}
    .hero-card {{ padding: 24px; }}
    .eyebrow {{ color: var(--accent); letter-spacing: .14em; text-transform: uppercase; font-size: 12px; font-weight: 700; }}
    h1 {{ margin: 8px 0 10px; font-size: 34px; line-height: 1.06; }}
    .sub {{ margin: 0; color: var(--muted); font-size: 15px; line-height: 1.5; max-width: 70ch; }}
    .meta {{ margin-top: 18px; display: flex; flex-wrap: wrap; gap: 10px; color: var(--muted); font-size: 13px; }}
    .pill {{ padding: 8px 12px; border-radius: 999px; background: rgba(255,255,255,.05); border: 1px solid rgba(255,255,255,.08); }}
    .kpis {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; }}
    .card {{ padding: 16px; }}
    .card span {{ display: block; color: var(--muted); font-size: 12px; margin-bottom: 8px; }}
    .card strong {{ font-size: 22px; line-height: 1.1; }}
    .grid2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }}
    .panel {{ padding: 18px; }}
    .panel h2 {{ margin: 0 0 12px; font-size: 18px; }}
    .panel p {{ margin: 0; color: var(--muted); line-height: 1.5; }}
    .validation {{ display: grid; gap: 10px; }}
    .metric {{ padding: 14px 16px; }}
    .metric span {{ display: block; color: var(--muted); font-size: 12px; margin-bottom: 6px; text-transform: uppercase; letter-spacing: .06em; }}
    .metric strong {{ font-size: 17px; }}
    .metric.highlight {{ border-color: rgba(82,199,168,.45); box-shadow: 0 0 0 1px rgba(82,199,168,.12) inset; }}
    .trend-grid {{ display: grid; gap: 16px; }}
    .trend-card {{ padding: 18px; }}
    .trend-card h2 {{ margin: 0 0 4px; font-size: 18px; }}
    .trend-card .hint {{ margin: 0 0 14px; color: var(--muted); font-size: 13px; }}
    .trend-row {{ display: grid; grid-template-columns: 120px 1fr 160px 160px; gap: 12px; align-items: center; padding: 9px 0; }}
    .trend-label, .trend-value, .trend-ticket {{ font-size: 13px; }}
    .trend-label {{ color: var(--text); font-weight: 600; }}
    .trend-track {{ height: 12px; background: rgba(255,255,255,.06); border-radius: 999px; overflow: hidden; border: 1px solid rgba(157,176,201,.12); }}
    .trend-bar {{ height: 100%; border-radius: 999px; background: linear-gradient(90deg, var(--accent), #7be0c9); }}
    .trend-value {{ text-align: right; color: var(--text); font-weight: 600; }}
    .trend-ticket {{ text-align: right; color: var(--muted); }}
    .empty-chart {{ padding: 12px; color: var(--muted); font-size: 13px; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
    th, td {{ padding: 10px 8px; border-bottom: 1px solid rgba(157,176,201,.14); text-align: left; }}
    th {{ color: var(--muted); font-weight: 600; }}
    .alert {{ border-left: 4px solid var(--warn); padding: 14px 16px; background: rgba(255,181,71,.08); border-radius: 12px; }}
    .alert strong {{ color: var(--warn); }}
    .footer {{ margin-top: 18px; color: var(--muted); font-size: 12px; text-align: right; }}
    .section-title {{ margin: 0 0 10px; font-size: 18px; }}
    @media (max-width: 1024px) {{
      .hero, .kpis, .grid2 {{ grid-template-columns: 1fr; }}
      .wrap {{ padding: 16px; }}
    }}
  </style>
</head>
<body>
  <div class="wrap">
    <div class="hero">
      <div class="hero-card">
        <div class="eyebrow">Preview do Dashboard</div>
        <h1>{titulo}</h1>
        <p class="sub">Pre-visualizacao local para validar layout, metricas e coerencia dos dados. Esta pagina nao altera o dashboard oficial; ela so espelha a leitura operacional e aponta a comparacao com a base fiscal quando ela existir em saida.</p>
        <div class="meta">
          <div class="pill">Base: {arquivo_base.name}</div>
          <div class="pill">Linhas: {len(base)}</div>
          <div class="pill">Gerado em: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}</div>
        </div>
      </div>
      <div class="panel">
        <h2 class="section-title">Validacao rapida</h2>
        <div class="validation">
          {''.join(painel_validacao)}
        </div>
      </div>
    </div>

    <div style="height:18px"></div>
    {cards_html}

    <div style="height:18px"></div>
    <div class="grid2">
      <div class="panel">
        <h2>Top grupos</h2>
        <table>
          <thead><tr><th>Grupo</th><th>Faturamento</th></tr></thead>
          <tbody>{grupos_rows}</tbody>
        </table>
      </div>
      <div class="panel">
        <h2>Status da OS</h2>
        <table>
          <thead><tr><th>Status</th><th>Faturamento</th></tr></thead>
          <tbody>{status_rows}</tbody>
        </table>
      </div>
    </div>

    <div style="height:18px"></div>
    <div class="trend-grid">
      <div class="panel trend-card">
        <h2>Tendencia diaria</h2>
        <p class="hint">Ultimos dias com faturamento operacional e ticket medio por dia.</p>
        {renderizar_barras_periodo(payload["periodos"], "Diario", limite=10)}
      </div>
      <div class="panel trend-card">
        <h2>Tendencia semanal</h2>
        <p class="hint">Ultimas semanas para ver consolidacao e dispersao do ticket.</p>
        {renderizar_barras_periodo(payload["periodos"], "Semanal", limite=8)}
      </div>
      <div class="panel trend-card">
        <h2>Tendencia mensal</h2>
        <p class="hint">Mes a mes para leitura gerencial do faturamento.</p>
        {renderizar_barras_periodo(payload["periodos"], "Mensal", limite=12)}
      </div>
      <div class="panel trend-card">
        <h2>Tendencia trimestral</h2>
        <p class="hint">Trimestre a trimestre para consolidacao intermediaria.</p>
        {renderizar_barras_periodo(payload["periodos"], "Trimestral", limite=8)}
      </div>
      <div class="panel trend-card">
        <h2>Tendencia anual</h2>
        <p class="hint">Visao consolidada por ano com ticket medio anual.</p>
        {renderizar_barras_periodo(payload["periodos"], "Anual", limite=8)}
      </div>
    </div>

    <div style="height:18px"></div>
    <div class="panel">
      <h2>Duplicidades de OS</h2>
      <table>
        <thead><tr><th>OS</th><th>Linhas</th><th>Faturamento</th></tr></thead>
        <tbody>{duplicadas_rows}</tbody>
      </table>
    </div>

    <div style="height:18px"></div>
    <div class="panel">
      <h2>Leitura de contexto</h2>
      <p>
        A visao operacional continua sendo util para controle de equipe, pendencias e producao.
        A referencia oficial de faturamento deve ficar na base fiscal emitida. Se os numeros
        aparecerem diferentes aqui, a diferenca normalmente vem de OS duplicada, status nao
        faturado ou linhas operacionais ainda sem documento fiscal.
      </p>
    </div>

    <div class="footer">Preview gerada automaticamente a partir da base mais recente. Para o dado oficial use a view fiscal e os exports separados.</div>
  </div>
</body>
</html>
"""
    return html


def main() -> None:
    parser = argparse.ArgumentParser(description="Gera preview HTML do dashboard")
    parser.add_argument("--titulo", default="Dashboard Faturamento OS - Preview", help="Titulo da pagina")
    args = parser.parse_args()

    arquivo_base = localizar_csv_base()
    base = carregar_base(arquivo_base)
    payload = preparar_preview_operacional(base)
    comparativos = preparar_comparativos()

    html = renderizar_html(payload, comparativos, arquivo_base, args.titulo)

    PASTA_SAIDA.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%d-%m-%Y_%H-%M-%S")
    caminho = PASTA_SAIDA / f"preview_dashboard_{timestamp}.html"
    caminho.write_text(html, encoding="utf-8")

    print("=" * 100)
    print("PREVIEW DO DASHBOARD GERADA")
    print("=" * 100)
    print(caminho)
    print("=" * 100)
    print("Abra o HTML no navegador para ver layout e consistencia dos dados.")


if __name__ == "__main__":
    main()
