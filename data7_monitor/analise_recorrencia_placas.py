import csv
import sys
from datetime import datetime, date
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from db import garantir_pasta


ARQUIVO_PADRAO_GLOB = "base_faturamento_os_*.csv"
ENCODINGS_TENTATIVOS = ("utf-8-sig", "utf-8", "latin-1")
DELIMITADOR = ";"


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


def limpar_texto(valor: Any) -> str:
    if valor is None:
        return ""
    return str(valor).strip()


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


def normalizar_placa(valor: Any) -> str:
    placa = limpar_texto(valor).upper().replace(" ", "").replace("-", "")
    if not placa:
        return "SEM_PLACA"
    if placa in {"SEMPLACA", "SEM_PLACA", "NÃOINFORMADO", "NAOINFORMADO", "0", "NAN", "NONE"}:
        return "SEM_PLACA"
    return placa


def localizar_arquivo_mais_recente() -> Path:
    pasta_saida = Path(__file__).resolve().parent / "saida"
    candidatos = sorted(
        pasta_saida.glob(ARQUIVO_PADRAO_GLOB),
        key=lambda p: p.stat().st_mtime,
        reverse=True
    )
    if not candidatos:
        raise FileNotFoundError(
            f"Nenhum arquivo '{ARQUIVO_PADRAO_GLOB}' encontrado em: {pasta_saida}"
        )
    return candidatos[0]


def carregar_csv(caminho: Path) -> Tuple[List[Dict[str, Any]], List[str]]:
    ultimo_erro = None
    for enc in ENCODINGS_TENTATIVOS:
        try:
            with open(caminho, mode="r", encoding=enc, newline="") as f:
                reader = csv.DictReader(f, delimiter=DELIMITADOR)
                colunas = reader.fieldnames or []
                linhas = [dict(linha) for linha in reader]
                return linhas, colunas
        except Exception as e:
            ultimo_erro = e
    raise RuntimeError(f"Falha ao ler CSV: {caminho}. Erro: {ultimo_erro}")


def escolher_nome_cliente(item: Dict[str, Any]) -> str:
    return (
        limpar_texto(item.get("nomefantasia"))
        or limpar_texto(item.get("nome_cliente_cadastro"))
        or limpar_texto(item.get("nomecliente_os"))
        or f"CLIENTE_{limpar_texto(item.get('codcliente')) or 'NAO_IDENTIFICADO'}"
    )


def classificar_recorrencia(qtd_os: int) -> str:
    if qtd_os >= 10:
        return "01_ALTISSIMA_RECORRENCIA"
    if qtd_os >= 5:
        return "02_ALTA_RECORRENCIA"
    if qtd_os >= 3:
        return "03_MEDIA_RECORRENCIA"
    if qtd_os == 2:
        return "04_BAIXA_RECORRENCIA"
    return "05_OCORRENCIA_UNICA"


def preparar_registros(linhas: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    registros = []

    for linha in linhas:
        item = dict(linha)
        item["codempresa"] = limpar_texto(item.get("codempresa"))
        item["codordemservico"] = limpar_texto(item.get("codordemservico"))
        item["codcliente"] = limpar_texto(item.get("codcliente"))
        item["cliente_base"] = escolher_nome_cliente(item)
        item["status"] = limpar_texto(item.get("status"))
        item["valorservico"] = to_float(item.get("valorservico"))
        item["valorproduto"] = to_float(item.get("valorproduto"))
        item["valortotal"] = to_float(item.get("valortotal"))
        item["valortotalfaturado"] = to_float(item.get("valortotalfaturado"))
        item["data_abertura_dt"] = parse_data(item.get("data_abertura"))
        item["datafaturamento_dt"] = parse_data(item.get("datafaturamento"))
        item["datafechamento_dt"] = parse_data(item.get("datafechamento"))
        placa_fonte = item.get("placa_final", item.get("placa", ""))
        item["placa_norm"] = normalizar_placa(placa_fonte)
        item["origem_placa"] = limpar_texto(item.get("origem_placa"))
        registros.append(item)

    return registros


def filtrar_placas_validas(registros: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [r for r in registros if r.get("placa_norm") != "SEM_PLACA"]


def resumir_recorrencia_placas(registros: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    grupos: Dict[str, Dict[str, Any]] = {}

    for r in registros:
        placa = r["placa_norm"]
        if placa not in grupos:
            grupos[placa] = {
                "placa": placa,
                "qtd_os": 0,
                "clientes": {},
                "valor_servico": 0.0,
                "valor_produto": 0.0,
                "valor_total": 0.0,
                "valor_faturado": 0.0,
                "primeira_data": None,
                "ultima_data": None,
                "origens_placa": set(),
                "status_set": set(),
            }

        g = grupos[placa]
        g["qtd_os"] += 1
        cliente = r["cliente_base"]
        g["clientes"][cliente] = g["clientes"].get(cliente, 0) + 1
        g["valor_servico"] += r["valorservico"]
        g["valor_produto"] += r["valorproduto"]
        g["valor_total"] += r["valortotal"]
        g["valor_faturado"] += r["valortotalfaturado"]

        if r.get("origem_placa"):
            g["origens_placa"].add(r["origem_placa"])
        if r.get("status"):
            g["status_set"].add(r["status"])

        dt = r.get("datafaturamento_dt")
        if dt:
            if g["primeira_data"] is None or dt < g["primeira_data"]:
                g["primeira_data"] = dt
            if g["ultima_data"] is None or dt > g["ultima_data"]:
                g["ultima_data"] = dt

    saida = []
    for g in grupos.values():
        qtd_os = g["qtd_os"]
        valor_faturado = g["valor_faturado"]
        cliente_principal = ""
        qtd_os_cliente_principal = 0
        if g["clientes"]:
            cliente_principal, qtd_os_cliente_principal = sorted(
                g["clientes"].items(),
                key=lambda x: (-x[1], x[0])
            )[0]

        intervalo_dias = 0
        if g["primeira_data"] and g["ultima_data"]:
            intervalo_dias = (g["ultima_data"] - g["primeira_data"]).days

        saida.append(
            {
                "placa": g["placa"],
                "qtd_os": qtd_os,
                "valor_servico": round(g["valor_servico"], 2),
                "valor_produto": round(g["valor_produto"], 2),
                "valor_total": round(g["valor_total"], 2),
                "valor_faturado": round(valor_faturado, 2),
                "ticket_medio_por_placa": round(valor_faturado, 2),
                "ticket_medio_por_os_da_placa": round(valor_faturado / qtd_os, 2) if qtd_os else 0.0,
                "cliente_principal": cliente_principal,
                "qtd_os_cliente_principal": qtd_os_cliente_principal,
                "primeira_data_faturamento": fmt_data(g["primeira_data"]),
                "ultima_data_faturamento": fmt_data(g["ultima_data"]),
                "intervalo_dias_entre_primeira_ultima": intervalo_dias,
                "origens_placa": " | ".join(sorted(g["origens_placa"])) if g["origens_placa"] else "",
                "status_encontrados": " | ".join(sorted(g["status_set"])) if g["status_set"] else "",
                "classe_recorrencia": classificar_recorrencia(qtd_os),
            }
        )

    saida.sort(key=lambda x: (-x["qtd_os"], -x["valor_faturado"], x["placa"]))
    return saida


def resumir_clientes(resumo_placas: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    grupos: Dict[str, Dict[str, Any]] = {}

    for r in resumo_placas:
        cliente = r["cliente_principal"] or "NAO_IDENTIFICADO"
        if cliente not in grupos:
            grupos[cliente] = {
                "cliente_principal": cliente,
                "qtd_placas": 0,
                "qtd_os": 0,
                "valor_faturado": 0.0,
            }

        grupos[cliente]["qtd_placas"] += 1
        grupos[cliente]["qtd_os"] += int(r["qtd_os"])
        grupos[cliente]["valor_faturado"] += to_float(r["valor_faturado"])

    saida = []
    for g in grupos.values():
        qtd_placas = g["qtd_placas"]
        valor = g["valor_faturado"]
        saida.append(
            {
                "cliente_principal": g["cliente_principal"],
                "qtd_placas": qtd_placas,
                "qtd_os": g["qtd_os"],
                "valor_faturado": round(valor, 2),
                "ticket_medio_por_placa": round(valor / qtd_placas, 2) if qtd_placas else 0.0,
            }
        )

    saida.sort(key=lambda x: (-x["valor_faturado"], -x["qtd_placas"], x["cliente_principal"]))
    return saida


def resumir_clientes_recorrentes(resumo_placas: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    somente_recorrentes = [x for x in resumo_placas if int(x["qtd_os"]) >= 2]
    return resumir_clientes(somente_recorrentes)


def resumir_por_faixa_recorrencia(resumo_placas: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    grupos: Dict[str, Dict[str, Any]] = {}

    for r in resumo_placas:
        classe = r["classe_recorrencia"]
        if classe not in grupos:
            grupos[classe] = {
                "classe_recorrencia": classe,
                "qtd_placas": 0,
                "qtd_os": 0,
                "valor_faturado": 0.0,
            }

        grupos[classe]["qtd_placas"] += 1
        grupos[classe]["qtd_os"] += int(r["qtd_os"])
        grupos[classe]["valor_faturado"] += to_float(r["valor_faturado"])

    saida = []
    for g in grupos.values():
        qtd_placas = g["qtd_placas"]
        valor = g["valor_faturado"]
        saida.append(
            {
                "classe_recorrencia": g["classe_recorrencia"],
                "qtd_placas": qtd_placas,
                "qtd_os": g["qtd_os"],
                "valor_faturado": round(valor, 2),
                "ticket_medio_por_placa": round(valor / qtd_placas, 2) if qtd_placas else 0.0,
            }
        )

    saida.sort(key=lambda x: x["classe_recorrencia"])
    return saida


def montar_resumo_executivo(resumo_placas: List[Dict[str, Any]], registros_validos: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    qtd_placas = len(resumo_placas)
    qtd_os = len(registros_validos)
    faturamento_total = sum(r["valortotalfaturado"] for r in registros_validos)
    placas_unicas = sum(1 for r in resumo_placas if int(r["qtd_os"]) == 1)
    placas_recorrentes = sum(1 for r in resumo_placas if int(r["qtd_os"]) >= 2)
    placas_alta = sum(1 for r in resumo_placas if int(r["qtd_os"]) >= 5)

    top = resumo_placas[0] if resumo_placas else {}
    return [
        {"indicador": "qtd_placas_validas", "valor": qtd_placas},
        {"indicador": "qtd_os_com_placa", "valor": qtd_os},
        {"indicador": "faturamento_total_placas", "valor": round(faturamento_total, 2)},
        {"indicador": "ticket_medio_por_placa", "valor": round(faturamento_total / qtd_placas, 2) if qtd_placas else 0.0},
        {"indicador": "ticket_medio_por_os_com_placa", "valor": round(faturamento_total / qtd_os, 2) if qtd_os else 0.0},
        {"indicador": "qtd_placas_ocorrencia_unica", "valor": placas_unicas},
        {"indicador": "qtd_placas_recorrentes", "valor": placas_recorrentes},
        {"indicador": "qtd_placas_alta_recorrencia", "valor": placas_alta},
        {"indicador": "top_placa_qtd_os", "valor": top.get("placa", "")},
        {"indicador": "top_placa_qtd_os_valor", "valor": top.get("qtd_os", 0)},
        {"indicador": "top_placa_faturamento", "valor": round(to_float(top.get("valor_faturado", 0.0)), 2)},
        {"indicador": "top_placa_cliente_principal", "valor": top.get("cliente_principal", "")},
    ]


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


def imprimir_resumo_executivo(resumo: List[Dict[str, Any]]) -> None:
    mapa = {item["indicador"]: item["valor"] for item in resumo}
    print("=" * 110)
    print("ANALISE RECORRENCIA DE PLACAS - RESUMO EXECUTIVO")
    print("=" * 110)
    print(f"Qtd. placas válidas         : {fmt_int(mapa['qtd_placas_validas'])}")
    print(f"Qtd. OS com placa           : {fmt_int(mapa['qtd_os_com_placa'])}")
    print(f"Faturamento total placas    : R$ {fmt_moeda_br(mapa['faturamento_total_placas'])}")
    print(f"Ticket médio por placa      : R$ {fmt_moeda_br(mapa['ticket_medio_por_placa'])}")
    print(f"Ticket médio por OS         : R$ {fmt_moeda_br(mapa['ticket_medio_por_os_com_placa'])}")
    print(f"Placas ocorrência única     : {fmt_int(mapa['qtd_placas_ocorrencia_unica'])}")
    print(f"Placas recorrentes          : {fmt_int(mapa['qtd_placas_recorrentes'])}")
    print(f"Placas alta recorrência     : {fmt_int(mapa['qtd_placas_alta_recorrencia'])}")
    print(f"Top placa por recorrência   : {mapa['top_placa_qtd_os']}")
    print(f"Qtd. OS da top placa        : {fmt_int(mapa['top_placa_qtd_os_valor'])}")
    print(f"Fat. da top placa           : R$ {fmt_moeda_br(mapa['top_placa_faturamento'])}")
    print(f"Cliente principal top placa : {mapa['top_placa_cliente_principal']}")


def imprimir_top_placas(recorrencia: List[Dict[str, Any]], limite: int = 15) -> None:
    print("-" * 110)
    print("TOP PLACAS POR RECORRÊNCIA")
    print("-" * 110)
    for i, item in enumerate(recorrencia[:limite], start=1):
        print(
            f"{i:02d}. {item['placa']:<12} | "
            f"OS: {fmt_int(item['qtd_os']):>4} | "
            f"Fat.: R$ {fmt_moeda_br(item['valor_faturado']):>14} | "
            f"Tk placa: R$ {fmt_moeda_br(item['ticket_medio_por_placa']):>12} | "
            f"Tk OS: R$ {fmt_moeda_br(item['ticket_medio_por_os_da_placa']):>10} | "
            f"Cliente: {item['cliente_principal']}"
        )


def imprimir_top_clientes(titulo: str, resumo_cliente: List[Dict[str, Any]], limite: int = 10) -> None:
    print("-" * 110)
    print(titulo)
    print("-" * 110)
    for i, item in enumerate(resumo_cliente[:limite], start=1):
        print(
            f"{i:02d}. {item['cliente_principal']:<40} | "
            f"Placas: {fmt_int(item['qtd_placas']):>5} | "
            f"OS: {fmt_int(item['qtd_os']):>6} | "
            f"Fat.: R$ {fmt_moeda_br(item['valor_faturado']):>14} | "
            f"Tk placa: R$ {fmt_moeda_br(item['ticket_medio_por_placa']):>12}"
        )


def main() -> None:
    print("=" * 110)
    print("ANALISE RECORRENCIA DE PLACAS")
    print("=" * 110)

    caminho_entrada = Path(sys.argv[1]) if len(sys.argv) > 1 else localizar_arquivo_mais_recente()
    if not caminho_entrada.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {caminho_entrada}")

    print(f"Arquivo base utilizado: {caminho_entrada}")

    linhas, colunas = carregar_csv(caminho_entrada)
    print(f"Total de linhas lidas  : {fmt_int(len(linhas))}")
    print(f"Total de colunas       : {fmt_int(len(colunas))}")

    registros = preparar_registros(linhas)
    registros_validos = filtrar_placas_validas(registros)

    recorrencia = resumir_recorrencia_placas(registros_validos)
    resumo_cliente_todas = resumir_clientes(recorrencia)
    resumo_cliente_recorrentes = resumir_clientes_recorrentes(recorrencia)
    resumo_faixa = resumir_por_faixa_recorrencia(recorrencia)
    resumo_executivo = montar_resumo_executivo(recorrencia, registros_validos)

    imprimir_resumo_executivo(resumo_executivo)
    imprimir_top_placas(recorrencia, limite=15)
    imprimir_top_clientes("TOP CLIENTES - TODAS AS PLACAS", resumo_cliente_todas, limite=10)
    imprimir_top_clientes("TOP CLIENTES - SOMENTE PLACAS RECORRENTES (2+ OS)", resumo_cliente_recorrentes, limite=10)

    pasta_saida = garantir_pasta("saida")
    timestamp = datetime.now().strftime("%d-%m-%Y_%H-%M-%S")

    arquivos = {
        "analise_recorrencia_placas_resumo_executivo": resumo_executivo,
        "analise_recorrencia_placas_detalhada": recorrencia,
        "analise_recorrencia_placas_clientes_todas": resumo_cliente_todas,
        "analise_recorrencia_placas_clientes_recorrentes": resumo_cliente_recorrentes,
        "analise_recorrencia_placas_faixa": resumo_faixa,
    }

    caminhos_salvos = []
    for nome_base, conteudo in arquivos.items():
        caminho_saida = pasta_saida / f"{nome_base}_{timestamp}.csv"
        salvar_csv_dicts(conteudo, caminho_saida)
        caminhos_salvos.append(caminho_saida)

    print("-" * 110)
    print("ARQUIVOS GERADOS")
    print("-" * 110)
    for caminho in caminhos_salvos:
        print(caminho)

    print("=" * 110)
    print("PROCESSO FINALIZADO")
    print("=" * 110)


if __name__ == "__main__":
    main()
