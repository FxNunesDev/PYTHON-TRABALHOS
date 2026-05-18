from __future__ import annotations

import argparse
import base64
import calendar
import os
import subprocess
import sys
import unicodedata
from datetime import date, datetime, timedelta
from html import escape
from math import cos, pi, sin
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.append(str(ROOT_DIR))

from db import conectar


BASE_DIR = Path(__file__).resolve().parent
QUERIES_DIR = BASE_DIR / "queries"
SAIDA_DIR = BASE_DIR / "saida"
LOGS_DIR = SAIDA_DIR / "logs"
GRAFICOS_DIR = SAIDA_DIR / "graficos"
HTML_DIR = SAIDA_DIR / "html"
PDF_DIR = SAIDA_DIR / "pdf"
OUTLOOK_SCRIPT = BASE_DIR / "enviar_relatorio_outlook.ps1"
LOGO_PADRAO = Path(r"c:\Users\Usuario\Pictures\REDE SERVICE LOGO NOVA.jpg")

LOGS_DIR.mkdir(parents=True, exist_ok=True)
GRAFICOS_DIR.mkdir(parents=True, exist_ok=True)
HTML_DIR.mkdir(parents=True, exist_ok=True)
PDF_DIR.mkdir(parents=True, exist_ok=True)


def log(msg: str) -> None:
    agora = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    print(f"[{agora}] {msg}")


def formatar_data_br(valor: date | datetime | pd.Timestamp | None) -> str:
    if valor is None:
        return ""
    return pd.to_datetime(valor).strftime("%d-%m-%Y")


def corrigir_texto_ptbr(valor: object) -> str:
    texto = "" if valor is None else str(valor).strip()
    if not texto:
        return ""
    if "Ã" in texto or "�" in texto:
        try:
            texto = texto.encode("latin1").decode("utf-8")
        except Exception:
            pass
    return " ".join(texto.split())


def remover_acentos(texto: str) -> str:
    return "".join(
        caractere
        for caractere in unicodedata.normalize("NFD", texto)
        if unicodedata.category(caractere) != "Mn"
    )


def normalizar_situacao_operacional(valor: object) -> str:
    texto = corrigir_texto_ptbr(valor)
    chave = remover_acentos(texto).upper()
    mapa = {
        "IMPLANTACAO": "Implantação",
        "DESMOBILIZACAO": "Desmobilização",
        "ORCAMENTACAO": "Orçamentação",
        "SEM_INFORMACAO": "Sem informação",
    }
    return mapa.get(chave, texto.title() if texto else "Sem informação")


def calcular_pascoa(ano: int) -> date:
    a = ano % 19
    b = ano // 100
    c = ano % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mes = (h + l - 7 * m + 114) // 31
    dia = ((h + l - 7 * m + 114) % 31) + 1
    return date(ano, mes, dia)


def feriados_nacionais_brasil(ano: int) -> dict[date, str]:
    pascoa = calcular_pascoa(ano)
    return {
        date(ano, 1, 1): "Confraternização Universal",
        pascoa - timedelta(days=48): "Carnaval",
        pascoa - timedelta(days=47): "Carnaval",
        pascoa - timedelta(days=2): "Sexta-feira Santa",
        date(ano, 4, 21): "Tiradentes",
        date(ano, 5, 1): "Dia do Trabalho",
        pascoa + timedelta(days=60): "Corpus Christi",
        date(ano, 9, 7): "Independência do Brasil",
        date(ano, 10, 12): "Nossa Senhora Aparecida",
        date(ano, 11, 2): "Finados",
        date(ano, 11, 15): "Proclamação da República",
        date(ano, 11, 20): "Dia da Consciência Negra",
        date(ano, 12, 25): "Natal",
    }


def nome_feriado_nacional(data_base: date) -> str | None:
    return feriados_nacionais_brasil(data_base.year).get(data_base)


def eh_dia_util_brasil(data_base: date) -> bool:
    return calendar.weekday(data_base.year, data_base.month, data_base.day) < 5 and nome_feriado_nacional(data_base) is None


def ultimo_dia_util_semana(data_base: date) -> date:
    inicio_semana = data_base - timedelta(days=data_base.weekday())
    for deslocamento in range(4, -1, -1):
        candidato = inicio_semana + timedelta(days=deslocamento)
        if eh_dia_util_brasil(candidato):
            return candidato
    return inicio_semana


def contar_dias_uteis(inicio: date, fim: date) -> int:
    if fim < inicio:
        return 0
    total = 0
    cursor = inicio
    while cursor <= fim:
        if eh_dia_util_brasil(cursor):
            total += 1
        cursor += timedelta(days=1)
    return total


def carregar_configuracoes() -> None:
    caminho_env = ROOT_DIR / ".env"
    if caminho_env.exists():
        load_dotenv(caminho_env, override=False)


def carregar_sql(nome_arquivo: str) -> str:
    caminho = QUERIES_DIR / nome_arquivo
    if not caminho.exists():
        raise FileNotFoundError(f"SQL não encontrado: {caminho}")
    return caminho.read_text(encoding="utf-8")


def carregar_logo_data_uri() -> str:
    caminho_logo = os.getenv("REPORT_LOGO_PATH", "").strip()
    logo_path = Path(caminho_logo) if caminho_logo else LOGO_PADRAO
    if not logo_path.exists():
        return ""

    sufixo = logo_path.suffix.lower()
    mime = "image/jpeg" if sufixo in {".jpg", ".jpeg"} else "image/png" if sufixo == ".png" else ""
    if not mime:
        return ""

    try:
        conteudo = base64.b64encode(logo_path.read_bytes()).decode("ascii")
        return f"data:{mime};base64,{conteudo}"
    except Exception:
        return ""


def definir_periodo(modo: str, data_referencia: date | None = None) -> tuple[date, date]:
    base = data_referencia or datetime.now().date()
    if modo == "semanal":
        inicio = base - timedelta(days=base.weekday())
        fim = inicio + timedelta(days=4)
        if fim > base:
            fim = base
        return inicio, fim
    return base, base


def buscar_faturamento(data_inicio: date, data_fim: date) -> pd.DataFrame:
    log("Conectando ao banco...")
    conn = conectar()
    try:
        sql = carregar_sql("faturamento_diario.sql")
        log(f"Executando consulta do faturamento de {formatar_data_br(data_inicio)} até {formatar_data_br(data_fim)}...")
        cur = conn.cursor()
        try:
            cur.execute(sql, {"data_inicio": data_inicio, "data_fim": data_fim})
            linhas = cur.fetchall()
            colunas = [desc[0] for desc in cur.description]
            df = pd.DataFrame(linhas, columns=colunas)
        finally:
            cur.close()
    finally:
        conn.close()

    if df.empty:
        log("Nenhum dado encontrado para o período informado.")
        return df

    for col in ["valor_servico", "valor_peca", "valor_total"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)

    if "data_emissao" in df.columns:
        df["data_emissao"] = pd.to_datetime(df["data_emissao"], errors="coerce")

    if "grupo_cliente" in df.columns:
        df["grupo_cliente"] = df["grupo_cliente"].fillna("SEM_INFORMACAO").map(corrigir_texto_ptbr)
    if "situacao" in df.columns:
        df["situacao"] = df["situacao"].fillna("SEM_INFORMACAO").map(corrigir_texto_ptbr).str.upper()
    if "situacao_operacional" in df.columns:
        df["situacao_operacional"] = df["situacao_operacional"].fillna("SEM_INFORMACAO").map(normalizar_situacao_operacional)

    return df


def buscar_faturamento_seguro(data_inicio: date, data_fim: date) -> pd.DataFrame:
    try:
        return buscar_faturamento(data_inicio, data_fim)
    except Exception as exc:
        log(f"Falha ao consultar faturamento de {formatar_data_br(data_inicio)} a {formatar_data_br(data_fim)}: {exc}")
        return pd.DataFrame()


def buscar_ultimo_periodo_com_dados(modo: str, data_referencia: date, limite_dias: int = 10) -> tuple[pd.DataFrame, date, date]:
    for deslocamento in range(1, limite_dias + 1):
        candidata = data_referencia - timedelta(days=deslocamento)
        inicio, fim = definir_periodo(modo, candidata)
        df = buscar_faturamento_seguro(inicio, fim)
        if not df.empty:
            return df, inicio, fim
    return pd.DataFrame(), data_referencia, data_referencia


def formatar_moeda(valor: float) -> str:
    texto = f"{valor:,.2f}"
    texto = texto.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {texto}"


def traduzir_situacao_fiscal(situacao: str) -> str:
    mapa = {
        "COM_NFS-E": "Nota de Serviço",
        "COM_NF-E": "Nota de Produto",
    }
    chave = corrigir_texto_ptbr(situacao).upper()
    return mapa.get(chave, corrigir_texto_ptbr(situacao))


def classificar_mix(linha: pd.Series) -> str:
    servico = float(linha.get("valor_servico", 0.0))
    peca = float(linha.get("valor_peca", 0.0))
    if servico > 0 and peca > 0:
        return "Mix de serviço e produto"
    if servico > 0:
        return "Predomínio de serviço"
    if peca > 0:
        return "Predomínio de produto"
    return "Sem faturamento"


def resumir_por_grupo(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df.copy()

    resumo = (
        df.groupby("grupo_cliente", dropna=False, as_index=False)[
            ["valor_servico", "valor_peca", "valor_total"]
        ]
        .sum()
        .sort_values("valor_total", ascending=False)
        .reset_index(drop=True)
    )
    total_geral = float(resumo["valor_total"].sum())
    resumo["percentual"] = (
        (resumo["valor_total"] / total_geral) * 100 if total_geral else 0.0
    ).round(2)
    resumo["mix"] = resumo.apply(classificar_mix, axis=1)
    return resumo


def resumir_situacoes(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df.copy()

    return (
        df.groupby(["grupo_cliente", "situacao"], dropna=False, as_index=False)[
            ["valor_servico", "valor_peca", "valor_total"]
        ]
        .sum()
        .sort_values(["grupo_cliente", "valor_total"], ascending=[True, False])
        .reset_index(drop=True)
    )


def resumir_status_financeiro(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df.copy()

    status = (
        df.groupby("situacao", dropna=False, as_index=False)[
            ["valor_servico", "valor_peca", "valor_total"]
        ]
        .sum()
        .sort_values("valor_total", ascending=False)
        .reset_index(drop=True)
    )
    total = float(status["valor_total"].sum())
    status["percentual"] = ((status["valor_total"] / total) * 100 if total else 0.0).round(2)
    return status


def resumir_situacoes_operacionais(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df.copy()

    resumo = (
        df.groupby(["grupo_cliente", "situacao_operacional"], dropna=False, as_index=False)[
            ["valor_servico", "valor_peca", "valor_total"]
        ]
        .sum()
        .sort_values(["grupo_cliente", "valor_total"], ascending=[True, False])
        .reset_index(drop=True)
    )
    return resumo


def resumir_operacional_por_grupo(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df.copy()

    base = (
        df.groupby(["grupo_cliente", "situacao_operacional"], dropna=False, as_index=False)["valor_total"]
        .sum()
    )
    pivot = (
        base.pivot(index="grupo_cliente", columns="situacao_operacional", values="valor_total")
        .fillna(0.0)
        .reset_index()
    )
    pivot.columns.name = None

    for coluna in ["Implantação", "Desmobilização", "Orçamentação"]:
        if coluna not in pivot.columns:
            pivot[coluna] = 0.0

    pivot["total_operacional"] = (
        pd.to_numeric(pivot["Implantação"], errors="coerce").fillna(0.0)
        + pd.to_numeric(pivot["Desmobilização"], errors="coerce").fillna(0.0)
        + pd.to_numeric(pivot["Orçamentação"], errors="coerce").fillna(0.0)
    )
    return pivot.sort_values("total_operacional", ascending=False).reset_index(drop=True)


def resumir_por_data(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df.copy()

    return (
        df.groupby("data_emissao", dropna=False, as_index=False)[
            ["valor_servico", "valor_peca", "valor_total"]
        ]
        .sum()
        .sort_values("data_emissao")
        .reset_index(drop=True)
    )


def montar_insights(
    resumo_grupo: pd.DataFrame,
    resumo_status: pd.DataFrame,
    modo: str,
    data_inicio: date,
    data_fim: date,
    resumo_data: pd.DataFrame | None = None,
    metas: list[dict[str, float | str]] | None = None,
) -> list[str]:
    if resumo_grupo.empty:
        return ["Não houve faturamento emitido no período."]

    total = float(resumo_grupo["valor_total"].sum())
    total_servico = float(resumo_grupo["valor_servico"].sum())
    total_peca = float(resumo_grupo["valor_peca"].sum())
    top1 = resumo_grupo.iloc[0]
    top3_total = float(resumo_grupo.head(3)["valor_total"].sum())
    concentracao = (top3_total / total * 100) if total else 0.0
    periodo_txt = (
        f"no dia {formatar_data_br(data_inicio)}"
        if modo == "diario"
        else f"na semana de {formatar_data_br(data_inicio)} a {formatar_data_br(data_fim)}"
    )
    base_fluxo = data_fim if modo == "semanal" else data_inicio

    mensagens = [
        (
            f"{top1['grupo_cliente']} liderou o faturamento {periodo_txt}, com "
            f"{formatar_moeda(float(top1['valor_total']))} e participação de "
            f"{float(top1['percentual']):.2f}% no volume total emitido."
        ),
        (
            f"No período, foram emitidos {formatar_moeda(total_servico)} em notas de serviço "
            f"e {formatar_moeda(total_peca)} em notas de produto."
        ),
        (
            f"Os três maiores grupos responderam por {concentracao:.2f}% do faturamento {periodo_txt}, "
            "o que evidencia a concentração da receita na carteira."
        ),
    ]

    if modo == "semanal" and resumo_data is not None and not resumo_data.empty:
        pico = resumo_data.sort_values("valor_total", ascending=False).iloc[0]
        mensagens.append(
            f"O maior volume da semana foi registrado em {formatar_data_br(pico['data_emissao'])}, "
            f"com {formatar_moeda(float(pico['valor_total']))} faturados."
        )

    if not resumo_status.empty:
        principal_status = resumo_status.iloc[0]
        mensagens.append(
            f"A composição fiscal predominante do período foi "
            f"{traduzir_situacao_fiscal(str(principal_status['situacao']))}, "
            f"somando {formatar_moeda(float(principal_status['valor_total']))}."
        )
    else:
        mensagens.append("Não houve classificação fiscal no período.")

    fluxo_data = formatar_data_br(base_fluxo + timedelta(days=10))
    mensagens.append(
        f"Como leitura rápida do fluxo de caixa, o volume emitido projeta "
        f"{formatar_moeda(total)} em entradas até {fluxo_data}, considerando o "
        "faturamento do período como referência."
    )

    if metas:
        for meta in metas:
            faltante = float(meta["faltante"])
            realizado_dia = float(meta.get("realizado_dia", 0.0))
            meta_diaria = float(meta.get("meta_diaria", 0.0))
            meta_esperada = float(meta.get("meta_esperada_ate_hoje", 0.0))
            desvio_ritmo = float(meta.get("desvio_ritmo", 0.0))
            projecao = float(meta.get("projecao_fechamento", 0.0))
            media_restante = float(meta.get("media_necessaria_restante", 0.0))
            complemento = (
                f"Restam {formatar_moeda(faltante)} para o objetivo, com necessidade média de {formatar_moeda(media_restante)} por dia útil restante."
                if faltante > 0
                else "A meta já foi superada no período."
            )
            ritmo = (
                f"Hoje, o grupo somou {formatar_moeda(realizado_dia)} frente a uma meta diária de {formatar_moeda(meta_diaria)}. "
                f"Até aqui, o esperado era {formatar_moeda(meta_esperada)}, com desvio de {formatar_moeda(abs(desvio_ritmo))} "
                f"{'acima' if desvio_ritmo >= 0 else 'abaixo'} do ritmo projetado."
            )
            mensagens.append(
                f"{meta['nome']}: {formatar_moeda(float(meta['realizado']))} realizados frente à "
                f"meta de {formatar_moeda(float(meta['meta']))}, com atingimento de "
                f"{float(meta['percentual']):.2f}%. Projeção de fechamento da semana em {formatar_moeda(projecao)}. {ritmo} {complemento}"
            )
    return mensagens


def montar_comentarios_clientes(
    resumo_grupo: pd.DataFrame,
    resumo_situacoes: pd.DataFrame,
    resumo_operacional: pd.DataFrame,
    modo: str,
) -> list[str]:
    comentarios: list[str] = []
    for _, linha in resumo_grupo.iterrows():
        grupo = str(linha["grupo_cliente"])
        subtotal = float(linha["valor_total"])
        servico = float(linha["valor_servico"])
        peca = float(linha["valor_peca"])
        percentual = float(linha["percentual"])

        situacoes_cliente = resumo_situacoes[resumo_situacoes["grupo_cliente"] == grupo]
        if situacoes_cliente.empty:
            situacao_txt = "sem composição fiscal consolidada"
        else:
            principal = situacoes_cliente.iloc[0]
            situacao_txt = (
                f"predomínio de {traduzir_situacao_fiscal(str(principal['situacao']))} "
                f"com {formatar_moeda(float(principal['valor_total']))}"
            )

        operacional_cliente = resumo_operacional[resumo_operacional["grupo_cliente"] == grupo]
        if operacional_cliente.empty:
            operacional_txt = "sem classificação operacional definida"
        else:
            partes = [
                f"{str(item['situacao_operacional'])}: {formatar_moeda(float(item['valor_total']))}"
                for _, item in operacional_cliente.iterrows()
            ]
            operacional_txt = ", ".join(partes)

        periodo_txt = "no dia" if modo == "diario" else "na semana"
        comentarios.append(
            f"{grupo}: faturou {formatar_moeda(subtotal)} {periodo_txt}, o equivalente a "
            f"{percentual:.2f}% do total emitido. Desse montante, {formatar_moeda(servico)} "
            f"vieram de notas de serviço e {formatar_moeda(peca)} de notas de produto, com "
            f"{situacao_txt}. No recorte operacional, o faturamento ficou distribuído em "
            f"{operacional_txt}."
        )
    return comentarios


def calcular_metas_semanais(
    resumo_grupo_semana: pd.DataFrame,
    inicio_semana: date,
    data_referencia: date,
    resumo_grupo_dia: pd.DataFrame | None = None,
) -> list[dict[str, float | str]]:
    if resumo_grupo_semana.empty:
        return []

    mapa = {
        str(linha["grupo_cliente"]).upper(): float(linha["valor_total"])
        for _, linha in resumo_grupo_semana.iterrows()
    }
    mapa_dia = {}
    if resumo_grupo_dia is not None and not resumo_grupo_dia.empty:
        mapa_dia = {
            str(linha["grupo_cliente"]).upper(): float(linha["valor_total"])
            for _, linha in resumo_grupo_dia.iterrows()
        }

    movida = mapa.get("GRUPO MOVIDA", 0.0)
    unidas = mapa.get("GRUPO UNIDAS", 0.0)
    ouro_verde = mapa.get("GRUPO OURO VERDE", 0.0)
    movida_dia = mapa_dia.get("GRUPO MOVIDA", 0.0)
    unidas_dia = mapa_dia.get("GRUPO UNIDAS", 0.0)
    ouro_verde_dia = mapa_dia.get("GRUPO OURO VERDE", 0.0)

    fim_semana = inicio_semana + timedelta(days=4)
    dias_uteis_semana = max(contar_dias_uteis(inicio_semana, fim_semana), 1)
    dias_uteis_decorridos = max(contar_dias_uteis(inicio_semana, min(data_referencia, fim_semana)), 1)
    dias_uteis_restantes = max(contar_dias_uteis(data_referencia + timedelta(days=1), fim_semana), 0)

    metas = [
        {
            "nome": "Meta semanal Movida",
            "grupo": "GRUPO MOVIDA",
            "meta": 40000.0,
            "realizado": movida,
            "realizado_dia": movida_dia,
        },
        {
            "nome": "Meta semanal Unidas + Ouro Verde",
            "grupo": "GRUPO UNIDAS + GRUPO OURO VERDE",
            "meta": 40000.0,
            "realizado": unidas + ouro_verde,
            "realizado_dia": unidas_dia + ouro_verde_dia,
        },
    ]

    for item in metas:
        realizado = float(item["realizado"])
        meta = float(item["meta"])
        realizado_dia = float(item["realizado_dia"])
        meta_diaria = (meta / dias_uteis_semana) if dias_uteis_semana else meta
        meta_esperada = (meta / dias_uteis_semana) * dias_uteis_decorridos if dias_uteis_semana else meta
        item["faltante"] = max(meta - realizado, 0.0)
        item["excedente"] = max(realizado - meta, 0.0)
        item["percentual"] = round((realizado / meta) * 100, 2) if meta else 0.0
        item["meta_diaria"] = meta_diaria
        item["meta_esperada_ate_hoje"] = meta_esperada
        item["desvio_ritmo"] = realizado - meta_esperada
        item["media_necessaria_restante"] = (item["faltante"] / dias_uteis_restantes) if dias_uteis_restantes else item["faltante"]
        item["media_realizada_por_dia_util"] = realizado / dias_uteis_decorridos if dias_uteis_decorridos else realizado
        item["projecao_fechamento"] = item["media_realizada_por_dia_util"] * dias_uteis_semana
        item["dias_uteis_semana"] = dias_uteis_semana
        item["dias_uteis_decorridos"] = dias_uteis_decorridos
        item["dias_uteis_restantes"] = dias_uteis_restantes
        item["percentual_dia_na_meta"] = round((realizado_dia / meta_diaria) * 100, 2) if meta_diaria else 0.0
    return metas


def renderizar_cards(cards: list[tuple[str, str, str]]) -> str:
    return "".join(
        "<div class='card'>"
        f"<div class='card-title'>{escape(titulo)}</div>"
        f"<div class='card-value'>{escape(valor)}</div>"
        f"<div class='card-note'>{escape(detalhe)}</div>"
        "</div>"
        for titulo, valor, detalhe in cards
    )


def montar_cards_metas_html(metas: list[dict[str, float | str]]) -> str:
    if not metas:
        return "<p class='muted'>As metas semanais são exibidas automaticamente a partir do consolidado da semana.</p>"

    cards = []
    for item in metas:
        percentual = float(item["percentual"])
        faltante = float(item["faltante"])
        detalhe = (
            f"Meta semanal de {formatar_moeda(float(item['meta']))}. "
            f"Atingimento de {percentual:.2f}%. "
            f"{'Faltam ' + formatar_moeda(faltante) + ' para o objetivo.' if faltante > 0 else 'Objetivo semanal superado.'}"
        )
        cards.append((str(item["nome"]), formatar_moeda(float(item["realizado"])), detalhe))
    return f"<div class='cards cards-compact'>{renderizar_cards(cards)}</div>"


def montar_cards_metas_ritmo_html(metas: list[dict[str, float | str]]) -> str:
    if not metas:
        return "<p class='muted'>As metas semanais são exibidas automaticamente a partir do consolidado da semana.</p>"

    cards = []
    for item in metas:
        percentual = float(item["percentual"])
        faltante = float(item["faltante"])
        realizado_dia = float(item.get("realizado_dia", 0.0))
        meta_esperada = float(item.get("meta_esperada_ate_hoje", 0.0))
        desvio_ritmo = float(item.get("desvio_ritmo", 0.0))
        media_restante = float(item.get("media_necessaria_restante", 0.0))
        media_realizada = float(item.get("media_realizada_por_dia_util", 0.0))
        dias_decorridos = int(item.get("dias_uteis_decorridos", 0))
        dias_restantes = int(item.get("dias_uteis_restantes", 0))
        ritmo_txt = (
            f"Acima do ritmo esperado em {formatar_moeda(abs(desvio_ritmo))}."
            if desvio_ritmo >= 0
            else f"Abaixo do ritmo esperado em {formatar_moeda(abs(desvio_ritmo))}."
        )
        detalhe = (
            f"Meta semanal de {formatar_moeda(float(item['meta']))}. "
            f"No dia, o grupo entregou {formatar_moeda(realizado_dia)}. "
            f"Até agora, acumula {formatar_moeda(float(item['realizado']))} e atingiu {percentual:.2f}% da meta. "
            f"Para este ponto da semana, o esperado era {formatar_moeda(meta_esperada)}. {ritmo_txt} "
            f"Dias úteis decorridos: {dias_decorridos}. Dias úteis restantes: {dias_restantes}. "
            f"{'Faltam ' + formatar_moeda(faltante) + ' para o objetivo, com média necessária de ' + formatar_moeda(media_restante) + ' por dia útil restante.' if faltante > 0 else 'Objetivo semanal superado.'} "
            f"Média realizada até aqui: {formatar_moeda(media_realizada)} por dia útil."
        )
        cards.append((str(item["nome"]), formatar_moeda(float(item["realizado"])), detalhe))
    return f"<div class='cards cards-compact'>{renderizar_cards(cards)}</div>"


def montar_cards_metas_diarias_html(metas: list[dict[str, float | str]]) -> str:
    if not metas:
        return "<p class='muted'>As metas semanais são exibidas automaticamente a partir do consolidado da semana.</p>"

    cards_html: list[str] = []
    for item in metas:
        nome = str(item["nome"])
        meta = float(item["meta"])
        realizado = float(item["realizado"])
        realizado_dia = float(item.get("realizado_dia", 0.0))
        meta_diaria = float(item.get("meta_diaria", 0.0))
        meta_esperada = float(item.get("meta_esperada_ate_hoje", 0.0))
        faltante = float(item["faltante"])
        percentual = float(item["percentual"])
        percentual_dia = float(item.get("percentual_dia_na_meta", 0.0))
        desvio_ritmo = float(item.get("desvio_ritmo", 0.0))
        projecao = float(item.get("projecao_fechamento", 0.0))
        media_restante = float(item.get("media_necessaria_restante", 0.0))
        dias_decorridos = int(item.get("dias_uteis_decorridos", 0))
        dias_restantes = int(item.get("dias_uteis_restantes", 0))

        if desvio_ritmo >= 0 and percentual_dia >= 100:
            status = "No ritmo ideal"
            classe = "meta-ok"
        elif desvio_ritmo >= -meta_diaria * 0.25:
            status = "Ponto de atenção"
            classe = "meta-warn"
        else:
            status = "Abaixo do esperado"
            classe = "meta-alert"

        frase = (
            f"{nome} acumula {formatar_moeda(realizado)} na semana, o equivalente a {percentual:.2f}% da meta semanal. "
            f"No dia, entregou {formatar_moeda(realizado_dia)} frente a uma meta diária de {formatar_moeda(meta_diaria)}. "
            f"Até este momento da semana, o esperado era {formatar_moeda(meta_esperada)}."
        )
        if faltante > 0:
            frase += (
                f" Restam {formatar_moeda(faltante)} para o objetivo, com necessidade média de "
                f"{formatar_moeda(media_restante)} por dia útil restante."
            )
        else:
            frase += " A meta semanal já foi superada."

        cards_html.append(
            "<div class='meta-card'>"
            f"<div class='meta-top'><h3>{escape(nome)}</h3><span class='meta-badge {classe}'>{escape(status)}</span></div>"
            "<div class='meta-grid'>"
            f"<div class='meta-mini'><strong>Meta semanal</strong><span>{formatar_moeda(meta)}</span></div>"
            f"<div class='meta-mini'><strong>Meta diária</strong><span>{formatar_moeda(meta_diaria)}</span></div>"
            f"<div class='meta-mini'><strong>Realizado no dia</strong><span>{formatar_moeda(realizado_dia)}</span></div>"
            f"<div class='meta-mini'><strong>Acumulado na semana</strong><span>{formatar_moeda(realizado)}</span></div>"
            f"<div class='meta-mini'><strong>Esperado até hoje</strong><span>{formatar_moeda(meta_esperada)}</span></div>"
            f"<div class='meta-mini'><strong>Projeção de fechamento</strong><span>{formatar_moeda(projecao)}</span></div>"
            "</div>"
            "<div class='meta-bars'>"
            f"<div class='meta-line'><span>Semana</span><strong>{percentual:.2f}% da meta</strong></div>"
            f"<div class='meta-line'><span>Dia</span><strong>{percentual_dia:.2f}% da meta diária</strong></div>"
            f"<div class='meta-line'><span>Desvio de ritmo</span><strong>{formatar_moeda(desvio_ritmo)}</strong></div>"
            f"<div class='meta-line'><span>Dias úteis</span><strong>{dias_decorridos} decorridos | {dias_restantes} restantes</strong></div>"
            "</div>"
            f"<p class='meta-text'>{escape(frase)}</p>"
            "</div>"
        )
    return "<div class='meta-grid-main'>" + "".join(cards_html) + "</div>"


def montar_cards_metas_diario_html_v2(metas: list[dict[str, float | str]], data_referencia: date) -> str:
    if not metas:
        return "<p class='muted'>As metas diárias são exibidas automaticamente a partir do consolidado da semana.</p>"

    cards_html: list[str] = []
    observacao = ""
    if data_referencia.weekday() == 4:
        observacao = (
            "<p class='meta-note-global'>Na sexta-feira, o comparativo considera 100% da meta semanal, "
            "por se tratar do fechamento do ciclo útil da semana.</p>"
        )

    for item in metas:
        nome = str(item["nome"])
        meta = float(item["meta"])
        realizado = float(item["realizado"])
        realizado_dia = float(item.get("realizado_dia", 0.0))
        meta_diaria = float(item.get("meta_diaria", 0.0))
        meta_esperada = float(item.get("meta_esperada_ate_hoje", 0.0))
        faltante = float(item["faltante"])
        percentual = float(item["percentual"])
        percentual_dia = float(item.get("percentual_dia_na_meta", 0.0))
        desvio_ritmo = float(item.get("desvio_ritmo", 0.0))
        projecao = float(item.get("projecao_fechamento", 0.0))
        media_restante = float(item.get("media_necessaria_restante", 0.0))
        dias_decorridos = int(item.get("dias_uteis_decorridos", 0))
        dias_restantes = int(item.get("dias_uteis_restantes", 0))

        if desvio_ritmo >= 0 and percentual_dia >= 100:
            status = "No ritmo ideal"
            classe = "meta-ok"
        elif desvio_ritmo >= -meta_diaria * 0.25:
            status = "Ponto de atenção"
            classe = "meta-warn"
        else:
            status = "Abaixo do esperado"
            classe = "meta-alert"

        frase = (
            f"{nome} registrou {formatar_moeda(realizado_dia)} no dia, diante de uma meta diária ideal de {formatar_moeda(meta_diaria)}. "
            f"Na semana, acumula {formatar_moeda(realizado)}, enquanto o esperado até hoje era {formatar_moeda(meta_esperada)}."
        )
        if faltante > 0:
            frase += (
                f" Restam {formatar_moeda(faltante)} para o fechamento da meta semanal, com necessidade média de "
                f"{formatar_moeda(media_restante)} por dia útil restante."
            )
        else:
            frase += " A meta semanal já foi superada."

        cards_html.append(
            "<div class='meta-card'>"
            f"<div class='meta-top'><h3>{escape(nome)}</h3><span class='meta-badge {classe}'>{escape(status)}</span></div>"
            "<div class='meta-grid'>"
            f"<div class='meta-mini'><strong>Meta semanal</strong><span>{formatar_moeda(meta)}</span></div>"
            f"<div class='meta-mini'><strong>Meta diária ideal</strong><span>{formatar_moeda(meta_diaria)}</span></div>"
            f"<div class='meta-mini'><strong>Realizado no dia</strong><span>{formatar_moeda(realizado_dia)}</span></div>"
            f"<div class='meta-mini'><strong>Acumulado da semana até hoje</strong><span>{formatar_moeda(realizado)}</span></div>"
            f"<div class='meta-mini'><strong>Esperado até hoje</strong><span>{formatar_moeda(meta_esperada)}</span></div>"
            f"<div class='meta-mini'><strong>Saldo para fechar a semana</strong><span>{formatar_moeda(faltante)}</span></div>"
            "</div>"
            "<div class='meta-bars'>"
            f"<div class='meta-line'><span>Meta semanal</span><strong>{percentual:.2f}% concluída</strong></div>"
            f"<div class='meta-line'><span>Meta diária</span><strong>{percentual_dia:.2f}% entregue no dia</strong></div>"
            f"<div class='meta-line'><span>Desvio de ritmo</span><strong>{formatar_moeda(desvio_ritmo)}</strong></div>"
            f"<div class='meta-line'><span>Projeção de fechamento</span><strong>{formatar_moeda(projecao)}</strong></div>"
            f"<div class='meta-line'><span>Dias úteis</span><strong>{dias_decorridos} decorridos | {dias_restantes} restantes</strong></div>"
            "</div>"
            f"<p class='meta-text'>{escape(frase)}</p>"
            "</div>"
        )
    return observacao + "<div class='meta-grid-main'>" + "".join(cards_html) + "</div>"


def montar_cards_metas_semanal_html_v2(metas: list[dict[str, float | str]]) -> str:
    if not metas:
        return "<p class='muted'>As metas semanais são exibidas automaticamente a partir do consolidado da semana.</p>"

    cards_html: list[str] = []
    for item in metas:
        nome = str(item["nome"])
        meta = float(item["meta"])
        realizado = float(item["realizado"])
        faltante = float(item["faltante"])
        excedente = float(item.get("excedente", 0.0))
        percentual = float(item["percentual"])
        projecao = float(item.get("projecao_fechamento", realizado))

        if percentual >= 100:
            status = "Meta superada"
            classe = "meta-ok"
        elif percentual >= 90:
            status = "Próxima do objetivo"
            classe = "meta-warn"
        else:
            status = "Abaixo da meta"
            classe = "meta-alert"

        frase = (
            f"{nome} encerrou o período com {formatar_moeda(realizado)}, equivalente a {percentual:.2f}% da meta semanal. "
        )
        if faltante > 0:
            frase += f"Faltaram {formatar_moeda(faltante)} para o objetivo."
        else:
            frase += f"Superou a meta em {formatar_moeda(excedente)}."

        cards_html.append(
            "<div class='meta-card'>"
            f"<div class='meta-top'><h3>{escape(nome)}</h3><span class='meta-badge {classe}'>{escape(status)}</span></div>"
            "<div class='meta-grid'>"
            f"<div class='meta-mini'><strong>Meta semanal</strong><span>{formatar_moeda(meta)}</span></div>"
            f"<div class='meta-mini'><strong>Realizado final</strong><span>{formatar_moeda(realizado)}</span></div>"
            f"<div class='meta-mini'><strong>Percentual atingido</strong><span>{percentual:.2f}%</span></div>"
            f"<div class='meta-mini'><strong>Saldo ou excedente</strong><span>{formatar_moeda(excedente if excedente > 0 else faltante)}</span></div>"
            f"<div class='meta-mini'><strong>Projeção consolidada</strong><span>{formatar_moeda(projecao)}</span></div>"
            f"<div class='meta-mini'><strong>Status</strong><span>{escape(status)}</span></div>"
            "</div>"
            f"<p class='meta-text'>{escape(frase)}</p>"
            "</div>"
        )
    return "<div class='meta-grid-main'>" + "".join(cards_html) + "</div>"


def montar_cards_metas_diario_html_v3(metas: list[dict[str, float | str]], data_referencia: date) -> str:
    if not metas:
        return "<p class='muted'>As metas diárias são exibidas automaticamente a partir do consolidado da semana.</p>"

    observacao = ""
    if data_referencia.weekday() == 4:
        observacao = (
            "<p class='meta-note-global'>Na sexta-feira, o comparativo considera 100% da meta semanal, "
            "por se tratar do fechamento do ciclo útil da semana.</p>"
        )

    cards_html: list[str] = []
    for item in metas:
        nome = str(item["nome"])
        meta = float(item["meta"])
        realizado = float(item["realizado"])
        realizado_dia = float(item.get("realizado_dia", 0.0))
        meta_diaria = float(item.get("meta_diaria", 0.0))
        meta_esperada = float(item.get("meta_esperada_ate_hoje", 0.0))
        faltante = float(item["faltante"])
        percentual = float(item["percentual"])
        percentual_dia = float(item.get("percentual_dia_na_meta", 0.0))
        desvio_ritmo = float(item.get("desvio_ritmo", 0.0))
        projecao = float(item.get("projecao_fechamento", 0.0))
        media_restante = float(item.get("media_necessaria_restante", 0.0))
        dias_decorridos = int(item.get("dias_uteis_decorridos", 0))
        dias_restantes = int(item.get("dias_uteis_restantes", 0))
        percentual_semana_barra = max(0.0, min(percentual, 100.0))
        percentual_dia_barra = max(0.0, min(percentual_dia, 100.0))

        if desvio_ritmo >= 0 and percentual_dia >= 100:
            status = "No ritmo ideal"
            classe = "meta-ok"
        elif desvio_ritmo >= -meta_diaria * 0.25:
            status = "Ponto de atenção"
            classe = "meta-warn"
        else:
            status = "Abaixo do esperado"
            classe = "meta-alert"

        desvio_txt = (
            f"{formatar_moeda(abs(desvio_ritmo))} acima do esperado"
            if desvio_ritmo >= 0
            else f"{formatar_moeda(abs(desvio_ritmo))} abaixo do esperado"
        )

        frase = (
            f"{nome} registrou {formatar_moeda(realizado_dia)} no dia, frente a uma meta diária ideal de {formatar_moeda(meta_diaria)}. "
            f"Na semana, acumula {formatar_moeda(realizado)}, enquanto o esperado até hoje era {formatar_moeda(meta_esperada)}. "
            f"O ritmo atual está {desvio_txt}."
        )
        if faltante > 0:
            frase += (
                f" Restam {formatar_moeda(faltante)} para o fechamento da meta semanal, com necessidade média de "
                f"{formatar_moeda(media_restante)} por dia útil restante."
            )
        else:
            frase += " A meta semanal já foi superada."

        cards_html.append(
            "<div class='meta-card'>"
            f"<div class='meta-top'><h3>{escape(nome)}</h3><span class='meta-badge {classe}'>{escape(status)}</span></div>"
            "<div class='meta-grid'>"
            f"<div class='meta-mini'><strong>Meta semanal</strong><span>{formatar_moeda(meta)}</span></div>"
            f"<div class='meta-mini'><strong>Meta diária ideal</strong><span>{formatar_moeda(meta_diaria)}</span></div>"
            f"<div class='meta-mini'><strong>Realizado no dia</strong><span>{formatar_moeda(realizado_dia)}</span></div>"
            f"<div class='meta-mini'><strong>Acumulado da semana até hoje</strong><span>{formatar_moeda(realizado)}</span></div>"
            f"<div class='meta-mini'><strong>Esperado até hoje</strong><span>{formatar_moeda(meta_esperada)}</span></div>"
            f"<div class='meta-mini'><strong>Saldo para fechar a semana</strong><span>{formatar_moeda(faltante)}</span></div>"
            "</div>"
            "<div class='meta-bars'>"
            f"<div class='meta-line'><span>Meta semanal</span><strong>{percentual:.2f}% concluída</strong></div>"
            f"<div class='meta-progress'><div class='meta-progress-bar {classe}' style='width:{percentual_semana_barra:.2f}%'></div></div>"
            f"<div class='meta-line'><span>Meta diária</span><strong>{percentual_dia:.2f}% entregue no dia</strong></div>"
            f"<div class='meta-progress'><div class='meta-progress-bar {classe}' style='width:{percentual_dia_barra:.2f}%'></div></div>"
            f"<div class='meta-line'><span>Desvio de ritmo</span><strong>{escape(desvio_txt)}</strong></div>"
            f"<div class='meta-line'><span>Projeção de fechamento</span><strong>{formatar_moeda(projecao)}</strong></div>"
            f"<div class='meta-line'><span>Dias úteis</span><strong>{dias_decorridos} decorridos | {dias_restantes} restantes</strong></div>"
            "</div>"
            f"<p class='meta-text'>{escape(frase)}</p>"
            "</div>"
        )
    return observacao + "<div class='meta-grid-main'>" + "".join(cards_html) + "</div>"


def montar_cards_clientes_html(
    resumo_grupo: pd.DataFrame,
    resumo_situacoes: pd.DataFrame,
    resumo_operacional: pd.DataFrame,
) -> str:
    if resumo_grupo.empty:
        return "<p class='muted'>Não há grupos com faturamento no período.</p>"

    blocos: list[str] = []
    for _, linha in resumo_grupo.iterrows():
        grupo = str(linha["grupo_cliente"])
        subtotal = float(linha["valor_total"])
        servico = float(linha["valor_servico"])
        peca = float(linha["valor_peca"])
        percentual = float(linha["percentual"])

        situacoes_cliente = resumo_situacoes[resumo_situacoes["grupo_cliente"] == grupo]
        situacao_txt = "Sem composição fiscal predominante."
        if not situacoes_cliente.empty:
            principal = situacoes_cliente.iloc[0]
            situacao_txt = (
                f"Predomínio de {traduzir_situacao_fiscal(str(principal['situacao']))} "
                f"com {formatar_moeda(float(principal['valor_total']))}."
            )

        operacional_cliente = resumo_operacional[resumo_operacional["grupo_cliente"] == grupo]
        if operacional_cliente.empty:
            operacional_txt = "Sem classificação operacional."
        else:
            operacional_txt = " | ".join(
                f"{str(item['situacao_operacional'])}: {formatar_moeda(float(item['valor_total']))}"
                for _, item in operacional_cliente.iterrows()
            )

        blocos.append(
            "<div class='client-card'>"
            f"<div class='client-header'><h3>{escape(grupo)}</h3><span>{percentual:.2f}% do total</span></div>"
            f"<div class='client-total'>{formatar_moeda(subtotal)}</div>"
            "<div class='client-split'>"
            f"<div><strong>Notas de Serviço</strong><span>{formatar_moeda(servico)}</span></div>"
            f"<div><strong>Notas de Produto</strong><span>{formatar_moeda(peca)}</span></div>"
            "</div>"
            f"<p>{escape(situacao_txt)}</p>"
            f"<p><strong>Operacional:</strong> {escape(operacional_txt)}</p>"
            "</div>"
        )
    return "<div class='client-grid'>" + "".join(blocos) + "</div>"


def montar_cards_operacionais_html(resumo_operacional: pd.DataFrame) -> str:
    if resumo_operacional.empty:
        return "<p class='muted'>Não houve situação operacional consolidada no período.</p>"

    blocos: list[str] = []
    for grupo, grupo_df in resumo_operacional.groupby("grupo_cliente", dropna=False):
        total = float(pd.to_numeric(grupo_df["valor_total"], errors="coerce").fillna(0.0).sum())
        linhas_lista: list[str] = []
        for _, item in grupo_df.sort_values("valor_total", ascending=False).iterrows():
            situacao = str(item["situacao_operacional"])
            valor_total = float(item["valor_total"])
            valor_servico = float(item.get("valor_servico", 0.0))
            valor_produto = float(item.get("valor_peca", 0.0))

            detalhe_tipo = ""
            if situacao.upper() == "ORÇAMENTAÇÃO":
                detalhe_tipo = (
                    "<div class='oper-subline'>"
                    f"<span>Serviço: {formatar_moeda(valor_servico)}</span>"
                    f"<span>Produto: {formatar_moeda(valor_produto)}</span>"
                    "</div>"
                )

            linhas_lista.append(
                "<div class='oper-line-block'>"
                "<div class='oper-line'>"
                f"<span>{escape(situacao)}</span>"
                f"<strong>{formatar_moeda(valor_total)}</strong>"
                "</div>"
                f"{detalhe_tipo}"
                "</div>"
            )
        linhas = "".join(linhas_lista)
        blocos.append(
            "<div class='oper-card'>"
            f"<div class='oper-card-header'><h3>{escape(str(grupo))}</h3><span>{formatar_moeda(total)}</span></div>"
            f"{linhas}"
            "</div>"
        )
    return "<div class='oper-grid'>" + "".join(blocos) + "</div>"


def _polar_to_cartesian(cx: float, cy: float, raio: float, angulo: float) -> tuple[float, float]:
    return (cx + raio * cos(angulo), cy + raio * sin(angulo))


def _descrever_fatia(cx: float, cy: float, raio: float, inicio: float, fim: float) -> str:
    x1, y1 = _polar_to_cartesian(cx, cy, raio, inicio)
    x2, y2 = _polar_to_cartesian(cx, cy, raio, fim)
    arco_maior = 1 if (fim - inicio) % (2 * pi) > pi else 0
    return (
        f"M {cx:.2f} {cy:.2f} "
        f"L {x1:.2f} {y1:.2f} "
        f"A {raio:.2f} {raio:.2f} 0 {arco_maior} 1 {x2:.2f} {y2:.2f} Z"
    )


def gerar_grafico_pizza(resumo_grupo: pd.DataFrame, subtitulo: str, sufixo_arquivo: str) -> Path | None:
    if resumo_grupo.empty:
        return None

    dados = resumo_grupo[resumo_grupo["valor_total"] > 0].copy()
    if dados.empty:
        return None

    total = float(dados["valor_total"].sum())
    altura = max(560, 180 + len(dados) * 38)
    cx, cy, raio = 250.0, 280.0, 170.0
    cores = [
        "#0B6E4F", "#F4A259", "#5B8E7D", "#BC4B51", "#3A86FF",
        "#6C757D", "#FFB703", "#2A9D8F", "#E76F51", "#8D99AE",
        "#264653", "#43AA8B", "#577590", "#F28482", "#84A59D",
    ]

    angulo_atual = -pi / 2
    fatias_svg: list[str] = []
    legenda_svg: list[str] = []

    for idx, (_, linha) in enumerate(dados.iterrows()):
        valor = float(linha["valor_total"])
        percentual = (valor / total) if total else 0.0
        angulo_fim = angulo_atual + (2 * pi * percentual)
        cor = cores[idx % len(cores)]
        grupo = escape(str(linha["grupo_cliente"]))

        if percentual >= 0.999999:
            fatias_svg.append(f'<circle cx="{cx}" cy="{cy}" r="{raio}" fill="{cor}" />')
        else:
            caminho = _descrever_fatia(cx, cy, raio, angulo_atual, angulo_fim)
            fatias_svg.append(f'<path d="{caminho}" fill="{cor}" stroke="#ffffff" stroke-width="1.8" />')

        legenda_y = 96 + (idx * 34)
        legenda_svg.append(
            f'<rect x="500" y="{legenda_y}" width="18" height="18" rx="4" fill="{cor}" />'
            f'<text x="526" y="{legenda_y + 14}" font-size="16" font-weight="700" fill="#0f172a">{grupo}</text>'
            f'<text x="526" y="{legenda_y + 34}" font-size="15" fill="#334155">{formatar_moeda(valor)} | {percentual * 100:.1f}%</text>'
        )
        angulo_atual = angulo_fim

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="980" height="{altura}" viewBox="0 0 980 {altura}">
<rect width="100%" height="100%" fill="#f8fafc"/>
<text x="34" y="40" font-size="28" font-weight="700" fill="#0f172a">Faturamento por Grupo de Cliente</text>
<text x="34" y="66" font-size="15" fill="#475569">{escape(subtitulo)} | Total: {formatar_moeda(total)}</text>
<circle cx="{cx}" cy="{cy}" r="{raio}" fill="#e2e8f0"/>
{''.join(fatias_svg)}
<circle cx="{cx}" cy="{cy}" r="78" fill="#f8fafc"/>
<text x="{cx}" y="{cy - 6}" text-anchor="middle" font-size="15" fill="#64748b">Total</text>
<text x="{cx}" y="{cy + 18}" text-anchor="middle" font-size="21" font-weight="700" fill="#0f172a">{formatar_moeda(total)}</text>
{''.join(legenda_svg)}
</svg>"""

    caminho = GRAFICOS_DIR / f"faturamento_grupo_pizza_{sufixo_arquivo}.svg"
    caminho.write_text(svg, encoding="utf-8")
    return caminho


def montar_html_relatorio(
    resumo_grupo: pd.DataFrame,
    resumo_situacoes: pd.DataFrame,
    resumo_status: pd.DataFrame,
    resumo_operacional: pd.DataFrame,
    operacional_por_grupo: pd.DataFrame,
    insights: list[str],
    comentarios_clientes: list[str],
    titulo_relatorio: str,
    subtitulo_relatorio: str,
    cards_extra: list[tuple[str, str]] | None = None,
    resumo_data: pd.DataFrame | None = None,
    metas: list[dict[str, float | str]] | None = None,
    grafico_svg: str | None = None,
    layout: str = "padrao",
    modo: str = "diario",
    data_referencia_meta: date | None = None,
) -> str:
    total_geral = float(resumo_grupo["valor_total"].sum()) if not resumo_grupo.empty else 0.0
    total_servico = float(resumo_grupo["valor_servico"].sum()) if not resumo_grupo.empty else 0.0
    total_peca = float(resumo_grupo["valor_peca"].sum()) if not resumo_grupo.empty else 0.0
    qtd_grupos = int(len(resumo_grupo.index))
    principal = str(resumo_grupo.iloc[0]["grupo_cliente"]) if not resumo_grupo.empty else "-"

    cards = [
        ("Faturamento", formatar_moeda(total_geral), "Volume emitido no período"),
        ("Serviço", formatar_moeda(total_servico), "Origem NFS-e"),
        ("Produto", formatar_moeda(total_peca), "Origem NF-e"),
        ("Grupos ativos", str(qtd_grupos), "Clientes com faturamento"),
        ("Principal grupo", principal, "Maior participação no período"),
    ]
    if cards_extra:
        cards.extend((titulo, valor, "Indicador complementar") for titulo, valor in cards_extra)

    cards_html = renderizar_cards(cards)

    tabela_grupo = "".join(
        "<tr>"
        f"<td>{escape(str(linha['grupo_cliente']))}</td>"
        f"<td>{formatar_moeda(float(linha['valor_servico']))}</td>"
        f"<td>{formatar_moeda(float(linha['valor_peca']))}</td>"
        f"<td>{formatar_moeda(float(linha['valor_total']))}</td>"
        f"<td>{float(linha['percentual']):.2f}%</td>"
        f"<td>{escape(str(linha['mix']))}</td>"
        "</tr>"
        for _, linha in resumo_grupo.iterrows()
    )

    tabela_status = "".join(
        "<tr>"
        f"<td>{escape(traduzir_situacao_fiscal(str(linha['situacao'])))}</td>"
        f"<td>{formatar_moeda(float(linha['valor_servico']))}</td>"
        f"<td>{formatar_moeda(float(linha['valor_peca']))}</td>"
        f"<td>{formatar_moeda(float(linha['valor_total']))}</td>"
        f"<td>{float(linha['percentual']):.2f}%</td>"
        "</tr>"
        for _, linha in resumo_status.iterrows()
    )

    tabela_operacional_grupo = "".join(
        "<tr>"
        f"<td>{escape(str(linha['grupo_cliente']))}</td>"
        f"<td>{formatar_moeda(float(linha.get('Implantação', 0.0)))}</td>"
        f"<td>{formatar_moeda(float(linha.get('Desmobilização', 0.0)))}</td>"
        f"<td>{formatar_moeda(float(linha.get('Orçamentação', 0.0)))}</td>"
        f"<td>{formatar_moeda(float(linha.get('total_operacional', 0.0)))}</td>"
        "</tr>"
        for _, linha in operacional_por_grupo.iterrows()
    )

    insights_html = "".join(f"<li>{escape(item)}</li>" for item in insights)
    clientes_html = "".join(f"<li>{escape(item)}</li>" for item in comentarios_clientes)
    clientes_cards_html = montar_cards_clientes_html(resumo_grupo, resumo_situacoes, resumo_operacional)
    operacionais_cards_html = montar_cards_operacionais_html(resumo_operacional)
    if modo == "semanal":
        metas_html = montar_cards_metas_semanal_html_v2(metas or [])
    else:
        metas_html = montar_cards_metas_diario_html_v3(metas or [], data_referencia_meta or datetime.now().date())
    grafico_html = grafico_svg if grafico_svg else "<p class='muted'>Gráfico indisponível para o período.</p>"
    logo_data_uri = carregar_logo_data_uri()
    logo_html = (
        f"<img class=\"hero-logo\" src=\"{logo_data_uri}\" alt=\"Logo Rede Service\">"
        if logo_data_uri
        else ""
    )

    tabela_operacional_grupo_mobile = "".join(
        "<div class='mobile-table-card'>"
        f"<div class='mobile-table-title'>{escape(str(linha['grupo_cliente']))}</div>"
        "<div class='mobile-table-list'>"
        f"<div><span>Implantação</span><strong>{formatar_moeda(float(linha.get('Implantação', 0.0)))}</strong></div>"
        f"<div><span>Desmobilização</span><strong>{formatar_moeda(float(linha.get('Desmobilização', 0.0)))}</strong></div>"
        f"<div><span>Orçamentação</span><strong>{formatar_moeda(float(linha.get('Orçamentação', 0.0)))}</strong></div>"
        f"<div><span>Total</span><strong>{formatar_moeda(float(linha.get('total_operacional', 0.0)))}</strong></div>"
        "</div>"
        "</div>"
        for _, linha in operacional_por_grupo.iterrows()
    )

    tabela_grupo_mobile = "".join(
        "<div class='mobile-table-card'>"
        f"<div class='mobile-table-title'>{escape(str(linha['grupo_cliente']))}</div>"
        "<div class='mobile-table-list'>"
        f"<div><span>Serviço</span><strong>{formatar_moeda(float(linha['valor_servico']))}</strong></div>"
        f"<div><span>Produto</span><strong>{formatar_moeda(float(linha['valor_peca']))}</strong></div>"
        f"<div><span>Total</span><strong>{formatar_moeda(float(linha['valor_total']))}</strong></div>"
        f"<div><span>Participação</span><strong>{float(linha['percentual']):.2f}%</strong></div>"
        f"<div><span>Perfil</span><strong>{escape(str(linha['mix']))}</strong></div>"
        "</div>"
        "</div>"
        for _, linha in resumo_grupo.iterrows()
    )

    tabela_status_mobile = "".join(
        "<div class='mobile-table-card'>"
        f"<div class='mobile-table-title'>{escape(traduzir_situacao_fiscal(str(linha['situacao'])))}</div>"
        "<div class='mobile-table-list'>"
        f"<div><span>Serviço</span><strong>{formatar_moeda(float(linha['valor_servico']))}</strong></div>"
        f"<div><span>Produto</span><strong>{formatar_moeda(float(linha['valor_peca']))}</strong></div>"
        f"<div><span>Total</span><strong>{formatar_moeda(float(linha['valor_total']))}</strong></div>"
        f"<div><span>Participação</span><strong>{float(linha['percentual']):.2f}%</strong></div>"
        "</div>"
        "</div>"
        for _, linha in resumo_status.iterrows()
    )

    resumo_data_html = ""
    if resumo_data is not None and not resumo_data.empty:
        linhas_data = "".join(
            "<tr>"
            f"<td>{formatar_data_br(linha['data_emissao'])}</td>"
            f"<td>{formatar_moeda(float(linha['valor_servico']))}</td>"
            f"<td>{formatar_moeda(float(linha['valor_peca']))}</td>"
            f"<td>{formatar_moeda(float(linha['valor_total']))}</td>"
            "</tr>"
            for _, linha in resumo_data.iterrows()
        )
        linhas_data_mobile = "".join(
            "<div class='mobile-table-card'>"
            f"<div class='mobile-table-title'>{formatar_data_br(linha['data_emissao'])}</div>"
            "<div class='mobile-table-list'>"
            f"<div><span>Serviço</span><strong>{formatar_moeda(float(linha['valor_servico']))}</strong></div>"
            f"<div><span>Produto</span><strong>{formatar_moeda(float(linha['valor_peca']))}</strong></div>"
            f"<div><span>Total</span><strong>{formatar_moeda(float(linha['valor_total']))}</strong></div>"
            "</div>"
            "</div>"
            for _, linha in resumo_data.iterrows()
        )
        resumo_data_html = f"""
    <div class="section">
      <h2>Resumo por Data</h2>
      <div class="desktop-only table-wrap">
        <table>
          <thead>
            <tr>
              <th>Data</th>
              <th>Serviço</th>
              <th>Produto</th>
              <th>Total</th>
            </tr>
          </thead>
          <tbody>{linhas_data}</tbody>
        </table>
      </div>
      <div class="mobile-only mobile-table-stack">{linhas_data_mobile}</div>
    </div>"""

    if resumo_operacional.empty:
        situacoes_operacionais_html = "<p class='muted'>Não houve situação operacional consolidada no período.</p>"
    else:
        linhas_operacionais = "".join(
            "<tr>"
            f"<td>{escape(str(linha['grupo_cliente']))}</td>"
            f"<td>{escape(str(linha['situacao_operacional']))}</td>"
            f"<td>{formatar_moeda(float(linha['valor_servico']))}</td>"
            f"<td>{formatar_moeda(float(linha['valor_peca']))}</td>"
            f"<td>{formatar_moeda(float(linha['valor_total']))}</td>"
            "</tr>"
            for _, linha in resumo_operacional.iterrows()
        )
        linhas_operacionais_mobile = "".join(
            "<div class='mobile-table-card'>"
            f"<div class='mobile-table-title'>{escape(str(linha['grupo_cliente']))}</div>"
            "<div class='mobile-table-list'>"
            f"<div><span>Situação operacional</span><strong>{escape(str(linha['situacao_operacional']))}</strong></div>"
            f"<div><span>Serviço</span><strong>{formatar_moeda(float(linha['valor_servico']))}</strong></div>"
            f"<div><span>Produto</span><strong>{formatar_moeda(float(linha['valor_peca']))}</strong></div>"
            f"<div><span>Total</span><strong>{formatar_moeda(float(linha['valor_total']))}</strong></div>"
            "</div>"
            "</div>"
            for _, linha in resumo_operacional.iterrows()
        )
        situacoes_operacionais_html = (
            "<div class='desktop-only table-wrap'><table><thead><tr><th>Grupo</th><th>Situação operacional</th><th>Serviço</th><th>Produto</th><th>Total</th></tr></thead>"
            f"<tbody>{linhas_operacionais}</tbody></table></div>"
            f"<div class='mobile-only mobile-table-stack'>{linhas_operacionais_mobile}</div>"
        )

    leitura_grupo_html = (
        f"<div class=\"section\"><h2>Leitura Descritiva por Grupo</h2>{clientes_cards_html}</div>"
        if layout == "cards"
        else f"<div class=\"section\"><h2>Leitura Descritiva por Grupo</h2><ul>{clientes_html}</ul></div>"
    )
    detalhe_operacional_html = (
        f"<div class=\"section\"><h2>Detalhamento Operacional</h2>{operacionais_cards_html}</div>"
        if layout == "cards"
        else f"<div class=\"section\"><h2>Detalhamento Operacional</h2>{situacoes_operacionais_html}</div>"
    )

    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="x-apple-disable-message-reformatting">
  <title>{escape(titulo_relatorio)}</title>
  <style>
    body {{ font-family: "Segoe UI", Tahoma, sans-serif; background: #eef4fb; color: #0f172a; margin: 0; padding: 24px; -webkit-text-size-adjust: 100%; }}
    .container {{ max-width: 1280px; margin: 0 auto; background: #ffffff; border-radius: 20px; padding: 28px; box-shadow: 0 16px 36px rgba(15, 23, 42, 0.08); box-sizing: border-box; }}
    .hero {{ background: linear-gradient(135deg, #0a4ea3 0%, #1f6fd5 55%, #5fa8ff 100%); color: #ffffff; border-radius: 18px; padding: 24px; margin-bottom: 24px; }}
    .hero-top {{ display: flex; align-items: flex-start; justify-content: space-between; gap: 18px; }}
    .hero-copy {{ flex: 1; min-width: 0; }}
    .brand {{ font-size: 14px; letter-spacing: 0.12em; text-transform: uppercase; opacity: 0.92; margin-bottom: 10px; }}
    .hero h1 {{ margin: 0 0 8px 0; font-size: 32px; }}
    .hero p {{ margin: 0; opacity: 0.92; font-size: 15px; }}
    .hero-logo {{ width: 92px; max-width: 100%; height: auto; border-radius: 10px; background: rgba(255,255,255,0.08); padding: 6px; object-fit: contain; }}
    .cards {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 14px; margin: 22px 0 26px; }}
    .cards-compact {{ margin-top: 12px; }}
    .card {{ background: #f8fbff; border: 1px solid #dbe7f5; border-radius: 14px; padding: 16px; }}
    .card-title {{ font-size: 13px; color: #64748b; margin-bottom: 8px; }}
    .card-value {{ font-size: 24px; font-weight: 700; color: #0f172a; }}
    .card-note {{ font-size: 12px; color: #64748b; margin-top: 8px; line-height: 1.55; }}
    .section {{ margin-top: 26px; }}
    h2 {{ font-size: 21px; margin: 0 0 12px 0; }}
    p, li {{ line-height: 1.7; font-size: 14px; }}
    ul {{ margin:0; padding-left:20px; }}
    table {{ width:100%; border-collapse:collapse; margin-top:10px; font-size:14px; table-layout:auto; }}
    th {{ background:#e2e8f0; color:#0f172a; text-align:left; padding:10px 12px; white-space:nowrap; }}
    td {{ border-bottom:1px solid #e5e7eb; padding:10px 12px; vertical-align:top; white-space:nowrap; }}
    td:first-child, th:first-child, td:last-child, th:last-child {{ white-space:normal; }}
    .table-wrap {{ width:100%; overflow-x:auto; -webkit-overflow-scrolling:touch; }}
    .desktop-only {{ display:block; }}
    .mobile-only {{ display:none; }}
    .mobile-table-stack {{ display:flex; flex-direction:column; gap:12px; }}
    .mobile-table-card {{ background:#f8fbff; border:1px solid #dbe7f5; border-radius:14px; padding:14px 16px; }}
    .mobile-table-title {{ font-size:17px; font-weight:700; color:#0f172a; margin:0 0 10px 0; }}
    .mobile-table-list {{ display:flex; flex-direction:column; gap:0; }}
    .mobile-table-list div {{ display:flex; align-items:flex-start; justify-content:space-between; gap:14px; padding:8px 0; border-bottom:1px solid #e5e7eb; }}
    .mobile-table-list div:last-child {{ border-bottom:0; padding-bottom:0; }}
    .mobile-table-list span {{ color:#475569; font-size:14px; line-height:1.45; }}
    .mobile-table-list strong {{ color:#0f172a; font-size:14px; line-height:1.45; font-weight:700; text-align:right; white-space:nowrap; }}
    .muted {{ color: #64748b; }}
    .split {{ display: grid; grid-template-columns: 1.2fr 1fr; gap: 18px; align-items: start; }}
    .panel {{ background: #f8fbff; border: 1px solid #dbe7f5; border-radius: 16px; padding: 18px; break-inside: avoid; page-break-inside: avoid; }}
    .grafico svg {{ width: 100%; height: auto; display: block; }}
    .client-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 16px; }}
    .client-card {{ background: #f8fbff; border: 1px solid #dbe7f5; border-radius: 16px; padding: 18px; break-inside: avoid; page-break-inside: avoid; }}
    .client-header {{ display: flex; align-items: baseline; justify-content: space-between; gap: 12px; margin-bottom: 10px; }}
    .client-header h3 {{ margin: 0; font-size: 18px; color: #0f172a; }}
    .client-header span {{ font-size: 13px; color: #64748b; }}
    .client-total {{ font-size: 26px; font-weight: 700; color: #0a4ea3; margin-bottom: 14px; }}
    .client-split {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; margin-bottom: 12px; }}
    .client-split div {{ background: #ffffff; border: 1px solid #dbe7f5; border-radius: 12px; padding: 12px; }}
    .client-split strong {{ display: block; font-size: 12px; color: #64748b; margin-bottom: 6px; }}
    .client-split span {{ font-size: 17px; font-weight: 700; color: #0f172a; }}
    .oper-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 16px; }}
    .oper-card {{ background: #f8fbff; border: 1px solid #dbe7f5; border-radius: 16px; padding: 18px; break-inside: avoid; page-break-inside: avoid; }}
    .oper-card-header {{ display: flex; align-items: baseline; justify-content: space-between; gap: 12px; margin-bottom: 12px; }}
    .oper-card-header h3 {{ margin: 0; font-size: 18px; color: #0f172a; }}
    .oper-card-header span {{ font-size: 18px; font-weight: 700; color: #0a4ea3; }}
    .oper-line {{ display: flex; justify-content: space-between; gap: 12px; padding: 10px 0; border-top: 1px solid #e2e8f0; }}
    .oper-line span {{ color: #334155; }}
    .oper-line strong {{ color: #0f172a; }}
    .oper-line-block {{ border-top: 1px solid #e2e8f0; padding-top: 10px; margin-top: 10px; }}
    .oper-line-block:first-of-type {{ border-top: 0; padding-top: 0; margin-top: 0; }}
    .oper-subline {{ display: flex; gap: 12px; justify-content: space-between; margin-top: 8px; font-size: 12px; color: #64748b; }}
    .meta-grid-main {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(330px, 1fr)); gap: 16px; }}
    .meta-card {{ background: linear-gradient(180deg, #f8fbff 0%, #eef5ff 100%); border: 1px solid #d7e5f7; border-radius: 18px; padding: 18px; break-inside: avoid; page-break-inside: avoid; }}
    .meta-top {{ display: flex; align-items: flex-start; justify-content: space-between; gap: 12px; margin-bottom: 14px; }}
    .meta-top h3 {{ margin: 0; font-size: 18px; color: #0f172a; }}
    .meta-badge {{ display: inline-flex; align-items: center; border-radius: 999px; padding: 6px 10px; font-size: 12px; font-weight: 700; }}
    .meta-ok {{ background: #dcfce7; color: #166534; }}
    .meta-warn {{ background: #fef3c7; color: #92400e; }}
    .meta-alert {{ background: #fee2e2; color: #991b1b; }}
    .meta-grid {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; margin-bottom: 14px; }}
    .meta-mini {{ background: #ffffff; border: 1px solid #dbe7f5; border-radius: 12px; padding: 12px; }}
    .meta-mini strong {{ display: block; font-size: 12px; color: #64748b; margin-bottom: 6px; }}
    .meta-mini span {{ font-size: 18px; font-weight: 700; color: #0f172a; }}
    .meta-bars {{ border-top: 1px solid #dbe7f5; border-bottom: 1px solid #dbe7f5; padding: 10px 0; margin-bottom: 12px; }}
    .meta-line {{ display: flex; justify-content: space-between; gap: 10px; padding: 6px 0; }}
    .meta-line span {{ color: #475569; font-size: 13px; }}
    .meta-line strong {{ color: #0f172a; font-size: 13px; }}
    .meta-progress {{ width: 100%; height: 8px; background: #dbe7f5; border-radius: 999px; overflow: hidden; margin: 2px 0 8px; }}
    .meta-progress-bar {{ height: 100%; border-radius: 999px; }}
    .meta-progress-bar.meta-ok {{ background: linear-gradient(90deg, #22c55e 0%, #16a34a 100%); }}
    .meta-progress-bar.meta-warn {{ background: linear-gradient(90deg, #f59e0b 0%, #d97706 100%); }}
    .meta-progress-bar.meta-alert {{ background: linear-gradient(90deg, #ef4444 0%, #dc2626 100%); }}
    .meta-text {{ margin: 0; color: #334155; font-size: 14px; line-height: 1.7; }}
    .meta-note-global {{ margin: 0 0 14px 0; padding: 12px 14px; background: #eff6ff; border: 1px solid #bfdbfe; border-radius: 12px; color: #1e3a8a; font-size: 13px; }}
    .footer {{ margin-top: 24px; color: #64748b; font-size: 12px; }}
    @media (max-width: 900px) {{
      .split {{ grid-template-columns: 1fr; }}
      .client-split {{ grid-template-columns: 1fr; }}
      .hero-top {{ flex-direction: column; }}
      .hero-logo {{ width: 76px; }}
      .meta-grid {{ grid-template-columns: 1fr; }}
    }}
    @media (max-width: 600px) {{
      body {{ padding: 8px; }}
      .container {{ padding: 14px; border-radius: 14px; }}
      .panel {{ padding: 14px; }}
      .hero {{ padding: 18px; border-radius: 14px; }}
      .hero h1 {{ font-size: 24px; line-height: 1.2; }}
      .hero p {{ font-size: 14px; line-height: 1.55; }}
      .cards {{ grid-template-columns: 1fr; gap: 10px; margin: 16px 0 20px; }}
      .card, .panel, .client-card, .oper-card, .meta-card {{ padding: 14px; border-radius: 14px; }}
      .card-value {{ font-size: 22px; }}
      .client-total {{ font-size: 22px; }}
      h2 {{ font-size: 18px; margin-bottom: 10px; }}
      p, li {{ font-size: 13px; line-height: 1.6; }}
      .section {{ margin-top: 20px; }}
      .desktop-only {{ display: none !important; }}
      .mobile-only {{ display: block !important; }}
      .mobile-table-card {{ padding: 12px 14px; }}
      .mobile-table-title {{ font-size: 16px; }}
      .mobile-table-list div {{ gap: 10px; }}
      .mobile-table-list span, .mobile-table-list strong {{ font-size: 13px; }}
      .meta-grid-main {{ grid-template-columns: 1fr; }}
      .meta-top, .client-header, .oper-card-header {{ flex-direction: column; align-items: flex-start; }}
      .meta-line {{ flex-direction: column; align-items: flex-start; gap: 4px; }}
      .oper-line, .oper-subline {{ flex-direction: column; align-items: flex-start; gap: 4px; }}
    }}
    @page {{ size: A4 portrait; margin: 10mm; }}
    @media print {{
      .desktop-only {{ display:block !important; }}
      .mobile-only {{ display:none !important; }}
      body {{ background: #ffffff; padding: 0; font-size: 11px; }}
      .container {{ max-width: none; width: 100%; margin: 0; padding: 10px; border-radius: 0; box-shadow: none; }}
      .hero {{ margin-bottom: 14px; padding: 16px; border-radius: 12px; }}
      .hero h1 {{ font-size: 24px; }}
      .hero p {{ font-size: 12px; }}
      .hero-logo {{ width: 72px; padding: 4px; }}
      .cards, .meta-grid-main, .client-grid, .oper-grid {{ gap: 10px; }}
      .cards {{ grid-template-columns: repeat(3, minmax(0, 1fr)); margin: 14px 0 18px; }}
      .meta-grid-main, .client-grid, .oper-grid {{ grid-template-columns: 1fr; }}
      .card, .panel, .client-card, .oper-card, .meta-card {{ padding: 12px; border-radius: 12px; }}
      .card-value {{ font-size: 18px; }}
      .client-total {{ font-size: 20px; }}
      .meta-mini span {{ font-size: 15px; }}
      h2 {{ font-size: 17px; margin-bottom: 8px; }}
      .section {{ margin-top: 16px; break-inside: avoid; page-break-inside: avoid; }}
      .split {{ grid-template-columns: 1fr; gap: 12px; }}
      table {{ font-size: 11px; }}
      th, td {{ padding: 7px; }}
      .meta-text, p, li {{ font-size: 11px; line-height: 1.45; }}
      .footer {{ margin-top: 14px; font-size: 10px; }}
      .grafico svg {{ max-height: 320px; }}
    }}
  </style>
</head>
<body>
  <div class="container">
    <div class="hero">
      <div class="hero-top">
        <div class="hero-copy">
          <div class="brand">REDE SERVICE</div>
          <h1>{escape(titulo_relatorio)}</h1>
          <p>{escape(subtitulo_relatorio)}</p>
        </div>
        {logo_html}
      </div>
    </div>
    <div class="cards">{cards_html}</div>
    <div class="section">
      <h2>Meta Diária e Ritmo Semanal</h2>
      {metas_html}
    </div>
    <div class="section">
      <h2>Leitura Executiva</h2>
      <ul>{insights_html}</ul>
    </div>
    <div class="section split">
      <div class="panel grafico">
        <h2>Distribuicao por Grupo</h2>
        {grafico_html}
      </div>
      <div class="panel">
        <h2>Quadro Operacional por Grupo</h2>
        <div class="desktop-only table-wrap">
          <table>
            <thead>
              <tr>
                <th>Grupo</th><th>Implantação</th><th>Desmobilização</th><th>Orçamentação</th><th>Total</th>
              </tr>
            </thead>
            <tbody>{tabela_operacional_grupo}</tbody>
          </table>
        </div>
        <div class="mobile-only mobile-table-stack">{tabela_operacional_grupo_mobile}</div>
      </div>
    </div>
    <div class="section">
      <h2>Resumo por Grupo</h2>
      <div class="desktop-only table-wrap">
        <table>
          <thead>
            <tr>
              <th>Grupo</th><th>Serviço</th><th>Produto</th><th>Total</th><th>%</th><th>Perfil</th>
            </tr>
          </thead>
          <tbody>{tabela_grupo}</tbody>
        </table>
      </div>
      <div class="mobile-only mobile-table-stack">{tabela_grupo_mobile}</div>
    </div>
    {resumo_data_html}
    <div class="section">
      <h2>Resumo Financeiro por Situação Fiscal</h2>
      <div class="desktop-only table-wrap">
        <table>
          <thead>
            <tr>
              <th>Situação</th><th>Serviço</th><th>Produto</th><th>Total</th><th>%</th>
            </tr>
          </thead>
          <tbody>{tabela_status}</tbody>
        </table>
      </div>
      <div class="mobile-only mobile-table-stack">{tabela_status_mobile}</div>
    </div>
    {leitura_grupo_html}
    {detalhe_operacional_html}
    <div class="footer">
      Relatório gerado automaticamente em {datetime.now().strftime("%d-%m-%Y %H:%M:%S")}.
    </div>
  </div>
</body>
</html>"""


def montar_html_relatorio_pdf(
    resumo_grupo: pd.DataFrame,
    resumo_status: pd.DataFrame,
    operacional_por_grupo: pd.DataFrame,
    insights: list[str],
    titulo_relatorio: str,
    subtitulo_relatorio: str,
    metas: list[dict[str, float | str]] | None = None,
) -> str:
    total_geral = float(resumo_grupo["valor_total"].sum()) if not resumo_grupo.empty else 0.0
    total_servico = float(resumo_grupo["valor_servico"].sum()) if not resumo_grupo.empty else 0.0
    total_produto = float(resumo_grupo["valor_peca"].sum()) if not resumo_grupo.empty else 0.0
    principal = str(resumo_grupo.iloc[0]["grupo_cliente"]) if not resumo_grupo.empty else "-"
    logo_data_uri = carregar_logo_data_uri()
    logo_html = f"<img class='logo' src='{logo_data_uri}' alt='Logo Rede Service'>" if logo_data_uri else ""

    cards = [
        ("Faturamento", formatar_moeda(total_geral)),
        ("Serviço", formatar_moeda(total_servico)),
        ("Produto", formatar_moeda(total_produto)),
        ("Principal grupo", principal),
    ]
    cards_html = "".join(
        f"<div class='kpi'><span>{escape(titulo)}</span><strong>{escape(valor)}</strong></div>"
        for titulo, valor in cards
    )

    metas_html = ""
    if metas:
        linhas_meta = "".join(
            "<tr>"
            f"<td>{escape(str(item['nome']))}</td>"
            f"<td>{formatar_moeda(float(item['meta']))}</td>"
            f"<td>{formatar_moeda(float(item['realizado']))}</td>"
            f"<td>{float(item['percentual']):.2f}%</td>"
            f"<td>{formatar_moeda(float(item['faltante']))}</td>"
            "</tr>"
            for item in metas
        )
        metas_html = (
            "<div class='section'>"
            "<h2>Metas Semanais</h2>"
            "<table><thead><tr><th>Meta</th><th>Objetivo</th><th>Realizado</th><th>%</th><th>Saldo</th></tr></thead>"
            f"<tbody>{linhas_meta}</tbody></table>"
            "</div>"
        )

    insights_html = "".join(f"<li>{escape(item)}</li>" for item in insights[:5])

    linhas_grupo = "".join(
        "<tr>"
        f"<td>{escape(str(linha['grupo_cliente']))}</td>"
        f"<td>{formatar_moeda(float(linha['valor_servico']))}</td>"
        f"<td>{formatar_moeda(float(linha['valor_peca']))}</td>"
        f"<td>{formatar_moeda(float(linha['valor_total']))}</td>"
        f"<td>{float(linha['percentual']):.2f}%</td>"
        "</tr>"
        for _, linha in resumo_grupo.iterrows()
    )

    linhas_oper = "".join(
        "<tr>"
        f"<td>{escape(str(linha['grupo_cliente']))}</td>"
        f"<td>{formatar_moeda(float(linha.get('Implantação', 0.0)))}</td>"
        f"<td>{formatar_moeda(float(linha.get('Desmobilização', 0.0)))}</td>"
        f"<td>{formatar_moeda(float(linha.get('Orçamentação', 0.0)))}</td>"
        f"<td>{formatar_moeda(float(linha.get('total_operacional', 0.0)))}</td>"
        "</tr>"
        for _, linha in operacional_por_grupo.iterrows()
    )

    linhas_status = "".join(
        "<tr>"
        f"<td>{escape(traduzir_situacao_fiscal(str(linha['situacao'])))}</td>"
        f"<td>{formatar_moeda(float(linha['valor_total']))}</td>"
        f"<td>{float(linha['percentual']):.2f}%</td>"
        "</tr>"
        for _, linha in resumo_status.iterrows()
    )

    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <title>{escape(titulo_relatorio)} - PDF</title>
  <style>
    @page {{ size: A4 portrait; margin: 10mm; }}
    body {{ font-family: 'Segoe UI', Tahoma, sans-serif; color: #0f172a; margin: 0; }}
    .page {{ width: 100%; }}
    .hero {{ background: linear-gradient(135deg, #0a4ea3 0%, #1f6fd5 100%); color: #ffffff; padding: 16px 18px; border-radius: 14px; }}
    .hero-top {{ display: flex; justify-content: space-between; gap: 14px; align-items: flex-start; }}
    .logo {{ width: 70px; height: auto; border-radius: 8px; }}
    .brand {{ font-size: 12px; letter-spacing: 0.12em; text-transform: uppercase; opacity: .95; }}
    h1 {{ margin: 6px 0 4px; font-size: 22px; }}
    .sub {{ margin: 0; font-size: 11px; line-height: 1.4; opacity: .95; }}
    .kpis {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin: 12px 0 14px; }}
    .kpi {{ background: #f8fbff; border: 1px solid #dbe7f5; border-radius: 12px; padding: 10px 12px; }}
    .kpi span {{ display: block; font-size: 11px; color: #64748b; margin-bottom: 5px; }}
    .kpi strong {{ font-size: 16px; color: #0f172a; }}
    .section {{ margin-top: 12px; page-break-inside: avoid; }}
    h2 {{ font-size: 15px; margin: 0 0 8px; }}
    .executive {{ background: #f8fbff; border: 1px solid #dbe7f5; border-radius: 12px; padding: 12px 14px; }}
    .executive ul {{ margin: 0; padding-left: 18px; }}
    .executive li {{ font-size: 11px; line-height: 1.45; margin: 0 0 4px; }}
    table {{ width: 100%; border-collapse: collapse; table-layout: auto; font-size: 10.5px; }}
    th {{ background: #dbe7f5; text-align: left; padding: 7px; white-space: nowrap; }}
    td {{ border-bottom: 1px solid #e5e7eb; padding: 7px; vertical-align: top; white-space: nowrap; }}
    td:first-child, th:first-child {{ white-space: normal; }}
    .footer {{ margin-top: 12px; font-size: 9.5px; color: #64748b; text-align: right; }}
  </style>
</head>
<body>
  <div class="page">
    <div class="hero">
      <div class="hero-top">
        <div>
          <div class="brand">REDE SERVICE</div>
          <h1>{escape(titulo_relatorio)}</h1>
          <p class="sub">{escape(subtitulo_relatorio)}</p>
        </div>
        {logo_html}
      </div>
    </div>

    <div class="kpis">{cards_html}</div>

    <div class="section executive">
      <h2>Leitura Executiva</h2>
      <ul>{insights_html}</ul>
    </div>

    {metas_html}

    <div class="section">
      <h2>Resumo por Grupo</h2>
      <table>
        <thead><tr><th>Grupo</th><th>Serviço</th><th>Produto</th><th>Total</th><th>%</th></tr></thead>
        <tbody>{linhas_grupo}</tbody>
      </table>
    </div>

    <div class="section">
      <h2>Quadro Operacional por Grupo</h2>
      <table>
        <thead><tr><th>Grupo</th><th>Implantação</th><th>Desmobilização</th><th>Orçamentação</th><th>Total</th></tr></thead>
        <tbody>{linhas_oper}</tbody>
      </table>
    </div>

    <div class="section">
      <h2>Resumo Fiscal</h2>
      <table>
        <thead><tr><th>Composição</th><th>Total</th><th>%</th></tr></thead>
        <tbody>{linhas_status}</tbody>
      </table>
    </div>

    <div class="footer">Relatório gerado automaticamente em {datetime.now().strftime("%d-%m-%Y %H:%M:%S")}.</div>
  </div>
</body>
</html>"""


def salvar_html_relatorio(html: str, nome_arquivo: str) -> Path:
    caminho = HTML_DIR / nome_arquivo
    caminho.write_text(html, encoding="utf-8")
    log(f"HTML salvo: {caminho}")
    return caminho


def imprimir_resumo_console(
    resumo_grupo: pd.DataFrame,
    resumo_status: pd.DataFrame,
    resumo_operacional: pd.DataFrame,
    metas: list[dict[str, float | str]],
    insights: list[str],
    modo: str,
    data_inicio: date,
    data_fim: date,
    resumo_data: pd.DataFrame | None = None,
) -> None:
    if resumo_grupo.empty:
        print("Sem dados para o período informado.")
        return

    total_geral = float(resumo_grupo["valor_total"].sum())
    total_servico = float(resumo_grupo["valor_servico"].sum())
    total_peca = float(resumo_grupo["valor_peca"].sum())

    print(f"===== RESUMO {'DA SEMANA' if modo == 'semanal' else 'DO DIA'} =====")
    if modo == "semanal":
        print(f"Período             : {formatar_data_br(data_inicio)} a {formatar_data_br(data_fim)}")
    else:
        print(f"Data-base           : {formatar_data_br(data_inicio)}")
    print(f"Faturamento total   : {formatar_moeda(total_geral)}")
    print(f"Serviço             : {formatar_moeda(total_servico)}")
    print(f"Produto             : {formatar_moeda(total_peca)}")
    print(f"Fluxo em 10 dias    : {formatar_moeda(total_geral)}")

    print("\n===== RESUMO POR GRUPO =====")
    print(resumo_grupo.to_string(index=False))

    if resumo_data is not None and not resumo_data.empty:
        exib = resumo_data.copy()
        exib["data_emissao"] = pd.to_datetime(exib["data_emissao"]).dt.strftime("%d-%m-%Y")
        print("\n===== RESUMO POR DATA =====")
        print(exib.to_string(index=False))

    print("\n===== RESUMO POR SITUAÇÃO =====")
    print(resumo_status.to_string(index=False))

    if not resumo_operacional.empty:
        print("\n===== RESUMO OPERACIONAL =====")
        print(resumo_operacional.to_string(index=False))

    if metas:
        print("\n===== METAS =====")
        for item in metas:
            print(
                f"{item['nome']}: realizado {formatar_moeda(float(item['realizado']))} | "
                f"meta {formatar_moeda(float(item['meta']))} | "
                f"{float(item['percentual']):.2f}%"
            )

    print("\n===== LEITURA EXECUTIVA =====")
    for item in insights:
        print(f"- {item}")


def enviar_por_outlook(
    html_path: Path,
    assunto: str,
    destinatarios: str,
    cc: str = "",
) -> bool:
    if not destinatarios.strip():
        log("Envio de email ignorado: variável REPORT_TO não configurada.")
        return False
    if not OUTLOOK_SCRIPT.exists():
        log(f"Envio de email ignorado: script do Outlook não encontrado em {OUTLOOK_SCRIPT}.")
        return False

    comando = [
        "powershell", "-ExecutionPolicy", "Bypass", "-File", str(OUTLOOK_SCRIPT),
        "-To", destinatarios, "-Cc", cc, "-Subject", assunto,
        "-HtmlBodyPath", str(html_path),
    ]
    try:
        subprocess.run(comando, check=True, cwd=str(BASE_DIR))
        log("Email enviado via Outlook com sucesso.")
        return True
    except Exception as exc:
        log(f"Falha ao enviar email via Outlook: {exc}")
        return False


def construir_assunto(modo: str, data_inicio: date, data_fim: date) -> str:
    prefixo_padrao = "Relatório Semanal de Faturamento" if modo == "semanal" else "Relatório Diário de Faturamento"
    prefixo = os.getenv("REPORT_SUBJECT_PREFIX", prefixo_padrao)
    if modo == "semanal":
        return f"{prefixo} - {formatar_data_br(data_inicio)} a {formatar_data_br(data_fim)}"
    return f"{prefixo} - {formatar_data_br(data_inicio)}"


def houve_faturamento_na_data(df: pd.DataFrame, data_base: date) -> bool:
    if df.empty or "data_emissao" not in df.columns:
        return False
    datas = pd.to_datetime(df["data_emissao"], errors="coerce").dt.date
    return bool((datas == data_base).any())


def validar_envio_por_calendario(
    modo: str,
    data_inicio: date,
    data_fim: date,
    df: pd.DataFrame,
) -> tuple[bool, str]:
    data_base = data_fim if modo == "semanal" else data_inicio
    feriado = nome_feriado_nacional(data_base)
    faturou_na_data_base = houve_faturamento_na_data(df, data_base)
    dia_util = eh_dia_util_brasil(data_base)

    if modo == "diario":
        if feriado and not faturou_na_data_base:
            return False, f"Envio diário bloqueado: {formatar_data_br(data_base)} é feriado nacional ({feriado}) e não houve faturamento emitido na data."
        if not dia_util and not faturou_na_data_base:
            return False, f"Envio diário bloqueado: {formatar_data_br(data_base)} não é dia útil e não houve faturamento emitido na data."
        if feriado and faturou_na_data_base:
            return True, f"Envio diário liberado: houve faturamento em {formatar_data_br(data_base)}, mesmo sendo feriado nacional ({feriado})."
        if not dia_util and faturou_na_data_base:
            return True, f"Envio diário liberado: houve faturamento em {formatar_data_br(data_base)}, mesmo fora de dia útil."
        return True, ""

    if modo == "semanal":
        ultimo_util = ultimo_dia_util_semana(data_base)
        if data_base == ultimo_util:
            return True, ""
        if faturou_na_data_base:
            return (
                True,
                f"Envio semanal liberado: houve faturamento em {formatar_data_br(data_base)}, mesmo fora do último dia útil da semana.",
            )
        motivo = f"feriado nacional ({feriado})" if feriado else "fora do último dia útil da semana"
        return (
            False,
            f"Envio semanal bloqueado: {formatar_data_br(data_base)} está {motivo} e não houve faturamento emitido na própria data. O último dia útil da semana é {formatar_data_br(ultimo_util)}.",
        )
    return True, ""


def localizar_edge() -> Path | None:
    edge_env = os.getenv("EDGE_EXE", "").strip()
    if edge_env:
        caminho_env = Path(edge_env)
        if caminho_env.exists():
            return caminho_env

    candidatos = [
        Path(os.environ.get("ProgramFiles(x86)", "")) / "Microsoft" / "Edge" / "Application" / "msedge.exe",
        Path(os.environ.get("ProgramFiles", "")) / "Microsoft" / "Edge" / "Application" / "msedge.exe",
        Path(os.environ.get("LocalAppData", "")) / "Microsoft" / "Edge" / "Application" / "msedge.exe",
    ]
    for caminho in candidatos:
        if str(caminho).strip() and caminho.exists():
            return caminho
    return None


def abrir_preview(html_path: Path) -> bool:
    try:
        edge = localizar_edge()
        if edge is not None:
            subprocess.Popen([str(edge), str(html_path.resolve())], cwd=str(BASE_DIR))
            log(f"Preview aberto no Edge: {html_path}")
            return True
        log(
            "Microsoft Edge não encontrado. "
            f"Defina EDGE_EXE no .env ou instale o Edge. HTML gerado em: {html_path}"
        )
        return False
    except Exception as exc:
        log(f"Não foi possível abrir o preview automaticamente: {exc}")
        return False


def gerar_pdf_relatorio(html_path: Path, nome_pdf: str) -> Path | None:
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    pdf_path = PDF_DIR / nome_pdf
    edge = localizar_edge()
    edge_profile_dir = SAIDA_DIR / "tmp_edge_pdf_profile"
    edge_profile_dir.mkdir(parents=True, exist_ok=True)

    if edge is not None:
        try:
            subprocess.run(
                [
                    str(edge),
                    "--headless",
                    "--disable-gpu",
                    "--no-first-run",
                    f"--user-data-dir={str(edge_profile_dir)}",
                    "--allow-file-access-from-files",
                    "--enable-local-file-accesses",
                    "--print-to-pdf-no-header",
                    f"--print-to-pdf={str(pdf_path)}",
                    html_path.resolve().as_uri(),
                ],
                check=True,
                cwd=str(BASE_DIR),
                timeout=120,
            )
            if pdf_path.exists():
                log(f"PDF salvo: {pdf_path}")
                return pdf_path
        except Exception as exc:
            log(f"Falha na geração de PDF via Edge: {exc}")

    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch(channel="msedge", headless=True)
            page = browser.new_page()
            page.goto(html_path.resolve().as_uri(), wait_until="networkidle")
            page.pdf(
                path=str(pdf_path),
                format="A4",
                print_background=True,
                margin={"top": "12mm", "right": "10mm", "bottom": "12mm", "left": "10mm"},
            )
            browser.close()
        if pdf_path.exists():
            log(f"PDF salvo: {pdf_path}")
            return pdf_path
    except Exception as exc:
        log(f"Falha na geração de PDF via Playwright: {exc}")

    log("PDF não gerado para o relatório.")
    return None


def processar_relatorio(
    enviar_email: bool,
    preview: bool,
    modo: str,
    layout: str = "cards",
    data_referencia: date | None = None,
) -> int:
    carregar_configuracoes()
    data_inicio, data_fim = definir_periodo(modo, data_referencia)
    log(f"Iniciando extracao de faturamento ({modo})...")

    df = buscar_faturamento_seguro(data_inicio, data_fim)
    if df.empty:
        if preview:
            log("Nenhum dado encontrado para a data inicial. Buscando o último período com dados para preview...")
            df, novo_inicio, novo_fim = buscar_ultimo_periodo_com_dados(modo, data_inicio)
            if not df.empty:
                data_inicio, data_fim = novo_inicio, novo_fim
                log(f"Preview reposicionado para o período com dados: {formatar_data_br(data_inicio)} a {formatar_data_br(data_fim)}.")
            else:
                log("Nenhum período com dados foi encontrado para preview.")
        if df.empty:
            log("Processo encerrado sem dados.")
            return 0

    resumo_data = resumir_por_data(df)
    resumo_grupo = resumir_por_grupo(df)
    resumo_situacoes = resumir_situacoes(df)
    resumo_status = resumir_status_financeiro(df)
    resumo_operacional = resumir_situacoes_operacionais(df)
    operacional_por_grupo = resumir_operacional_por_grupo(df)

    if modo == "diario":
        semana_inicio, semana_fim = definir_periodo("semanal", data_inicio)
        df_metas = buscar_faturamento_seguro(semana_inicio, semana_fim)
        resumo_grupo_metas = resumir_por_grupo(df_metas) if not df_metas.empty else pd.DataFrame()
        metas = calcular_metas_semanais(
            resumo_grupo_semana=resumo_grupo_metas,
            inicio_semana=semana_inicio,
            data_referencia=data_inicio,
            resumo_grupo_dia=resumo_grupo,
        )
    else:
        metas = calcular_metas_semanais(
            resumo_grupo_semana=resumo_grupo,
            inicio_semana=data_inicio,
            data_referencia=data_fim,
            resumo_grupo_dia=resumir_por_grupo(df[df["data_emissao"].dt.date == data_fim]) if not df.empty else pd.DataFrame(),
        )
    insights = montar_insights(resumo_grupo, resumo_status, modo, data_inicio, data_fim, resumo_data, metas)
    comentarios_clientes = montar_comentarios_clientes(resumo_grupo, resumo_situacoes, resumo_operacional, modo)

    if modo == "semanal":
        periodo_txt = f"{formatar_data_br(data_inicio)} a {formatar_data_br(data_fim)}"
        titulo_relatorio = "Relatório Semanal de Faturamento"
        subtitulo_relatorio = f"Base nas notas emitidas de {periodo_txt}. Leitura consolidada da semana por grupo, composição fiscal e situação operacional."
        cards_extra = [("Período", periodo_txt)]
        nome_html = f"relatorio_faturamento_semanal_{data_fim:%d-%m-%Y}{'_cards' if layout == 'cards' else ''}.html"
        nome_pdf = f"relatorio_faturamento_semanal_{data_fim:%d-%m-%Y}{'_cards' if layout == 'cards' else ''}.pdf"
        nome_pizza = f"semanal_{data_fim:%d-%m-%Y}"
    else:
        periodo_txt = f"{formatar_data_br(data_inicio)}"
        titulo_relatorio = "Relatório Diário de Faturamento"
        subtitulo_relatorio = f"Base nas notas emitidas em {periodo_txt}. Leitura consolidada do dia por grupo, composição fiscal e situação operacional."
        cards_extra = [("Período", periodo_txt)]
        nome_html = f"relatorio_faturamento_diario_{data_inicio:%d-%m-%Y}{'_cards' if layout == 'cards' else ''}.html"
        nome_pdf = f"relatorio_faturamento_diario_{data_inicio:%d-%m-%Y}{'_cards' if layout == 'cards' else ''}.pdf"
        nome_pizza = f"diario_{data_inicio:%d-%m-%Y}"

    grafico_path = gerar_grafico_pizza(resumo_grupo, subtitulo_relatorio, nome_pizza)
    if grafico_path is not None:
        log(f"Gráfico salvo: {grafico_path}")
    grafico_svg = grafico_path.read_text(encoding="utf-8") if grafico_path is not None else None

    html = montar_html_relatorio(
        resumo_grupo=resumo_grupo,
        resumo_situacoes=resumo_situacoes,
        resumo_status=resumo_status,
        resumo_operacional=resumo_operacional,
        operacional_por_grupo=operacional_por_grupo,
        insights=insights,
        comentarios_clientes=comentarios_clientes,
        titulo_relatorio=titulo_relatorio,
        subtitulo_relatorio=subtitulo_relatorio,
        cards_extra=cards_extra,
        resumo_data=resumo_data,
        metas=metas,
        grafico_svg=grafico_svg,
        layout=layout,
        modo=modo,
        data_referencia_meta=data_fim if modo == "semanal" else data_inicio,
    )
    html_path = salvar_html_relatorio(html, nome_html)
    html_pdf = montar_html_relatorio_pdf(
        resumo_grupo=resumo_grupo,
        resumo_status=resumo_status,
        operacional_por_grupo=operacional_por_grupo,
        insights=insights,
        titulo_relatorio=titulo_relatorio,
        subtitulo_relatorio=subtitulo_relatorio,
        metas=metas,
    )
    nome_html_pdf = nome_html.replace(".html", "_pdf.html")
    html_pdf_path = salvar_html_relatorio(html_pdf, nome_html_pdf)
    pdf_path = gerar_pdf_relatorio(html_pdf_path, nome_pdf)

    imprimir_resumo_console(
        resumo_grupo,
        resumo_status,
        resumo_operacional,
        metas,
        insights,
        modo,
        data_inicio,
        data_fim,
        resumo_data,
    )

    preview_ok = True
    if preview:
        preview_ok = abrir_preview(html_path)

    if enviar_email:
        envio_permitido, mensagem_envio = validar_envio_por_calendario(modo, data_inicio, data_fim, df)
        if not envio_permitido:
            log(mensagem_envio)
            log("Envio de email cancelado pelo calendário.")
            log("Extração concluída com sucesso.")
            return 0 if preview_ok else 1
        if mensagem_envio:
            log(mensagem_envio)
        assunto = construir_assunto(modo, data_inicio, data_fim)
        enviar_por_outlook(
            html_path=html_path,
            assunto=assunto,
            destinatarios=os.getenv("REPORT_TO", ""),
            cc=os.getenv("REPORT_CC", ""),
        )

    log("Extração concluída com sucesso.")
    return 0 if preview_ok else 1


def main() -> None:
    parser = argparse.ArgumentParser(description="Relatório de faturamento por grupo.")
    parser.add_argument("--mode", choices=["diario", "semanal"], default="diario")
    parser.add_argument("--layout", choices=["padrao", "cards"], default="cards")
    parser.add_argument("--data-ref", type=lambda s: datetime.strptime(s, "%Y-%m-%d").date())
    parser.add_argument("--send-email", action="store_true", help="Envia o relatório por Outlook desktop após gerar o HTML.")
    parser.add_argument("--preview", action="store_true", help="Abre o HTML do relatório no navegador para visualização em tela.")
    args = parser.parse_args()
    raise SystemExit(
        processar_relatorio(
            enviar_email=args.send_email,
            preview=args.preview,
            modo=args.mode,
            layout=args.layout,
            data_referencia=args.data_ref,
        )
    )


if __name__ == "__main__":
    main()
