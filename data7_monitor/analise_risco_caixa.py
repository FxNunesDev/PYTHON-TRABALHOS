import csv
import os
from datetime import datetime, date, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import psycopg2
from dotenv import load_dotenv


# ============================================================
# CONFIG
# ============================================================
load_dotenv()

DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT")
DB_NAME = os.getenv("DB_NAME")
DB_USER = os.getenv("DB_USER")
DB_PASS = os.getenv("DB_PASS")

PASTA_SAIDA = Path(__file__).resolve().parent / "saida"
DELIMITADOR = ";"


# ============================================================
# HELPERS
# ============================================================
def garantir_pasta(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def conectar():
    return psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASS,
    )


def limpar_texto(valor: Any) -> str:
    if valor is None:
        return ""
    return str(valor).strip()


def to_float(valor: Any) -> float:
    if valor is None:
        return 0.0
    if isinstance(valor, (int, float)):
        return float(valor)
    if isinstance(valor, Decimal):
        return float(valor)

    texto = str(valor).strip()
    if not texto:
        return 0.0

    if "," in texto and "." in texto:
        texto = texto.replace(".", "").replace(",", ".")
    else:
        texto = texto.replace(",", ".")

    try:
        return float(texto)
    except ValueError:
        return 0.0


def to_int(valor: Any) -> int:
    try:
        return int(float(str(valor).strip().replace(",", ".")))
    except Exception:
        return 0


def fmt_moeda_br(valor: Any) -> str:
    numero = to_float(valor)
    texto = f"{numero:,.2f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_int(valor: Any) -> str:
    return f"{int(valor):,}".replace(",", ".")


def fmt_data(valor: Any) -> str:
    if valor is None:
        return ""
    if isinstance(valor, datetime):
        return valor.strftime("%d/%m/%Y %H:%M:%S")
    if isinstance(valor, date):
        return valor.strftime("%d/%m/%Y")
    return str(valor)


def parse_data(valor: Any) -> Optional[datetime]:
    if valor is None:
        return None
    if isinstance(valor, datetime):
        return valor
    if isinstance(valor, date):
        return datetime(valor.year, valor.month, valor.day)

    texto = limpar_texto(valor)
    if not texto:
        return None

    formatos = [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d",
        "%d/%m/%Y %H:%M:%S",
        "%d/%m/%Y",
        "%Y-%m-%d %H:%M:%S.%f",
    ]
    for fmt in formatos:
        try:
            return datetime.strptime(texto, fmt)
        except ValueError:
            continue
    return None


def normalizar_valor_csv(valor: Any) -> Any:
    if isinstance(valor, Decimal):
        return float(valor)
    if isinstance(valor, datetime):
        return valor.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(valor, date):
        return valor.strftime("%Y-%m-%d")
    return valor


def salvar_csv_dicts(registros: List[Dict[str, Any]], caminho_arquivo: Path) -> None:
    if not registros:
        with open(caminho_arquivo, mode="w", newline="", encoding="utf-8-sig") as f:
            f.write("")
        return

    colunas = list(registros[0].keys())
    with open(caminho_arquivo, mode="w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=colunas, delimiter=DELIMITADOR)
        writer.writeheader()
        for registro in registros:
            writer.writerow({k: normalizar_valor_csv(v) for k, v in registro.items()})


def escolher_primeira_coluna(colunas_disponiveis: List[str], candidatas: List[str]) -> Optional[str]:
    base = {c.lower(): c for c in colunas_disponiveis}
    for c in candidatas:
        if c.lower() in base:
            return base[c.lower()]
    return None


def is_dia_util(data_ref: date) -> bool:
    return data_ref.weekday() < 5


def inicio_semana_util(data_ref: date) -> date:
    # segunda-feira da semana atual
    return data_ref - timedelta(days=data_ref.weekday())


def fim_semana_util(data_ref: date) -> date:
    # sexta-feira da semana atual
    return inicio_semana_util(data_ref) + timedelta(days=4)


def proximo_dia_util(data_ref: date) -> date:
    atual = data_ref
    while not is_dia_util(atual):
        atual += timedelta(days=1)
    return atual


# ============================================================
# INTROSPECÇÃO CONTAS A RECEBER
# ============================================================
def listar_colunas_contareceber(cur) -> List[str]:
    cur.execute("""
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema = 'dbo'
          AND table_name = 'contareceber'
        ORDER BY ordinal_position
    """)
    return [x[0] for x in cur.fetchall()]


def montar_mapa_colunas(colunas: List[str]) -> Dict[str, Optional[str]]:
    return {
        "id": escolher_primeira_coluna(colunas, ["codcontareceber", "contareceberid", "id"]),
        "empresa": escolher_primeira_coluna(colunas, ["codempresa"]),
        "cliente": escolher_primeira_coluna(colunas, ["codcliente"]),
        "os": escolher_primeira_coluna(colunas, ["codordemservico"]),
        "documento": escolher_primeira_coluna(colunas, ["numerodocumento", "documento", "numero", "numerotitulo"]),
        "parcela": escolher_primeira_coluna(colunas, ["parcela", "numeroparcela"]),
        "emissao": escolher_primeira_coluna(colunas, ["dataemissao", "data"]),
        "vencimento": escolher_primeira_coluna(colunas, ["datavencimento", "vencimento", "datavenc"]),
        "baixa": escolher_primeira_coluna(colunas, ["databaixa", "datarecebimento", "dataquitacao"]),
        "valor_original": escolher_primeira_coluna(colunas, ["valor", "valorparcela", "valororiginal", "valortitulo"]),
        "valor_recebido": escolher_primeira_coluna(colunas, ["valorrecebido", "valorpago", "valorquitado"]),
        "juros": escolher_primeira_coluna(colunas, ["valorjuros", "juros"]),
        "multa": escolher_primeira_coluna(colunas, ["valormulta", "multa"]),
        "desconto": escolher_primeira_coluna(colunas, ["valordesconto", "desconto"]),
        "situacao": escolher_primeira_coluna(colunas, ["situacao", "status"]),
        "observacao": escolher_primeira_coluna(colunas, ["observacao", "historico", "descricao"]),
    }


def montar_select_sql(mapa: Dict[str, Optional[str]]) -> str:
    def expr(nome_logico: str, alias: str) -> str:
        col = mapa.get(nome_logico)
        if col:
            return f"cr.{col} AS {alias}"
        return f"NULL AS {alias}"

    filtros = []
    if mapa.get("baixa"):
        filtros.append(f"cr.{mapa['baixa']} IS NULL")

    if mapa.get("situacao"):
        col = mapa["situacao"]
        filtros.append(f"COALESCE(UPPER(TRIM(CAST(cr.{col} AS TEXT))), '') NOT IN ('P', 'PAGO', 'QUITADO', 'BAIXADO', 'RECEBIDO', 'CANCELADO')")

    where_clause = " AND ".join(filtros) if filtros else "1=1"

    sql = f"""
        SELECT
            {expr('empresa', 'codempresa')},
            {expr('id', 'id_contareceber')},
            {expr('cliente', 'codcliente')},
            {expr('os', 'codordemservico')},
            {expr('documento', 'numero_documento')},
            {expr('parcela', 'parcela')},
            {expr('emissao', 'data_emissao')},
            {expr('vencimento', 'data_vencimento')},
            {expr('baixa', 'data_baixa')},
            {expr('valor_original', 'valor_original')},
            {expr('valor_recebido', 'valor_recebido')},
            {expr('juros', 'valor_juros')},
            {expr('multa', 'valor_multa')},
            {expr('desconto', 'valor_desconto')},
            {expr('situacao', 'situacao_titulo')},
            {expr('observacao', 'observacao_titulo')},
            c.nome AS nome_cliente_cadastro,
            c.nomefantasia
        FROM dbo.contareceber cr
        LEFT JOIN dbo.cliente c
            ON {('cr.' + mapa['cliente']) if mapa.get('cliente') else '1=0'} = c.codcliente
        WHERE {where_clause}
        ORDER BY {('cr.' + mapa['vencimento']) if mapa.get('vencimento') else ('cr.' + mapa['id']) if mapa.get('id') else '1'} ASC
    """
    return sql


# ============================================================
# PREPARAÇÃO
# ============================================================
def escolher_nome_cliente(item: Dict[str, Any]) -> str:
    return (
        limpar_texto(item.get("nomefantasia"))
        or limpar_texto(item.get("nome_cliente_cadastro"))
        or f"CLIENTE_{limpar_texto(item.get('codcliente')) or 'NAO_IDENTIFICADO'}"
    )


def classificar_faixa_atraso(dias_atraso: int) -> str:
    if dias_atraso <= 0:
        return "01_A_VENCER"
    if dias_atraso <= 7:
        return "02_1_A_7_DIAS"
    if dias_atraso <= 15:
        return "03_8_A_15_DIAS"
    if dias_atraso <= 30:
        return "04_16_A_30_DIAS"
    if dias_atraso <= 60:
        return "05_31_A_60_DIAS"
    if dias_atraso <= 90:
        return "06_61_A_90_DIAS"
    return "07_ACIMA_90_DIAS"


def classificar_prioridade(dias_atraso: int, valor_aberto: float) -> str:
    if dias_atraso > 90 or valor_aberto >= 20000:
        return "CRITICA"
    if dias_atraso > 30 or valor_aberto >= 10000:
        return "ALTA"
    if dias_atraso > 7 or valor_aberto >= 3000:
        return "MEDIA"
    return "NORMAL"


def classificar_janela_fluxo(dias_para_vencer: int) -> str:
    if dias_para_vencer < 0:
        return "01_VENCIDO"
    if dias_para_vencer == 0:
        return "02_VENCE_HOJE"
    if dias_para_vencer <= 7:
        return "03_VENCE_ATE_7_DIAS"
    if dias_para_vencer <= 15:
        return "04_VENCE_ATE_15_DIAS"
    if dias_para_vencer <= 30:
        return "05_VENCE_ATE_30_DIAS"
    return "06_ACIMA_30_DIAS"


def preparar_registros(linhas: List[Tuple], colunas: List[str]) -> List[Dict[str, Any]]:
    hoje = datetime.now().date()
    inicio_semana = inicio_semana_util(hoje)
    fim_semana = fim_semana_util(hoje)

    registros = []

    for linha in linhas:
        item = dict(zip(colunas, linha))

        valor_original = round(to_float(item.get("valor_original")), 2)
        valor_recebido = round(to_float(item.get("valor_recebido")), 2)
        juros = round(to_float(item.get("valor_juros")), 2)
        multa = round(to_float(item.get("valor_multa")), 2)
        desconto = round(to_float(item.get("valor_desconto")), 2)

        valor_aberto = round(max((valor_original + juros + multa - desconto) - valor_recebido, 0), 2)

        data_vencimento_dt = parse_data(item.get("data_vencimento"))
        data_vencimento = data_vencimento_dt.date() if data_vencimento_dt else None
        dias_atraso = 0
        dias_para_vencer = 0

        if data_vencimento:
            dias_atraso = (hoje - data_vencimento).days
            dias_para_vencer = (data_vencimento - hoje).days

        cliente = escolher_nome_cliente(item)

        dentro_semana_atual = "NAO"
        if data_vencimento and inicio_semana <= data_vencimento <= fim_semana and is_dia_util(data_vencimento):
            dentro_semana_atual = "SIM"

        registros.append({
            "codempresa": limpar_texto(item.get("codempresa")),
            "id_contareceber": limpar_texto(item.get("id_contareceber")),
            "codcliente": limpar_texto(item.get("codcliente")),
            "cliente": cliente,
            "codordemservico": limpar_texto(item.get("codordemservico")),
            "numero_documento": limpar_texto(item.get("numero_documento")),
            "parcela": limpar_texto(item.get("parcela")),
            "data_emissao": fmt_data(parse_data(item.get("data_emissao"))),
            "data_vencimento": fmt_data(data_vencimento_dt),
            "situacao_titulo": limpar_texto(item.get("situacao_titulo")),
            "observacao_titulo": limpar_texto(item.get("observacao_titulo")),
            "valor_original": valor_original,
            "valor_recebido": valor_recebido,
            "valor_juros": juros,
            "valor_multa": multa,
            "valor_desconto": desconto,
            "valor_aberto": valor_aberto,
            "dias_atraso": dias_atraso if data_vencimento else 0,
            "dias_para_vencer": dias_para_vencer if data_vencimento else 0,
            "faixa_atraso": classificar_faixa_atraso(dias_atraso if data_vencimento else 0),
            "prioridade_cobranca": classificar_prioridade(dias_atraso if data_vencimento else 0, valor_aberto),
            "janela_fluxo": classificar_janela_fluxo(dias_para_vencer if data_vencimento else 9999),
            "titulo_vencido": "SIM" if data_vencimento and dias_atraso > 0 else "NAO",
            "vence_na_semana_util_atual": dentro_semana_atual,
            "semana_util_inicio": fmt_data(inicio_semana),
            "semana_util_fim": fmt_data(fim_semana),
        })

    registros = [r for r in registros if to_float(r.get("valor_aberto")) > 0]
    registros.sort(
        key=lambda x: (
            0 if x["prioridade_cobranca"] == "CRITICA" else 1 if x["prioridade_cobranca"] == "ALTA" else 2,
            -to_int(x["dias_atraso"]),
            -to_float(x["valor_aberto"]),
            x["cliente"]
        )
    )
    return registros


# ============================================================
# AGREGAÇÕES
# ============================================================
def resumir_por_chave(registros: List[Dict[str, Any]], chave: str, titulo: str) -> List[Dict[str, Any]]:
    grupos: Dict[str, Dict[str, Any]] = {}

    for r in registros:
        nome = limpar_texto(r.get(chave)) or "NAO_INFORMADO"
        if nome not in grupos:
            grupos[nome] = {
                titulo: nome,
                "qtd_titulos": 0,
                "qtd_vencidos": 0,
                "valor_aberto": 0.0,
                "dias_atraso_total": 0,
                "qtd_critica": 0,
                "qtd_alta": 0,
                "qtd_os_relacionadas": set(),
            }

        g = grupos[nome]
        g["qtd_titulos"] += 1
        if r.get("titulo_vencido") == "SIM":
            g["qtd_vencidos"] += 1
        g["valor_aberto"] += to_float(r.get("valor_aberto"))
        g["dias_atraso_total"] += max(to_int(r.get("dias_atraso")), 0)
        if r.get("prioridade_cobranca") == "CRITICA":
            g["qtd_critica"] += 1
        if r.get("prioridade_cobranca") == "ALTA":
            g["qtd_alta"] += 1
        if limpar_texto(r.get("codordemservico")):
            g["qtd_os_relacionadas"].add(limpar_texto(r.get("codordemservico")))

    saida = []
    for g in grupos.values():
        qtd = g["qtd_titulos"]
        saida.append({
            titulo: g[titulo],
            "qtd_titulos": qtd,
            "qtd_vencidos": g["qtd_vencidos"],
            "qtd_os_relacionadas": len(g["qtd_os_relacionadas"]),
            "valor_aberto": round(g["valor_aberto"], 2),
            "ticket_medio_titulo": round(g["valor_aberto"] / qtd, 2) if qtd else 0.0,
            "dias_atraso_medio": round(g["dias_atraso_total"] / qtd, 2) if qtd else 0.0,
            "qtd_critica": g["qtd_critica"],
            "qtd_alta": g["qtd_alta"],
        })

    saida.sort(key=lambda x: (-x["valor_aberto"], -x["qtd_critica"], -x["dias_atraso_medio"], x[titulo]))
    return saida


def resumo_exec(registros: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    qtd_titulos = len(registros)
    clientes = {limpar_texto(r["cliente"]) for r in registros if limpar_texto(r["cliente"])}
    vencidos = [r for r in registros if r.get("titulo_vencido") == "SIM"]
    valor_aberto = sum(to_float(r["valor_aberto"]) for r in registros)
    valor_vencido = sum(to_float(r["valor_aberto"]) for r in vencidos)
    dias = [max(to_int(r["dias_atraso"]), 0) for r in vencidos]
    criticas = sum(1 for r in registros if r.get("prioridade_cobranca") == "CRITICA")
    altas = sum(1 for r in registros if r.get("prioridade_cobranca") == "ALTA")

    return [
        {"indicador": "qtd_titulos_abertos", "valor": qtd_titulos},
        {"indicador": "qtd_clientes_com_aberto", "valor": len(clientes)},
        {"indicador": "qtd_titulos_vencidos", "valor": len(vencidos)},
        {"indicador": "valor_total_aberto", "valor": round(valor_aberto, 2)},
        {"indicador": "valor_total_vencido", "valor": round(valor_vencido, 2)},
        {"indicador": "ticket_medio_titulo", "valor": round(valor_aberto / qtd_titulos, 2) if qtd_titulos else 0.0},
        {"indicador": "dias_atraso_medio_vencidos", "valor": round(sum(dias) / len(dias), 2) if dias else 0.0},
        {"indicador": "dias_atraso_maximo", "valor": max(dias) if dias else 0},
        {"indicador": "qtd_titulos_criticos", "valor": criticas},
        {"indicador": "qtd_titulos_alta", "valor": altas},
    ]


def resumo_risco_caixa(registros: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    hoje = datetime.now().date()
    inicio_semana = inicio_semana_util(hoje)
    fim_semana = fim_semana_util(hoje)

    valor_vencido = sum(to_float(r["valor_aberto"]) for r in registros if r["titulo_vencido"] == "SIM")
    valor_hoje = sum(to_float(r["valor_aberto"]) for r in registros if to_int(r["dias_para_vencer"]) == 0)
    valor_ate_7 = sum(to_float(r["valor_aberto"]) for r in registros if 0 <= to_int(r["dias_para_vencer"]) <= 7)
    valor_ate_15 = sum(to_float(r["valor_aberto"]) for r in registros if 0 <= to_int(r["dias_para_vencer"]) <= 15)
    valor_ate_30 = sum(to_float(r["valor_aberto"]) for r in registros if 0 <= to_int(r["dias_para_vencer"]) <= 30)
    valor_semana_atual = sum(to_float(r["valor_aberto"]) for r in registros if r["vence_na_semana_util_atual"] == "SIM")

    return [
        {"indicador": "semana_util_inicio", "valor": fmt_data(inicio_semana)},
        {"indicador": "semana_util_fim", "valor": fmt_data(fim_semana)},
        {"indicador": "valor_vencido", "valor": round(valor_vencido, 2)},
        {"indicador": "valor_vencendo_hoje", "valor": round(valor_hoje, 2)},
        {"indicador": "valor_vencendo_ate_7_dias", "valor": round(valor_ate_7, 2)},
        {"indicador": "valor_vencendo_ate_15_dias", "valor": round(valor_ate_15, 2)},
        {"indicador": "valor_vencendo_ate_30_dias", "valor": round(valor_ate_30, 2)},
        {"indicador": "valor_previsto_semana_util_atual", "valor": round(valor_semana_atual, 2)},
    ]


def fluxo_semana_util(registros: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    hoje = datetime.now().date()
    inicio = inicio_semana_util(hoje)
    fim = fim_semana_util(hoje)

    dias_uteis = []
    atual = inicio
    while atual <= fim:
        if is_dia_util(atual):
            dias_uteis.append(atual)
        atual += timedelta(days=1)

    linhas = []
    for dia in dias_uteis:
        valor = 0.0
        qtd = 0
        clientes = set()

        for r in registros:
            dt = parse_data(r.get("data_vencimento"))
            if dt and dt.date() == dia:
                qtd += 1
                valor += to_float(r.get("valor_aberto"))
                if limpar_texto(r.get("cliente")):
                    clientes.add(limpar_texto(r.get("cliente")))

        linhas.append({
            "data": fmt_data(dia),
            "dia_semana": dia.strftime("%A").upper(),
            "qtd_titulos": qtd,
            "qtd_clientes": len(clientes),
            "valor_previsto_receber": round(valor, 2),
        })

    return linhas


def resumir_clientes_risco(registros: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    grupos: Dict[str, Dict[str, Any]] = {}

    for r in registros:
        cliente = limpar_texto(r.get("cliente")) or "NAO_INFORMADO"
        if cliente not in grupos:
            grupos[cliente] = {
                "cliente": cliente,
                "qtd_titulos": 0,
                "qtd_vencidos": 0,
                "valor_aberto": 0.0,
                "valor_vencido": 0.0,
                "valor_semana_atual": 0.0,
                "qtd_critica": 0,
            }

        g = grupos[cliente]
        g["qtd_titulos"] += 1
        valor = to_float(r.get("valor_aberto"))
        g["valor_aberto"] += valor

        if r.get("titulo_vencido") == "SIM":
            g["qtd_vencidos"] += 1
            g["valor_vencido"] += valor

        if r.get("vence_na_semana_util_atual") == "SIM":
            g["valor_semana_atual"] += valor

        if r.get("prioridade_cobranca") == "CRITICA":
            g["qtd_critica"] += 1

    saida = []
    for g in grupos.values():
        saida.append({
            "cliente": g["cliente"],
            "qtd_titulos": g["qtd_titulos"],
            "qtd_vencidos": g["qtd_vencidos"],
            "valor_aberto": round(g["valor_aberto"], 2),
            "valor_vencido": round(g["valor_vencido"], 2),
            "valor_semana_atual": round(g["valor_semana_atual"], 2),
            "qtd_critica": g["qtd_critica"],
            "pct_vencido_carteira": round((g["valor_vencido"] / g["valor_aberto"] * 100), 2) if g["valor_aberto"] else 0.0,
        })

    saida.sort(key=lambda x: (-x["valor_vencido"], -x["valor_aberto"], x["cliente"]))
    return saida


def filtrar_criticos(registros: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [r for r in registros if r.get("prioridade_cobranca") in {"CRITICA", "ALTA"}]


def filtrar_vencidos(registros: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [r for r in registros if r.get("titulo_vencido") == "SIM"]


def filtrar_semana_atual(registros: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    dados = [r for r in registros if r.get("vence_na_semana_util_atual") == "SIM"]
    dados.sort(key=lambda x: (parse_data(x.get("data_vencimento")) or datetime.max, -to_float(x.get("valor_aberto"))))
    return dados


# ============================================================
# TERMINAL
# ============================================================
def imprimir_resumo_exec(resumo: List[Dict[str, Any]]) -> None:
    mapa = {x["indicador"]: x["valor"] for x in resumo}
    print("=" * 110)
    print("ANALISE RISCO DE CAIXA - RESUMO EXECUTIVO")
    print("=" * 110)
    print(f"Qtd. títulos em aberto          : {fmt_int(mapa['qtd_titulos_abertos'])}")
    print(f"Qtd. clientes com aberto        : {fmt_int(mapa['qtd_clientes_com_aberto'])}")
    print(f"Qtd. títulos vencidos           : {fmt_int(mapa['qtd_titulos_vencidos'])}")
    print(f"Valor total em aberto           : R$ {fmt_moeda_br(mapa['valor_total_aberto'])}")
    print(f"Valor total vencido             : R$ {fmt_moeda_br(mapa['valor_total_vencido'])}")
    print(f"Ticket médio por título         : R$ {fmt_moeda_br(mapa['ticket_medio_titulo'])}")
    print(f"Dias atraso médio (vencidos)    : {mapa['dias_atraso_medio_vencidos']}")
    print(f"Dias atraso máximo              : {fmt_int(mapa['dias_atraso_maximo'])}")
    print(f"Títulos críticos                : {fmt_int(mapa['qtd_titulos_criticos'])}")
    print(f"Títulos alta prioridade         : {fmt_int(mapa['qtd_titulos_alta'])}")


def imprimir_risco_caixa(resumo: List[Dict[str, Any]]) -> None:
    mapa = {x["indicador"]: x["valor"] for x in resumo}
    print("-" * 110)
    print("RISCO DE CAIXA / JANELAS DE RECEBIMENTO")
    print("-" * 110)
    print(f"Semana útil atual               : {mapa['semana_util_inicio']} a {mapa['semana_util_fim']}")
    print(f"Valor vencido                   : R$ {fmt_moeda_br(mapa['valor_vencido'])}")
    print(f"Valor vencendo hoje             : R$ {fmt_moeda_br(mapa['valor_vencendo_hoje'])}")
    print(f"Valor vencendo até 7 dias       : R$ {fmt_moeda_br(mapa['valor_vencendo_ate_7_dias'])}")
    print(f"Valor vencendo até 15 dias      : R$ {fmt_moeda_br(mapa['valor_vencendo_ate_15_dias'])}")
    print(f"Valor vencendo até 30 dias      : R$ {fmt_moeda_br(mapa['valor_vencendo_ate_30_dias'])}")
    print(f"Valor previsto semana útil      : R$ {fmt_moeda_br(mapa['valor_previsto_semana_util_atual'])}")


def imprimir_fluxo_semana(linhas: List[Dict[str, Any]]) -> None:
    print("-" * 110)
    print("FLUXO DE CAIXA - RECEBIMENTO PREVISTO NA SEMANA UTIL")
    print("-" * 110)
    for r in linhas:
        print(
            f"{r['data']:<12} | "
            f"{r['dia_semana']:<13} | "
            f"Títulos: {fmt_int(r['qtd_titulos']):>4} | "
            f"Clientes: {fmt_int(r['qtd_clientes']):>3} | "
            f"Valor: R$ {fmt_moeda_br(r['valor_previsto_receber']):>12}"
        )


def imprimir_top_resumo(titulo: str, registros: List[Dict[str, Any]], chave: str, limite: int = 10) -> None:
    print("-" * 110)
    print(titulo)
    print("-" * 110)
    for i, r in enumerate(registros[:limite], start=1):
        print(
            f"{i:02d}. {str(r.get(chave, '')):<40} | "
            f"Títulos: {fmt_int(r.get('qtd_titulos', 0)):>5} | "
            f"Vencidos: {fmt_int(r.get('qtd_vencidos', 0)):>5} | "
            f"Valor aberto: R$ {fmt_moeda_br(r.get('valor_aberto', 0)):>12} | "
            f"Valor vencido: R$ {fmt_moeda_br(r.get('valor_vencido', r.get('valor_aberto', 0))):>12}"
        )


def imprimir_top_titulos(titulo: str, registros: List[Dict[str, Any]], limite: int = 15) -> None:
    print("-" * 110)
    print(titulo)
    print("-" * 110)
    for i, r in enumerate(registros[:limite], start=1):
        print(
            f"{i:02d}. Cliente: {str(r.get('cliente', '')):<28} | "
            f"Doc: {str(r.get('numero_documento', '')):<12} | "
            f"OS: {str(r.get('codordemservico', '')):<8} | "
            f"Venc.: {str(r.get('data_vencimento', '')):<19} | "
            f"Dias: {str(r.get('dias_atraso', 0)):>4} | "
            f"Valor: R$ {fmt_moeda_br(r.get('valor_aberto', 0)):>10}"
        )


# ============================================================
# MAIN
# ============================================================
def main():
    print("=" * 110)
    print("ANALISE RISCO DE CAIXA / FLUXO DE RECEBIMENTO")
    print("=" * 110)

    conn = conectar()
    cur = conn.cursor()

    colunas_reais = listar_colunas_contareceber(cur)
    if not colunas_reais:
        raise RuntimeError("Tabela dbo.contareceber não encontrada ou sem colunas visíveis.")

    mapa = montar_mapa_colunas(colunas_reais)
    sql = montar_select_sql(mapa)

    cur.execute(sql)
    linhas = cur.fetchall()
    colunas = [desc[0] for desc in cur.description]

    registros = preparar_registros(linhas, colunas)

    resumo = resumo_exec(registros)
    risco_caixa = resumo_risco_caixa(registros)
    fluxo_semana = fluxo_semana_util(registros)
    clientes_risco = resumir_clientes_risco(registros)
    resumo_faixa = resumir_por_chave(registros, "janela_fluxo", "janela_fluxo")
    titulos_criticos = filtrar_criticos(registros)
    titulos_vencidos = filtrar_vencidos(registros)
    titulos_semana = filtrar_semana_atual(registros)

    imprimir_resumo_exec(resumo)
    imprimir_risco_caixa(risco_caixa)
    imprimir_fluxo_semana(fluxo_semana)
    imprimir_top_resumo("TOP CLIENTES - RISCO DE CAIXA", clientes_risco, "cliente", 10)
    imprimir_top_titulos("TOP 15 TITULOS CRITICOS / ALTOS", titulos_criticos, 15)
    imprimir_top_titulos("TOP 15 TITULOS DA SEMANA UTIL", titulos_semana, 15)

    pasta_saida = garantir_pasta(PASTA_SAIDA)
    timestamp = datetime.now().strftime("%d-%m-%Y_%H-%M-%S")

    arquivos = {
        "risco_caixa_resumo_executivo": resumo,
        "risco_caixa_resumo_janelas": risco_caixa,
        "risco_caixa_fluxo_semana_util": fluxo_semana,
        "risco_caixa_clientes": clientes_risco,
        "risco_caixa_faixa_fluxo": resumo_faixa,
        "risco_caixa_titulos_criticos": titulos_criticos,
        "risco_caixa_titulos_vencidos": titulos_vencidos,
        "risco_caixa_titulos_semana_util": titulos_semana,
        "risco_caixa_base_detalhada": registros,
    }

    print("-" * 110)
    print("ARQUIVOS GERADOS")
    print("-" * 110)
    for nome, conteudo in arquivos.items():
        caminho = pasta_saida / f"{nome}_{timestamp}.csv"
        salvar_csv_dicts(conteudo, caminho)
        print(caminho)

    print("=" * 110)
    print("PROCESSO FINALIZADO")
    print("=" * 110)

    cur.close()
    conn.close()


if __name__ == "__main__":
    main()
