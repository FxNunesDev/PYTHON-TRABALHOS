import csv
import os
from datetime import datetime, date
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
    if valor is None:
        return 0
    if isinstance(valor, int):
        return valor
    if isinstance(valor, float):
        return int(valor)

    texto = str(valor).strip()

    if not texto:
        return 0

    try:
        return int(float(texto.replace(",", ".")))
    except:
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


# ============================================================
# INTROSPECÇÃO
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


# ============================================================
# QUERY DINÂMICA
# ============================================================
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


def preparar_registros(linhas: List[Tuple], colunas: List[str]) -> List[Dict[str, Any]]:
    hoje = datetime.now().date()
    registros = []

    for linha in linhas:
        item = dict(zip(colunas, linha))

        valor_original = round(to_float(item.get("valor_original")), 2)
        valor_recebido = round(to_float(item.get("valor_recebido")), 2)
        juros = round(to_float(item.get("valor_juros")), 2)
        multa = round(to_float(item.get("valor_multa")), 2)
        desconto = round(to_float(item.get("valor_desconto")), 2)

        valor_aberto = round(max((valor_original + juros + multa - desconto) - valor_recebido, 0), 2)

        data_vencimento = parse_data(item.get("data_vencimento"))
        dias_atraso = 0
        if data_vencimento:
            dias_atraso = (hoje - data_vencimento.date()).days

        cliente = escolher_nome_cliente(item)

        registros.append({
            "codempresa": limpar_texto(item.get("codempresa")),
            "id_contareceber": limpar_texto(item.get("id_contareceber")),
            "codcliente": limpar_texto(item.get("codcliente")),
            "cliente": cliente,
            "codordemservico": limpar_texto(item.get("codordemservico")),
            "numero_documento": limpar_texto(item.get("numero_documento")),
            "parcela": limpar_texto(item.get("parcela")),
            "data_emissao": fmt_data(parse_data(item.get("data_emissao"))),
            "data_vencimento": fmt_data(data_vencimento),
            "situacao_titulo": limpar_texto(item.get("situacao_titulo")),
            "observacao_titulo": limpar_texto(item.get("observacao_titulo")),
            "valor_original": valor_original,
            "valor_recebido": valor_recebido,
            "valor_juros": juros,
            "valor_multa": multa,
            "valor_desconto": desconto,
            "valor_aberto": valor_aberto,
            "dias_atraso": dias_atraso if data_vencimento else 0,
            "faixa_atraso": classificar_faixa_atraso(dias_atraso if data_vencimento else 0),
            "prioridade_cobranca": classificar_prioridade(dias_atraso if data_vencimento else 0, valor_aberto),
            "titulo_vencido": "SIM" if data_vencimento and dias_atraso > 0 else "NAO",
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


def filtrar_criticos(registros: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [r for r in registros if r.get("prioridade_cobranca") in {"CRITICA", "ALTA"}]


def filtrar_vencidos(registros: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [r for r in registros if r.get("titulo_vencido") == "SIM"]


# ============================================================
# TERMINAL
# ============================================================
def imprimir_resumo_exec(resumo: List[Dict[str, Any]]) -> None:
    mapa = {x["indicador"]: x["valor"] for x in resumo}
    print("=" * 110)
    print("ANALISE CONTAS A RECEBER EM ABERTO - RESUMO EXECUTIVO")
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


def imprimir_top_resumo(titulo: str, registros: List[Dict[str, Any]], chave: str, limite: int = 10) -> None:
    print("-" * 110)
    print(titulo)
    print("-" * 110)
    for i, r in enumerate(registros[:limite], start=1):
        print(
            f"{i:02d}. {str(r.get(chave, '')):<40} | "
            f"Títulos: {fmt_int(r.get('qtd_titulos', 0)):>5} | "
            f"Vencidos: {fmt_int(r.get('qtd_vencidos', 0)):>5} | "
            f"Valor: R$ {fmt_moeda_br(r.get('valor_aberto', 0)):>14} | "
            f"Atraso médio: {r.get('dias_atraso_medio', 0)}"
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
            f"Venc.: {str(r.get('data_vencimento', '')):<10} | "
            f"Dias: {str(r.get('dias_atraso', 0)):>4} | "
            f"Prio: {str(r.get('prioridade_cobranca', '')):<7} | "
            f"Valor: R$ {fmt_moeda_br(r.get('valor_aberto', 0)):>10}"
        )


# ============================================================
# MAIN
# ============================================================
def main():
    print("=" * 110)
    print("ANALISE CONTAS A RECEBER EM ABERTO")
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
    resumo_clientes = resumir_por_chave(registros, "cliente", "cliente")
    resumo_faixa = resumir_por_chave(registros, "faixa_atraso", "faixa_atraso")
    resumo_prioridade = resumir_por_chave(registros, "prioridade_cobranca", "prioridade_cobranca")
    titulos_criticos = filtrar_criticos(registros)
    titulos_vencidos = filtrar_vencidos(registros)

    imprimir_resumo_exec(resumo)
    imprimir_top_resumo("TOP CLIENTES - CONTAS A RECEBER", resumo_clientes, "cliente", 10)
    imprimir_top_titulos("TOP 15 TITULOS CRITICOS / ALTOS", titulos_criticos, 15)
    imprimir_top_titulos("TOP 15 TITULOS VENCIDOS", titulos_vencidos, 15)

    pasta_saida = garantir_pasta(PASTA_SAIDA)
    timestamp = datetime.now().strftime("%d-%m-%Y_%H-%M-%S")

    arquivos = {
        "contas_receber_aberto_resumo_executivo": resumo,
        "contas_receber_aberto_base_detalhada": registros,
        "contas_receber_aberto_clientes": resumo_clientes,
        "contas_receber_aberto_faixa_atraso": resumo_faixa,
        "contas_receber_aberto_prioridade": resumo_prioridade,
        "contas_receber_aberto_titulos_criticos": titulos_criticos,
        "contas_receber_aberto_titulos_vencidos": titulos_vencidos,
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
