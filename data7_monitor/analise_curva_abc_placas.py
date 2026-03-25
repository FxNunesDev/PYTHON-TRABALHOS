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


def fmt_pct(valor: float) -> str:
    return f"{valor:.2f}%".replace(".", ",")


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
        item["datafaturamento_dt"] = parse_data(item.get("datafaturamento"))
        item["placa_norm"] = normalizar_placa(item.get("placa_final", item.get("placa", "")))
        registros.append(item)

    return registros


def filtrar_placas_validas(registros: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [r for r in registros if r["placa_norm"] != "SEM_PLACA"]


def resumir_por_placa(registros: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    grupos: Dict[str, Dict[str, Any]] = {}

    for r in registros:
        placa = r["placa_norm"]
        if placa not in grupos:
            grupos[placa] = {
                "placa": placa,
                "qtd_os": 0,
                "valor_faturado": 0.0,
                "valor_servico": 0.0,
                "valor_produto": 0.0,
                "clientes": {},
                "primeira_data": None,
                "ultima_data": None,
            }

        g = grupos[placa]
        g["qtd_os"] += 1
        g["valor_faturado"] += r["valortotalfaturado"]
        g["valor_servico"] += r["valorservico"]
        g["valor_produto"] += r["valorproduto"]
        cliente = r["cliente_base"]
        g["clientes"][cliente] = g["clientes"].get(cliente, 0) + 1

        dt = r["datafaturamento_dt"]
        if dt:
            if g["primeira_data"] is None or dt < g["primeira_data"]:
                g["primeira_data"] = dt
            if g["ultima_data"] is None or dt > g["ultima_data"]:
                g["ultima_data"] = dt

    saida = []
    for g in grupos.values():
        cliente_principal = ""
        qtd_cliente = 0
        if g["clientes"]:
            cliente_principal, qtd_cliente = sorted(
                g["clientes"].items(), key=lambda x: (-x[1], x[0])
            )[0]

        saida.append(
            {
                "placa": g["placa"],
                "qtd_os": g["qtd_os"],
                "valor_faturado": round(g["valor_faturado"], 2),
                "valor_servico": round(g["valor_servico"], 2),
                "valor_produto": round(g["valor_produto"], 2),
                "ticket_medio_por_placa": round(g["valor_faturado"], 2),
                "ticket_medio_por_os_da_placa": round(g["valor_faturado"] / g["qtd_os"], 2) if g["qtd_os"] else 0.0,
                "cliente_principal": cliente_principal,
                "qtd_os_cliente_principal": qtd_cliente,
                "primeira_data_faturamento": fmt_data(g["primeira_data"]),
                "ultima_data_faturamento": fmt_data(g["ultima_data"]),
            }
        )

    saida.sort(key=lambda x: (-x["valor_faturado"], x["placa"]))
    return saida


def curva_abc_placas(resumo_placas: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    total = sum(to_float(x["valor_faturado"]) for x in resumo_placas)
    acumulado = 0.0
    saida = []

    for item in resumo_placas:
        valor = to_float(item["valor_faturado"])
        pct = (valor / total * 100) if total else 0.0
        acumulado += pct

        if acumulado <= 80:
            classe = "A"
        elif acumulado <= 95:
            classe = "B"
        else:
            classe = "C"

        novo = dict(item)
        novo["pct_participacao"] = round(pct, 2)
        novo["pct_acumulado"] = round(acumulado, 2)
        novo["classe_abc"] = classe
        saida.append(novo)

    return saida


def resumo_por_classe(abc: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    grupos: Dict[str, Dict[str, Any]] = {}

    for r in abc:
        classe = r["classe_abc"]
        if classe not in grupos:
            grupos[classe] = {
                "classe_abc": classe,
                "qtd_placas": 0,
                "qtd_os": 0,
                "valor_faturado": 0.0,
            }

        grupos[classe]["qtd_placas"] += 1
        grupos[classe]["qtd_os"] += int(r["qtd_os"])
        grupos[classe]["valor_faturado"] += to_float(r["valor_faturado"])

    total = sum(v["valor_faturado"] for v in grupos.values())
    saida = []
    for classe in ["A", "B", "C"]:
        g = grupos.get(classe, {"classe_abc": classe, "qtd_placas": 0, "qtd_os": 0, "valor_faturado": 0.0})
        pct = (g["valor_faturado"] / total * 100) if total else 0.0
        saida.append(
            {
                "classe_abc": classe,
                "qtd_placas": g["qtd_placas"],
                "qtd_os": g["qtd_os"],
                "valor_faturado": round(g["valor_faturado"], 2),
                "pct_participacao": round(pct, 2),
                "ticket_medio_por_placa": round(g["valor_faturado"] / g["qtd_placas"], 2) if g["qtd_placas"] else 0.0,
            }
        )
    return saida


def resumo_clientes_todas_placas(resumo_placas: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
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
        saida.append(
            {
                "cliente_principal": g["cliente_principal"],
                "qtd_placas": g["qtd_placas"],
                "qtd_os": g["qtd_os"],
                "valor_faturado": round(g["valor_faturado"], 2),
                "ticket_medio_por_placa": round(g["valor_faturado"] / g["qtd_placas"], 2) if g["qtd_placas"] else 0.0,
            }
        )

    saida.sort(key=lambda x: (-x["valor_faturado"], -x["qtd_placas"], x["cliente_principal"]))
    return saida


def resumo_clientes_placas_recorrentes(resumo_placas: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    recorrentes = [x for x in resumo_placas if int(x["qtd_os"]) >= 2]
    return resumo_clientes_todas_placas(recorrentes)


def montar_resumo_executivo(abc: List[Dict[str, Any]], resumo_classes: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    qtd_placas = len(abc)
    qtd_os = sum(int(x["qtd_os"]) for x in abc)
    faturamento_total = sum(to_float(x["valor_faturado"]) for x in abc)
    placas_a = next((x["qtd_placas"] for x in resumo_classes if x["classe_abc"] == "A"), 0)
    placas_b = next((x["qtd_placas"] for x in resumo_classes if x["classe_abc"] == "B"), 0)
    placas_c = next((x["qtd_placas"] for x in resumo_classes if x["classe_abc"] == "C"), 0)

    top = abc[0] if abc else {}
    return [
        {"indicador": "qtd_placas_validas", "valor": qtd_placas},
        {"indicador": "qtd_os_com_placa", "valor": qtd_os},
        {"indicador": "faturamento_total_placas", "valor": round(faturamento_total, 2)},
        {"indicador": "ticket_medio_por_placa", "valor": round(faturamento_total / qtd_placas, 2) if qtd_placas else 0.0},
        {"indicador": "ticket_medio_por_os_com_placa", "valor": round(faturamento_total / qtd_os, 2) if qtd_os else 0.0},
        {"indicador": "qtd_placas_classe_a", "valor": placas_a},
        {"indicador": "qtd_placas_classe_b", "valor": placas_b},
        {"indicador": "qtd_placas_classe_c", "valor": placas_c},
        {"indicador": "top_placa_faturamento", "valor": top.get("placa", "")},
        {"indicador": "top_placa_valor", "valor": round(to_float(top.get("valor_faturado", 0.0)), 2)},
        {"indicador": "top_placa_qtd_os", "valor": int(top.get("qtd_os", 0)) if top else 0},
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
    print("ANALISE CURVA ABC DE PLACAS - RESUMO EXECUTIVO")
    print("=" * 110)
    print(f"Qtd. placas válidas         : {fmt_int(mapa['qtd_placas_validas'])}")
    print(f"Qtd. OS com placa           : {fmt_int(mapa['qtd_os_com_placa'])}")
    print(f"Faturamento total placas    : R$ {fmt_moeda_br(mapa['faturamento_total_placas'])}")
    print(f"Ticket médio por placa      : R$ {fmt_moeda_br(mapa['ticket_medio_por_placa'])}")
    print(f"Ticket médio por OS         : R$ {fmt_moeda_br(mapa['ticket_medio_por_os_com_placa'])}")
    print(f"Placas classe A             : {fmt_int(mapa['qtd_placas_classe_a'])}")
    print(f"Placas classe B             : {fmt_int(mapa['qtd_placas_classe_b'])}")
    print(f"Placas classe C             : {fmt_int(mapa['qtd_placas_classe_c'])}")
    print(f"Top placa faturamento       : {mapa['top_placa_faturamento']}")
    print(f"Valor top placa             : R$ {fmt_moeda_br(mapa['top_placa_valor'])}")
    print(f"Qtd. OS top placa           : {fmt_int(mapa['top_placa_qtd_os'])}")
    print(f"Cliente principal top placa : {mapa['top_placa_cliente_principal']}")


def imprimir_top_abc(abc: List[Dict[str, Any]], limite: int = 15) -> None:
    print("-" * 110)
    print("TOP PLACAS POR FATURAMENTO")
    print("-" * 110)
    for i, item in enumerate(abc[:limite], start=1):
        print(
            f"{i:02d}. {item['placa']:<12} | "
            f"Classe: {item['classe_abc']} | "
            f"OS: {fmt_int(item['qtd_os']):>4} | "
            f"Fat.: R$ {fmt_moeda_br(item['valor_faturado']):>14} | "
            f"%: {fmt_pct(item['pct_participacao'])} | "
            f"Cliente: {item['cliente_principal']}"
        )


def imprimir_resumo_classes(resumo_classes: List[Dict[str, Any]]) -> None:
    print("-" * 110)
    print("RESUMO POR CLASSE ABC")
    print("-" * 110)
    for item in resumo_classes:
        print(
            f"Classe {item['classe_abc']} | "
            f"Placas: {fmt_int(item['qtd_placas']):>5} | "
            f"OS: {fmt_int(item['qtd_os']):>6} | "
            f"Fat.: R$ {fmt_moeda_br(item['valor_faturado']):>14} | "
            f"%: {fmt_pct(item['pct_participacao'])}"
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
    print("ANALISE CURVA ABC DE PLACAS")
    print("=" * 110)

    caminho_entrada = Path(sys.argv[1]) if len(sys.argv) > 1 else localizar_arquivo_mais_recente()
    if not caminho_entrada.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {caminho_entrada}")

    print(f"Arquivo base utilizado: {caminho_entrada}")

    linhas, colunas = carregar_csv(caminho_entrada)
    print(f"Total de linhas lidas  : {fmt_int(len(linhas))}")
    print(f"Total de colunas       : {fmt_int(len(colunas))}")

    registros = preparar_registros(linhas)
    validos = filtrar_placas_validas(registros)
    resumo_placas = resumir_por_placa(validos)
    abc = curva_abc_placas(resumo_placas)
    resumo_classes = resumo_por_classe(abc)
    resumo_clientes_todas = resumo_clientes_todas_placas(resumo_placas)
    resumo_clientes_recorrentes = resumo_clientes_placas_recorrentes(resumo_placas)
    resumo_executivo = montar_resumo_executivo(abc, resumo_classes)

    imprimir_resumo_executivo(resumo_executivo)
    imprimir_resumo_classes(resumo_classes)
    imprimir_top_abc(abc, limite=15)
    imprimir_top_clientes("TOP CLIENTES - TODAS AS PLACAS", resumo_clientes_todas, limite=10)
    imprimir_top_clientes("TOP CLIENTES - SOMENTE PLACAS RECORRENTES (2+ OS)", resumo_clientes_recorrentes, limite=10)

    pasta_saida = garantir_pasta("saida")
    timestamp = datetime.now().strftime("%d-%m-%Y_%H-%M-%S")

    arquivos = {
        "analise_curva_abc_placas_resumo_executivo": resumo_executivo,
        "analise_curva_abc_placas_detalhada": abc,
        "analise_curva_abc_placas_resumo_classes": resumo_classes,
        "analise_curva_abc_placas_clientes_todas": resumo_clientes_todas,
        "analise_curva_abc_placas_clientes_recorrentes": resumo_clientes_recorrentes,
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
