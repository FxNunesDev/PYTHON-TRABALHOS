import csv
import os
from datetime import datetime, date
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List, Tuple

import psycopg2
from dotenv import load_dotenv


load_dotenv()

DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT")
DB_NAME = os.getenv("DB_NAME")
DB_USER = os.getenv("DB_USER")
DB_PASS = os.getenv("DB_PASS")

# ============================================================
# AJUSTE SOMENTE PARA VALIDACAO
# ============================================================
# Troque a data abaixo quando quiser validar uma fotografia passada.
# Exemplo: "2026-03-09"
DATA_BASE_VALIDACAO = "2026-03-09"

PASTA_SAIDA = Path(__file__).resolve().parent / "saida"
DELIMITADOR = ";"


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


def escolher_nome_cliente(item: Dict[str, Any]) -> str:
    return (
        limpar_texto(item.get("nomefantasia"))
        or limpar_texto(item.get("nome_cliente_cadastro"))
        or f"CLIENTE_{limpar_texto(item.get('codcliente')) or 'NAO_IDENTIFICADO'}"
    )


def parse_data_base(texto: str) -> date:
    return datetime.strptime(texto, "%Y-%m-%d").date()


def classificar_faixa_atraso(dias_atraso: int) -> str:
    if dias_atraso < 0:
        return "01_A_VENCER"
    if dias_atraso == 0:
        return "02_VENCE_HOJE"
    if dias_atraso <= 7:
        return "03_1_A_7_DIAS"
    if dias_atraso <= 15:
        return "04_8_A_15_DIAS"
    if dias_atraso <= 30:
        return "05_16_A_30_DIAS"
    if dias_atraso <= 60:
        return "06_31_A_60_DIAS"
    if dias_atraso <= 90:
        return "07_61_A_90_DIAS"
    return "08_ACIMA_90_DIAS"


def classificar_prioridade(dias_atraso: int, valor_aberto: float) -> str:
    if dias_atraso > 90 or valor_aberto >= 20000:
        return "CRITICA"
    if dias_atraso > 30 or valor_aberto >= 10000:
        return "ALTA"
    if dias_atraso > 7 or valor_aberto >= 3000:
        return "MEDIA"
    return "NORMAL"


def buscar_titulos_abertos(cur):
    cur.execute("""
        SELECT
            cr.codempresa,
            cr.codcontareceber,
            cr.numerotitulo,
            cr.parcela,
            cr.codtipotitulo,
            cr.prefixo,
            cr.codcliente,
            cr.dataemissao,
            cr.datavencimento,
            cr.valor,
            cr.valorrecebido,
            cr.saldoreceber,
            cr.valordocumento,
            cr.historico,
            cr.status,
            cr.observacao,
            cr.codnatureza,
            cr.origem,
            cr.situacao,
            cr.codordemservico,
            cr.numerodocumento,
            cr.datarecebimento,
            cr.datacancelamento,
            c.nome AS nome_cliente_cadastro,
            c.nomefantasia
        FROM dbo.contareceber cr
        LEFT JOIN dbo.cliente c
            ON cr.codcliente = c.codcliente
        WHERE cr.status = 'A'
          AND COALESCE(cr.saldoreceber, 0) > 0
          AND cr.datarecebimento IS NULL
          AND cr.datacancelamento IS NULL
        ORDER BY cr.datavencimento ASC, cr.codcontareceber ASC
    """)
    return cur.fetchall(), [desc[0] for desc in cur.description]


def preparar_registros(linhas: List[Tuple], colunas: List[str], data_base: date) -> List[Dict[str, Any]]:
    registros = []

    for linha in linhas:
        item = dict(zip(colunas, linha))

        data_vencimento = item.get("datavencimento")
        data_emissao = item.get("dataemissao")

        valor_titulo = round(to_float(item.get("valor")), 2)
        valor_recebido = round(to_float(item.get("valorrecebido")), 2)
        saldo_receber = round(to_float(item.get("saldoreceber")), 2)
        valor_documento = round(to_float(item.get("valordocumento")), 2)

        valor_aberto = saldo_receber if saldo_receber > 0 else max(valor_titulo - valor_recebido, 0)

        dias_atraso = 0
        if data_vencimento:
            dias_atraso = (data_base - data_vencimento.date()).days

        registros.append({
            "data_base_validacao": data_base.strftime("%d/%m/%Y"),
            "codempresa": limpar_texto(item.get("codempresa")),
            "codcontareceber": limpar_texto(item.get("codcontareceber")),
            "numerotitulo": limpar_texto(item.get("numerotitulo")),
            "parcela": limpar_texto(item.get("parcela")),
            "codtipotitulo": limpar_texto(item.get("codtipotitulo")),
            "prefixo": limpar_texto(item.get("prefixo")),
            "codcliente": limpar_texto(item.get("codcliente")),
            "cliente": escolher_nome_cliente(item),
            "data_emissao": fmt_data(data_emissao),
            "data_vencimento": fmt_data(data_vencimento),
            "valor_titulo": valor_titulo,
            "valor_recebido": valor_recebido,
            "saldoreceber": saldo_receber,
            "valordocumento": valor_documento,
            "valor_aberto": round(valor_aberto, 2),
            "dias_atraso": dias_atraso,
            "faixa_atraso": classificar_faixa_atraso(dias_atraso),
            "prioridade_cobranca": classificar_prioridade(dias_atraso, valor_aberto),
            "titulo_vencido": "SIM" if dias_atraso > 0 else "NAO",
            "historico": limpar_texto(item.get("historico")),
            "observacao": limpar_texto(item.get("observacao")),
            "codnatureza": limpar_texto(item.get("codnatureza")),
            "origem": limpar_texto(item.get("origem")),
            "situacao": limpar_texto(item.get("situacao")),
            "status": limpar_texto(item.get("status")),
            "codordemservico": limpar_texto(item.get("codordemservico")),
            "numerodocumento": limpar_texto(item.get("numerodocumento")),
        })

    registros.sort(
        key=lambda x: (
            0 if x["prioridade_cobranca"] == "CRITICA" else 1 if x["prioridade_cobranca"] == "ALTA" else 2 if x["prioridade_cobranca"] == "MEDIA" else 3,
            -to_int(x["dias_atraso"]),
            -to_float(x["valor_aberto"]),
            x["cliente"],
        )
    )
    return registros


def resumo_exec(registros: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    qtd_titulos = len(registros)
    qtd_clientes = len({r["cliente"] for r in registros if r["cliente"]})
    vencidos = [r for r in registros if r["titulo_vencido"] == "SIM"]

    valor_total_aberto = round(sum(to_float(r["valor_aberto"]) for r in registros), 2)
    valor_total_vencido = round(sum(to_float(r["valor_aberto"]) for r in vencidos), 2)
    valor_total_avencer = round(sum(to_float(r["valor_aberto"]) for r in registros if r["titulo_vencido"] == "NAO"), 2)

    dias_vencidos = [to_int(r["dias_atraso"]) for r in vencidos if to_int(r["dias_atraso"]) > 0]

    qtd_criticos = sum(1 for r in registros if r["prioridade_cobranca"] == "CRITICA")
    qtd_altos = sum(1 for r in registros if r["prioridade_cobranca"] == "ALTA")

    data_base = registros[0]["data_base_validacao"] if registros else ""

    return [
        {"indicador": "data_base_validacao", "valor": data_base},
        {"indicador": "qtd_titulos_abertos", "valor": qtd_titulos},
        {"indicador": "qtd_clientes_com_aberto", "valor": qtd_clientes},
        {"indicador": "qtd_titulos_vencidos", "valor": len(vencidos)},
        {"indicador": "qtd_titulos_a_vencer", "valor": qtd_titulos - len(vencidos)},
        {"indicador": "valor_total_aberto", "valor": valor_total_aberto},
        {"indicador": "valor_total_vencido", "valor": valor_total_vencido},
        {"indicador": "valor_total_a_vencer", "valor": valor_total_avencer},
        {"indicador": "ticket_medio_titulo", "valor": round(valor_total_aberto / qtd_titulos, 2) if qtd_titulos else 0},
        {"indicador": "dias_atraso_medio_vencidos", "valor": round(sum(dias_vencidos) / len(dias_vencidos), 2) if dias_vencidos else 0},
        {"indicador": "dias_atraso_maximo", "valor": max(dias_vencidos) if dias_vencidos else 0},
        {"indicador": "qtd_titulos_criticos", "valor": qtd_criticos},
        {"indicador": "qtd_titulos_alta", "valor": qtd_altos},
    ]


def resumir_por_cliente(registros: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    grupos: Dict[str, Dict[str, Any]] = {}

    for r in registros:
        cliente = r["cliente"]
        if cliente not in grupos:
            grupos[cliente] = {
                "cliente": cliente,
                "qtd_titulos": 0,
                "qtd_vencidos": 0,
                "valor_aberto": 0.0,
                "valor_vencido": 0.0,
                "dias_atraso_total": 0,
            }

        g = grupos[cliente]
        g["qtd_titulos"] += 1
        valor = to_float(r["valor_aberto"])
        g["valor_aberto"] += valor

        if r["titulo_vencido"] == "SIM":
            g["qtd_vencidos"] += 1
            g["valor_vencido"] += valor
            g["dias_atraso_total"] += max(to_int(r["dias_atraso"]), 0)

    saida = []
    for g in grupos.values():
        qtd_vencidos = g["qtd_vencidos"]
        saida.append({
            "cliente": g["cliente"],
            "qtd_titulos": g["qtd_titulos"],
            "qtd_vencidos": qtd_vencidos,
            "valor_aberto": round(g["valor_aberto"], 2),
            "valor_vencido": round(g["valor_vencido"], 2),
            "valor_a_vencer": round(g["valor_aberto"] - g["valor_vencido"], 2),
            "dias_atraso_medio": round(g["dias_atraso_total"] / qtd_vencidos, 2) if qtd_vencidos else 0,
        })

    saida.sort(key=lambda x: (-x["valor_aberto"], -x["valor_vencido"], x["cliente"]))
    return saida


def imprimir_resumo_exec(resumo: List[Dict[str, Any]]) -> None:
    mapa = {x["indicador"]: x["valor"] for x in resumo}
    print("=" * 110)
    print("ANALISE CONTAS A RECEBER EM ABERTO V3 - VALIDACAO POR DATA BASE")
    print("=" * 110)
    print(f"Data base validação             : {mapa['data_base_validacao']}")
    print(f"Qtd. títulos em aberto          : {fmt_int(mapa['qtd_titulos_abertos'])}")
    print(f"Qtd. clientes com aberto        : {fmt_int(mapa['qtd_clientes_com_aberto'])}")
    print(f"Qtd. títulos vencidos           : {fmt_int(mapa['qtd_titulos_vencidos'])}")
    print(f"Qtd. títulos a vencer           : {fmt_int(mapa['qtd_titulos_a_vencer'])}")
    print(f"Valor total em aberto           : R$ {fmt_moeda_br(mapa['valor_total_aberto'])}")
    print(f"Valor total vencido             : R$ {fmt_moeda_br(mapa['valor_total_vencido'])}")
    print(f"Valor total a vencer            : R$ {fmt_moeda_br(mapa['valor_total_a_vencer'])}")


def imprimir_top_clientes(registros: List[Dict[str, Any]], limite: int = 10) -> None:
    print("-" * 110)
    print("TOP CLIENTES - VALIDACAO")
    print("-" * 110)
    for i, r in enumerate(registros[:limite], start=1):
        print(
            f"{i:02d}. {str(r.get('cliente', '')):<40} | "
            f"Títulos: {fmt_int(r.get('qtd_titulos', 0)):>5} | "
            f"Vencidos: {fmt_int(r.get('qtd_vencidos', 0)):>5} | "
            f"Valor aberto: R$ {fmt_moeda_br(r.get('valor_aberto', 0)):>12} | "
            f"Valor vencido: R$ {fmt_moeda_br(r.get('valor_vencido', 0)):>12}"
        )


def main():
    data_base = parse_data_base(DATA_BASE_VALIDACAO)

    print("=" * 110)
    print("ANALISE CONTAS A RECEBER EM ABERTO V3")
    print("=" * 110)

    conn = conectar()
    cur = conn.cursor()

    linhas, colunas = buscar_titulos_abertos(cur)
    registros = preparar_registros(linhas, colunas, data_base)

    resumo = resumo_exec(registros)
    resumo_clientes = resumir_por_cliente(registros)

    imprimir_resumo_exec(resumo)
    imprimir_top_clientes(resumo_clientes, 10)

    pasta_saida = garantir_pasta(PASTA_SAIDA)
    timestamp = datetime.now().strftime("%d-%m-%Y_%H-%M-%S")

    arquivos = {
        "contas_receber_aberto_v3_validacao_resumo_executivo": resumo,
        "contas_receber_aberto_v3_validacao_clientes": resumo_clientes,
        "contas_receber_aberto_v3_validacao_base_detalhada": registros,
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
