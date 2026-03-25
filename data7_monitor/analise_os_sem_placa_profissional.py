import csv
import re
import sys
from collections import Counter
from datetime import datetime, date
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from db import executar_query
from queries_data7 import QUERY_BASE_FATURAMENTO_OS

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

def carregar_base_sql() -> list[dict]:
    df = executar_query(QUERY_BASE_FATURAMENTO_OS)
    print(f"Total de registros carregados: {fmt_int(len(df))}")
    print(f"Total de colunas carregadas : {fmt_int(len(df.columns))}")
    return df.to_dict(orient="records")


def normalizar_placa(valor: Any) -> str:
    placa = limpar_texto(valor).upper().replace(" ", "").replace("-", "")
    if not placa:
        return "SEM_PLACA"
    if placa in {"SEMPLACA", "SEM_PLACA", "NÃOINFORMADO", "NAOINFORMADO", "0", "NAN", "NONE"}:
        return "SEM_PLACA"
    return placa


def sem_info(valor: Any, rotulo: str = "NAO_INFORMADO") -> str:
    texto = limpar_texto(valor)
    return texto if texto else rotulo


def escolher_nome_cliente(item: Dict[str, Any]) -> str:
    return (
        limpar_texto(item.get("nomefantasia"))
        or limpar_texto(item.get("nome_cliente_cadastro"))
        or limpar_texto(item.get("nomecliente_os"))
        or f"CLIENTE_{limpar_texto(item.get('codcliente')) or 'NAO_IDENTIFICADO'}"
    )


def escolher_nome_grupo(item: Dict[str, Any]) -> str:
    cod = limpar_texto(item.get("codgrupocliente"))
    return cod if cod else "SEM_GRUPO"


def faixa_faturamento(valor: float) -> str:
    if valor <= 300:
        return "01_ATE_300"
    if valor <= 500:
        return "02_301_A_500"
    if valor <= 1000:
        return "03_501_A_1000"
    if valor <= 3000:
        return "04_1001_A_3000"
    if valor <= 5000:
        return "05_3001_A_5000"
    return "06_ACIMA_5000"


PLACA_MERCOSUL = re.compile(r"\b([A-Z]{3}[0-9][A-Z0-9][0-9]{2})\b")
PLACA_ANTIGA = re.compile(r"\b([A-Z]{3}[0-9]{4})\b")


def detectar_placa_no_texto(texto: str) -> str:
    texto = limpar_texto(texto).upper()
    if not texto:
        return ""

    for padrao in (PLACA_MERCOSUL, PLACA_ANTIGA):
        m = padrao.search(texto)
        if m:
            return m.group(1)
    return ""


def resumir_texto_causa(texto: str) -> str:
    texto_limpo = limpar_texto(texto)
    if not texto_limpo:
        return "SEM_INFORMACAO_COMPLEMENTAR"

    texto_upper = texto_limpo.upper()

    if "PLACA:" in texto_upper:
        placa_detectada = detectar_placa_no_texto(texto_upper)
        if placa_detectada:
            return "TEM_PLACA_NO_TEXTO"
        return "TEXTO_COM_PLACA_NAO_CAPTURADA"

    if "PEDIDO" in texto_upper or "OC" in texto_upper:
        return "PEDIDO_SEM_PLACA"
    if "DIARIA" in texto_upper or "DIÁRIA" in texto_upper:
        return "DIARIA_SEM_PLACA"
    if "ATACADO" in texto_upper:
        return "ATACADO_SEM_PLACA"
    if "GERAL" in texto_upper:
        return "SERVICO_GERAL"
    if "TREINAMENTO" in texto_upper or "TESTE" in texto_upper:
        return "REGISTRO_INTERNO_TESTE"
    return "SEM_PISTA_CLARA"


def resumir_texto_curto(texto: str, limite: int = 120) -> str:
    texto = " ".join(limpar_texto(texto).split())
    if len(texto) <= limite:
        return texto
    return texto[:limite].rstrip() + "..."


def preparar_registros(linhas: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    registros = []

    for linha in linhas:
        item = dict(linha)
        item["codempresa"] = sem_info(item.get("codempresa"), "0")
        item["codordemservico"] = sem_info(item.get("codordemservico"), "0")
        item["codcliente"] = sem_info(item.get("codcliente"), "0")
        item["status"] = sem_info(item.get("status"), "")
        item["valorservico"] = to_float(item.get("valorservico"))
        item["valorproduto"] = to_float(item.get("valorproduto"))
        item["valortotal"] = to_float(item.get("valortotal"))
        item["valortotalfaturado"] = to_float(item.get("valortotalfaturado"))
        item["data_abertura_dt"] = parse_data(item.get("data_abertura"))
        item["datafaturamento_dt"] = parse_data(item.get("datafaturamento"))
        item["datafechamento_dt"] = parse_data(item.get("datafechamento"))

        placa_fonte = item.get("placa_final", item.get("placa", ""))
        item["placa_norm"] = normalizar_placa(placa_fonte)

        item["nome_cliente_base"] = escolher_nome_cliente(item)
        item["grupo_cliente_base"] = escolher_nome_grupo(item)
        item["categoria_cliente_base"] = sem_info(item.get("codcategoriacliente"), "SEM_CATEGORIA")
        item["conceito_cliente_base"] = sem_info(item.get("codconceitocliente"), "SEM_CONCEITO")
        item["tipo_cliente_base"] = sem_info(item.get("tipocliente"), "SEM_TIPO")
        item["faixa_valor_os"] = faixa_faturamento(item["valortotalfaturado"])

        info = limpar_texto(item.get("informacoescomplementares"))
        item["tem_info_complementar"] = "SIM" if info else "NAO"
        item["placa_detectada_no_texto"] = detectar_placa_no_texto(info)
        item["hipotese_causa_sem_placa"] = resumir_texto_causa(info)
        item["texto_resumo_info"] = resumir_texto_curto(info, 120)

        dtfat = item["datafaturamento_dt"]
        if dtfat:
            iso = dtfat.isocalendar()
            item["ano"] = dtfat.year
            item["mes"] = dtfat.month
            item["ano_mes"] = f"{dtfat.year}-{dtfat.month:02d}"
            item["ano_semana"] = f"{iso.year}-W{iso.week:02d}"
            item["mes_referencia"] = dtfat.strftime("%m/%Y")
            item["dia_faturamento"] = dtfat.strftime("%d/%m/%Y")
        else:
            item["ano"] = ""
            item["mes"] = ""
            item["ano_mes"] = "SEM_DATA"
            item["ano_semana"] = "SEM_DATA"
            item["mes_referencia"] = "SEM_DATA"
            item["dia_faturamento"] = "SEM_DATA"

        registros.append(item)

    return registros


def filtrar_sem_placa(registros: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [r for r in registros if r.get("placa_norm") == "SEM_PLACA"]


def resumir_por_chave(registros: List[Dict[str, Any]], chave: str, titulo_coluna: str) -> List[Dict[str, Any]]:
    grupos: Dict[str, Dict[str, Any]] = {}

    for r in registros:
        nome = sem_info(r.get(chave), "NAO_INFORMADO")
        if nome not in grupos:
            grupos[nome] = {
                titulo_coluna: nome,
                "qtd_os": 0,
                "clientes": set(),
                "valor_servico": 0.0,
                "valor_produto": 0.0,
                "valor_total": 0.0,
                "valor_faturado": 0.0,
                "primeira_data": None,
                "ultima_data": None,
            }

        g = grupos[nome]
        g["qtd_os"] += 1
        g["clientes"].add(r.get("codcliente"))
        g["valor_servico"] += r.get("valorservico", 0.0)
        g["valor_produto"] += r.get("valorproduto", 0.0)
        g["valor_total"] += r.get("valortotal", 0.0)
        g["valor_faturado"] += r.get("valortotalfaturado", 0.0)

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
        saida.append(
            {
                titulo_coluna: g[titulo_coluna],
                "qtd_os": qtd_os,
                "qtd_clientes": len(g["clientes"]),
                "valor_servico": round(g["valor_servico"], 2),
                "valor_produto": round(g["valor_produto"], 2),
                "valor_total": round(g["valor_total"], 2),
                "valor_faturado": round(valor_faturado, 2),
                "ticket_medio_os": round(valor_faturado / qtd_os, 2) if qtd_os else 0.0,
                "primeira_data_faturamento": fmt_data(g["primeira_data"]),
                "ultima_data_faturamento": fmt_data(g["ultima_data"]),
            }
        )

    saida.sort(key=lambda x: x["valor_faturado"], reverse=True)
    return saida


def resumo_temporal(registros: List[Dict[str, Any]], chave: str, titulo_coluna: str) -> List[Dict[str, Any]]:
    grupos: Dict[str, Dict[str, Any]] = {}
    for r in registros:
        nome = sem_info(r.get(chave), "SEM_DATA")
        if nome not in grupos:
            grupos[nome] = {
                titulo_coluna: nome,
                "qtd_os": 0,
                "qtd_clientes": set(),
                "valor_servico": 0.0,
                "valor_produto": 0.0,
                "valor_faturado": 0.0,
            }

        g = grupos[nome]
        g["qtd_os"] += 1
        g["qtd_clientes"].add(r.get("codcliente"))
        g["valor_servico"] += r.get("valorservico", 0.0)
        g["valor_produto"] += r.get("valorproduto", 0.0)
        g["valor_faturado"] += r.get("valortotalfaturado", 0.0)

    linhas = []
    for g in grupos.values():
        qtd_os = g["qtd_os"]
        valor_faturado = g["valor_faturado"]
        linhas.append(
            {
                titulo_coluna: g[titulo_coluna],
                "qtd_os": qtd_os,
                "qtd_clientes": len(g["qtd_clientes"]),
                "valor_servico": round(g["valor_servico"], 2),
                "valor_produto": round(g["valor_produto"], 2),
                "valor_faturado": round(valor_faturado, 2),
                "ticket_medio_os": round(valor_faturado / qtd_os, 2) if qtd_os else 0.0,
            }
        )

    linhas.sort(key=lambda x: x[titulo_coluna])
    return linhas


def montar_resumo_executivo(registros_sem_placa: List[Dict[str, Any]], registros_total: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    qtd_os_sem_placa = len(registros_sem_placa)
    qtd_os_total = len(registros_total)

    faturamento_sem_placa = sum(r["valortotalfaturado"] for r in registros_sem_placa)
    faturamento_total = sum(r["valortotalfaturado"] for r in registros_total)
    total_servico = sum(r["valorservico"] for r in registros_sem_placa)
    total_produto = sum(r["valorproduto"] for r in registros_sem_placa)

    clientes = {r["codcliente"] for r in registros_sem_placa if limpar_texto(r["codcliente"])}
    grupos = {r["grupo_cliente_base"] for r in registros_sem_placa if limpar_texto(r["grupo_cliente_base"])}

    datas = [r["datafaturamento_dt"] for r in registros_sem_placa if r.get("datafaturamento_dt")]
    data_min = min(datas) if datas else None
    data_max = max(datas) if datas else None

    qtd_com_info = sum(1 for r in registros_sem_placa if r.get("tem_info_complementar") == "SIM")
    qtd_com_placa_no_texto = sum(1 for r in registros_sem_placa if limpar_texto(r.get("placa_detectada_no_texto")))
    pct_qtd = (qtd_os_sem_placa / qtd_os_total * 100) if qtd_os_total else 0.0
    pct_valor = (faturamento_sem_placa / faturamento_total * 100) if faturamento_total else 0.0
    ticket_os = (faturamento_sem_placa / qtd_os_sem_placa) if qtd_os_sem_placa else 0.0

    return [
        {"indicador": "qtd_os_sem_placa", "valor": qtd_os_sem_placa},
        {"indicador": "qtd_os_total", "valor": qtd_os_total},
        {"indicador": "pct_qtd_os_sem_placa", "valor": round(pct_qtd, 2)},
        {"indicador": "faturamento_sem_placa", "valor": round(faturamento_sem_placa, 2)},
        {"indicador": "faturamento_total", "valor": round(faturamento_total, 2)},
        {"indicador": "pct_faturamento_sem_placa", "valor": round(pct_valor, 2)},
        {"indicador": "ticket_medio_os_sem_placa", "valor": round(ticket_os, 2)},
        {"indicador": "total_servico_sem_placa", "valor": round(total_servico, 2)},
        {"indicador": "total_produto_sem_placa", "valor": round(total_produto, 2)},
        {"indicador": "qtd_clientes_sem_placa", "valor": len(clientes)},
        {"indicador": "qtd_grupos_sem_placa", "valor": len(grupos)},
        {"indicador": "qtd_com_info_complementar", "valor": qtd_com_info},
        {"indicador": "qtd_com_placa_detectada_no_texto", "valor": qtd_com_placa_no_texto},
        {"indicador": "periodo_inicial_sem_placa", "valor": fmt_data(data_min)},
        {"indicador": "periodo_final_sem_placa", "valor": fmt_data(data_max)},
    ]


def resumo_top_textos(registros: List[Dict[str, Any]], limite: int = 30) -> List[Dict[str, Any]]:
    contador = Counter()
    valor_por_texto: Dict[str, float] = {}
    exemplos: Dict[str, str] = {}

    for r in registros:
        texto = r.get("texto_resumo_info") or "SEM_INFORMACAO_COMPLEMENTAR"
        contador[texto] += 1
        valor_por_texto[texto] = valor_por_texto.get(texto, 0.0) + r.get("valortotalfaturado", 0.0)
        exemplos[texto] = limpar_texto(r.get("informacoescomplementares"))

    saida = []
    for texto, qtd in contador.most_common(limite):
        valor = valor_por_texto.get(texto, 0.0)
        saida.append(
            {
                "texto_resumo_info": texto,
                "qtd_os": qtd,
                "valor_faturado": round(valor, 2),
                "ticket_medio_os": round(valor / qtd, 2) if qtd else 0.0,
                "exemplo_completo": exemplos.get(texto, ""),
            }
        )
    return saida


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
    print("ANALISE OS SEM PLACA - RESUMO EXECUTIVO")
    print("=" * 110)
    print(f"Qtd. OS sem placa            : {fmt_int(mapa['qtd_os_sem_placa'])}")
    print(f"Qtd. OS total                : {fmt_int(mapa['qtd_os_total'])}")
    print(f"% qtd OS sem placa           : {fmt_pct(mapa['pct_qtd_os_sem_placa'])}")
    print(f"Faturamento sem placa        : R$ {fmt_moeda_br(mapa['faturamento_sem_placa'])}")
    print(f"Faturamento total            : R$ {fmt_moeda_br(mapa['faturamento_total'])}")
    print(f"% faturamento sem placa      : {fmt_pct(mapa['pct_faturamento_sem_placa'])}")
    print(f"Ticket médio OS sem placa    : R$ {fmt_moeda_br(mapa['ticket_medio_os_sem_placa'])}")
    print(f"Total serviço sem placa      : R$ {fmt_moeda_br(mapa['total_servico_sem_placa'])}")
    print(f"Total produto sem placa      : R$ {fmt_moeda_br(mapa['total_produto_sem_placa'])}")
    print(f"Qtd. clientes sem placa      : {fmt_int(mapa['qtd_clientes_sem_placa'])}")
    print(f"Qtd. grupos sem placa        : {fmt_int(mapa['qtd_grupos_sem_placa'])}")
    print(f"Qtd. com info complementar   : {fmt_int(mapa['qtd_com_info_complementar'])}")
    print(f"Qtd. com placa detectada txt : {fmt_int(mapa['qtd_com_placa_detectada_no_texto'])}")
    print(f"Período inicial              : {mapa['periodo_inicial_sem_placa']}")
    print(f"Período final                : {mapa['periodo_final_sem_placa']}")


def imprimir_top(titulo: str, registros: List[Dict[str, Any]], chave_nome: str, limite: int = 10) -> None:
    print("-" * 110)
    print(titulo)
    print("-" * 110)
    if not registros:
        print("Nenhum dado encontrado.")
        return
    for i, item in enumerate(registros[:limite], start=1):
        nome = item.get(chave_nome, "")
        print(
            f"{i:02d}. {nome:<40} | OS: {fmt_int(item.get('qtd_os', 0)):>6} | "
            f"Fat.: R$ {fmt_moeda_br(item.get('valor_faturado', 0)):>14} | "
            f"Tk OS: R$ {fmt_moeda_br(item.get('ticket_medio_os', 0)):>12}"
        )


def main() -> None:
    print("=" * 110)
    print("ANALISE OS SEM PLACA PROFISSIONAL")
    print("=" * 110)

    print("Carregando base do Data7 via SQL...")
    linhas = carregar_base_sql()
    colunas = list(linhas[0].keys()) if linhas else []

    print(f"Total de linhas lidas  : {fmt_int(len(linhas))}")
    print(f"Total de colunas       : {fmt_int(len(colunas))}")

    registros_total = preparar_registros(linhas)
    registros_sem_placa = filtrar_sem_placa(registros_total)

    resumo_executivo = montar_resumo_executivo(registros_sem_placa, registros_total)
    resumo_clientes = resumir_por_chave(registros_sem_placa, "nome_cliente_base", "cliente")
    resumo_grupos = resumir_por_chave(registros_sem_placa, "grupo_cliente_base", "grupo_cliente")
    resumo_tipo_cliente = resumir_por_chave(registros_sem_placa, "tipo_cliente_base", "tipo_cliente")
    resumo_categoria_cliente = resumir_por_chave(registros_sem_placa, "categoria_cliente_base", "categoria_cliente")
    resumo_conceito_cliente = resumir_por_chave(registros_sem_placa, "conceito_cliente_base", "conceito_cliente")
    resumo_causas = resumir_por_chave(registros_sem_placa, "hipotese_causa_sem_placa", "hipotese_causa_sem_placa")
    resumo_tem_info = resumir_por_chave(registros_sem_placa, "tem_info_complementar", "tem_info_complementar")
    resumo_mensal = resumo_temporal(registros_sem_placa, "ano_mes", "ano_mes")
    resumo_semanal = resumo_temporal(registros_sem_placa, "ano_semana", "ano_semana")
    resumo_faixas = resumo_temporal(registros_sem_placa, "faixa_valor_os", "faixa_valor_os")
    resumo_textos = resumo_top_textos(registros_sem_placa, limite=30)

    base_detalhada = []
    for r in registros_sem_placa:
        base_detalhada.append(
            {
                "codempresa": r.get("codempresa"),
                "codordemservico": r.get("codordemservico"),
                "codcliente": r.get("codcliente"),
                "cliente": r.get("nome_cliente_base"),
                "grupo_cliente": r.get("grupo_cliente_base"),
                "tipo_cliente": r.get("tipo_cliente_base"),
                "categoria_cliente": r.get("categoria_cliente_base"),
                "conceito_cliente": r.get("conceito_cliente_base"),
                "status": r.get("status"),
                "data_abertura": fmt_data(r.get("data_abertura_dt")),
                "data_faturamento": fmt_data(r.get("datafaturamento_dt")),
                "valor_servico": round(r.get("valorservico", 0.0), 2),
                "valor_produto": round(r.get("valorproduto", 0.0), 2),
                "valor_total": round(r.get("valortotal", 0.0), 2),
                "valor_faturado": round(r.get("valortotalfaturado", 0.0), 2),
                "placa_os": limpar_texto(r.get("placa_os")),
                "placa_extraida_info": limpar_texto(r.get("placa_extraida_info")),
                "placa_final": limpar_texto(r.get("placa_final")),
                "origem_placa": limpar_texto(r.get("origem_placa")),
                "placa_detectada_no_texto": limpar_texto(r.get("placa_detectada_no_texto")),
                "hipotese_causa_sem_placa": r.get("hipotese_causa_sem_placa"),
                "tem_info_complementar": r.get("tem_info_complementar"),
                "faixa_valor_os": r.get("faixa_valor_os"),
                "ano_mes": r.get("ano_mes"),
                "ano_semana": r.get("ano_semana"),
                "informacoescomplementares": limpar_texto(r.get("informacoescomplementares")),
            }
        )

    imprimir_resumo_executivo(resumo_executivo)
    imprimir_top("TOP 10 CLIENTES - OS SEM PLACA", resumo_clientes, "cliente", 10)
    imprimir_top("TOP 10 GRUPOS - OS SEM PLACA", resumo_grupos, "grupo_cliente", 10)
    imprimir_top("TOP 10 HIPOTESES DE CAUSA", resumo_causas, "hipotese_causa_sem_placa", 10)

    pasta_saida = garantir_pasta("saida")
    timestamp = datetime.now().strftime("%d-%m-%Y_%H-%M-%S")

    arquivos = {
        "analise_sem_placa_resumo_executivo": resumo_executivo,
        "analise_sem_placa_clientes": resumo_clientes,
        "analise_sem_placa_grupos": resumo_grupos,
        "analise_sem_placa_tipo_cliente": resumo_tipo_cliente,
        "analise_sem_placa_categoria_cliente": resumo_categoria_cliente,
        "analise_sem_placa_conceito_cliente": resumo_conceito_cliente,
        "analise_sem_placa_causas": resumo_causas,
        "analise_sem_placa_tem_info": resumo_tem_info,
        "analise_sem_placa_resumo_mensal": resumo_mensal,
        "analise_sem_placa_resumo_semanal": resumo_semanal,
        "analise_sem_placa_faixa_valor": resumo_faixas,
        "analise_sem_placa_top_textos": resumo_textos,
        "analise_sem_placa_base_detalhada": base_detalhada,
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
