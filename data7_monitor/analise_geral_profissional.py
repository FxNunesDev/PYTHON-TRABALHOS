import csv
import sys
from collections import defaultdict
from datetime import datetime, date
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

from db import garantir_pasta


# ============================================================
# CONFIGURAÇÃO
# ============================================================
ARQUIVO_PADRAO_GLOB = "base_faturamento_os_*.csv"
ENCODINGS_TENTATIVOS = ("utf-8-sig", "utf-8", "latin-1")
DELIMITADOR = ";"


# ============================================================
# HELPERS GERAIS
# ============================================================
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

    # suporte a formatos BR e EN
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



def fmt_int(valor: int) -> str:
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



def classificar_placa(placa: str) -> str:
    if placa == "SEM_PLACA":
        return "SEM_PLACA"
    if len(placa) == 7:
        return "PLACA_OK"
    return "PLACA_ANALISAR"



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



def sem_info(valor: Any, rotulo: str = "NAO_INFORMADO") -> str:
    texto = limpar_texto(valor)
    return texto if texto else rotulo


# ============================================================
# LEITURA DE ARQUIVO
# ============================================================
def localizar_arquivo_mais_recente() -> Path:
    pasta_saida = Path(__file__).resolve().parent / "saida"
    candidatos = sorted(pasta_saida.glob(ARQUIVO_PADRAO_GLOB), key=lambda p: p.stat().st_mtime, reverse=True)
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


# ============================================================
# PREPARAÇÃO
# ============================================================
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
        item["placa_norm"] = normalizar_placa(item.get("placa_final"))
        item["classificacao_placa"] = classificar_placa(item["placa_norm"])
        item["nome_cliente_base"] = escolher_nome_cliente(item)
        item["grupo_cliente_base"] = escolher_nome_grupo(item)
        item["categoria_cliente_base"] = sem_info(item.get("codcategoriacliente"), "SEM_CATEGORIA")
        item["conceito_cliente_base"] = sem_info(item.get("codconceitocliente"), "SEM_CONCEITO")
        item["tipo_cliente_base"] = sem_info(item.get("tipocliente"), "SEM_TIPO")
        item["faixa_valor_os"] = faixa_faturamento(item["valortotalfaturado"])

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


# ============================================================
# AGREGAÇÕES
# ============================================================
def resumir_por_chave(
    registros: List[Dict[str, Any]],
    chave: str,
    titulo_coluna: str,
    incluir_datas: bool = True,
) -> List[Dict[str, Any]]:
    grupos: Dict[str, Dict[str, Any]] = {}

    for r in registros:
        nome = sem_info(r.get(chave), "NAO_INFORMADO")
        if nome not in grupos:
            grupos[nome] = {
                titulo_coluna: nome,
                "qtd_os": 0,
                "placas": set(),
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
        if r.get("placa_norm") and r.get("placa_norm") != "SEM_PLACA":
            g["placas"].add(r.get("placa_norm"))
        g["valor_servico"] += r.get("valorservico", 0.0)
        g["valor_produto"] += r.get("valorproduto", 0.0)
        g["valor_total"] += r.get("valortotal", 0.0)
        g["valor_faturado"] += r.get("valortotalfaturado", 0.0)

        if incluir_datas:
            dt = r.get("datafaturamento_dt")
            if dt:
                if g["primeira_data"] is None or dt < g["primeira_data"]:
                    g["primeira_data"] = dt
                if g["ultima_data"] is None or dt > g["ultima_data"]:
                    g["ultima_data"] = dt

    saida = []
    for g in grupos.values():
        qtd_os = g["qtd_os"]
        qtd_placas = len(g["placas"])
        valor_faturado = g["valor_faturado"]
        saida.append(
            {
                titulo_coluna: g[titulo_coluna],
                "qtd_os": qtd_os,
                "qtd_placas": qtd_placas,
                "qtd_clientes": len(g["clientes"]),
                "valor_servico": round(g["valor_servico"], 2),
                "valor_produto": round(g["valor_produto"], 2),
                "valor_total": round(g["valor_total"], 2),
                "valor_faturado": round(valor_faturado, 2),
                "ticket_medio_os": round(valor_faturado / qtd_os, 2) if qtd_os else 0.0,
                "ticket_medio_placa": round(valor_faturado / qtd_placas, 2) if qtd_placas else 0.0,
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
                "valor_faturado": 0.0,
                "valor_servico": 0.0,
                "valor_produto": 0.0,
                "placas": set(),
                "clientes": set(),
            }
        g = grupos[nome]
        g["qtd_os"] += 1
        g["valor_faturado"] += r.get("valortotalfaturado", 0.0)
        g["valor_servico"] += r.get("valorservico", 0.0)
        g["valor_produto"] += r.get("valorproduto", 0.0)
        if r.get("placa_norm") and r.get("placa_norm") != "SEM_PLACA":
            g["placas"].add(r.get("placa_norm"))
        g["clientes"].add(r.get("codcliente"))

    linhas = []
    for g in grupos.values():
        qtd_os = g["qtd_os"]
        qtd_placas = len(g["placas"])
        valor_faturado = round(g["valor_faturado"], 2)
        linhas.append(
            {
                titulo_coluna: g[titulo_coluna],
                "qtd_os": qtd_os,
                "qtd_placas": qtd_placas,
                "qtd_clientes": len(g["clientes"]),
                "valor_servico": round(g["valor_servico"], 2),
                "valor_produto": round(g["valor_produto"], 2),
                "valor_faturado": valor_faturado,
                "ticket_medio_os": round(valor_faturado / qtd_os, 2) if qtd_os else 0.0,
                "ticket_medio_placa": round(valor_faturado / qtd_placas, 2) if qtd_placas else 0.0,
            }
        )

    linhas.sort(key=lambda x: x[titulo_coluna])
    return linhas



def resumo_faixa_valor(registros: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return resumo_temporal(registros, "faixa_valor_os", "faixa_valor_os")



def curva_abc_clientes(registros: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    base = resumir_por_chave(registros, "nome_cliente_base", "cliente")
    total = sum(item["valor_faturado"] for item in base)
    acumulado = 0.0
    saida = []
    for item in base:
        valor = item["valor_faturado"]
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



def resumo_classificacao_placa(registros: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return resumir_por_chave(registros, "classificacao_placa", "classificacao_placa")



def montar_resumo_executivo(registros: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    qtd_os = len(registros)
    total_faturado = sum(r["valortotalfaturado"] for r in registros)
    total_servico = sum(r["valorservico"] for r in registros)
    total_produto = sum(r["valorproduto"] for r in registros)
    total_bruto = sum(r["valortotal"] for r in registros)
    placas_validas = {r["placa_norm"] for r in registros if r["placa_norm"] != "SEM_PLACA"}
    clientes = {r["codcliente"] for r in registros if limpar_texto(r["codcliente"])}
    grupos = {r["grupo_cliente_base"] for r in registros if limpar_texto(r["grupo_cliente_base"])}

    datas = [r["datafaturamento_dt"] for r in registros if r.get("datafaturamento_dt")]
    data_min = min(datas) if datas else None
    data_max = max(datas) if datas else None

    classificacao = resumo_classificacao_placa(registros)
    dict_class = {x["classificacao_placa"]: x for x in classificacao}

    ticket_os = total_faturado / qtd_os if qtd_os else 0.0
    ticket_placa = total_faturado / len(placas_validas) if placas_validas else 0.0
    pct_servico = (total_servico / total_faturado * 100) if total_faturado else 0.0
    pct_produto = (total_produto / total_faturado * 100) if total_faturado else 0.0

    resumo = [
        {"indicador": "qtd_os_faturadas", "valor": qtd_os},
        {"indicador": "qtd_placas_unicas", "valor": len(placas_validas)},
        {"indicador": "qtd_clientes_unicos", "valor": len(clientes)},
        {"indicador": "qtd_grupos_unicos", "valor": len(grupos)},
        {"indicador": "total_faturado", "valor": round(total_faturado, 2)},
        {"indicador": "total_servico", "valor": round(total_servico, 2)},
        {"indicador": "total_produto", "valor": round(total_produto, 2)},
        {"indicador": "total_bruto", "valor": round(total_bruto, 2)},
        {"indicador": "ticket_medio_os", "valor": round(ticket_os, 2)},
        {"indicador": "ticket_medio_placa", "valor": round(ticket_placa, 2)},
        {"indicador": "pct_servico_sobre_faturado", "valor": round(pct_servico, 2)},
        {"indicador": "pct_produto_sobre_faturado", "valor": round(pct_produto, 2)},
        {"indicador": "periodo_inicial", "valor": fmt_data(data_min)},
        {"indicador": "periodo_final", "valor": fmt_data(data_max)},
        {"indicador": "qtd_os_sem_placa", "valor": dict_class.get("SEM_PLACA", {}).get("qtd_os", 0)},
        {"indicador": "qtd_os_placa_ok", "valor": dict_class.get("PLACA_OK", {}).get("qtd_os", 0)},
        {"indicador": "qtd_os_placa_analisar", "valor": dict_class.get("PLACA_ANALISAR", {}).get("qtd_os", 0)},
        {"indicador": "faturamento_sem_placa", "valor": round(dict_class.get("SEM_PLACA", {}).get("valor_faturado", 0.0), 2)},
        {"indicador": "faturamento_placa_ok", "valor": round(dict_class.get("PLACA_OK", {}).get("valor_faturado", 0.0), 2)},
        {"indicador": "faturamento_placa_analisar", "valor": round(dict_class.get("PLACA_ANALISAR", {}).get("valor_faturado", 0.0), 2)},
    ]
    return resumo


# ============================================================
# CSV
# ============================================================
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


# ============================================================
# TERMINAL
# ============================================================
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
            f"Placas: {fmt_int(item.get('qtd_placas', 0)):>6} | "
            f"Fat.: R$ {fmt_moeda_br(item.get('valor_faturado', 0)):>14} | "
            f"Tk OS: R$ {fmt_moeda_br(item.get('ticket_medio_os', 0)):>12}"
        )



def imprimir_resumo_executivo(resumo: List[Dict[str, Any]]) -> None:
    mapa = {item["indicador"]: item["valor"] for item in resumo}
    print("=" * 110)
    print("ANALISE GERAL PROFISSIONAL - RESUMO EXECUTIVO")
    print("=" * 110)
    print(f"Qtd. OS faturadas         : {fmt_int(mapa['qtd_os_faturadas'])}")
    print(f"Qtd. placas únicas       : {fmt_int(mapa['qtd_placas_unicas'])}")
    print(f"Qtd. clientes únicos     : {fmt_int(mapa['qtd_clientes_unicos'])}")
    print(f"Qtd. grupos únicos       : {fmt_int(mapa['qtd_grupos_unicos'])}")
    print(f"Período inicial          : {mapa['periodo_inicial']}")
    print(f"Período final            : {mapa['periodo_final']}")
    print("-" * 110)
    print(f"Faturamento total        : R$ {fmt_moeda_br(mapa['total_faturado'])}")
    print(f"Total serviço            : R$ {fmt_moeda_br(mapa['total_servico'])}")
    print(f"Total produto            : R$ {fmt_moeda_br(mapa['total_produto'])}")
    print(f"Total bruto              : R$ {fmt_moeda_br(mapa['total_bruto'])}")
    print(f"Ticket médio por OS      : R$ {fmt_moeda_br(mapa['ticket_medio_os'])}")
    print(f"Ticket médio por placa   : R$ {fmt_moeda_br(mapa['ticket_medio_placa'])}")
    print(f"% serviço / faturado     : {fmt_pct(mapa['pct_servico_sobre_faturado'])}")
    print(f"% produto / faturado     : {fmt_pct(mapa['pct_produto_sobre_faturado'])}")
    print("-" * 110)
    print(f"OS sem placa             : {fmt_int(mapa['qtd_os_sem_placa'])}")
    print(f"OS placa ok              : {fmt_int(mapa['qtd_os_placa_ok'])}")
    print(f"OS placa analisar        : {fmt_int(mapa['qtd_os_placa_analisar'])}")
    print(f"Faturamento sem placa    : R$ {fmt_moeda_br(mapa['faturamento_sem_placa'])}")
    print(f"Faturamento placa ok     : R$ {fmt_moeda_br(mapa['faturamento_placa_ok'])}")
    print(f"Faturamento placa analisar: R$ {fmt_moeda_br(mapa['faturamento_placa_analisar'])}")


# ============================================================
# MAIN
# ============================================================
def main() -> None:
    print("=" * 110)
    print("ANALISE GERAL PROFISSIONAL")
    print("=" * 110)

    caminho_entrada = Path(sys.argv[1]) if len(sys.argv) > 1 else localizar_arquivo_mais_recente()
    if not caminho_entrada.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {caminho_entrada}")

    print(f"Arquivo base utilizado: {caminho_entrada}")

    linhas, colunas = carregar_csv(caminho_entrada)
    print(f"Total de linhas lidas  : {fmt_int(len(linhas))}")
    print(f"Total de colunas       : {fmt_int(len(colunas))}")

    registros = preparar_registros(linhas)

    resumo_executivo = montar_resumo_executivo(registros)
    resumo_clientes = resumir_por_chave(registros, "nome_cliente_base", "cliente")
    resumo_grupos = resumir_por_chave(registros, "grupo_cliente_base", "grupo_cliente")
    resumo_placas = resumir_por_chave(registros, "placa_norm", "placa")
    resumo_classificacao = resumo_classificacao_placa(registros)
    resumo_tipo_cliente = resumir_por_chave(registros, "tipo_cliente_base", "tipo_cliente")
    resumo_categoria_cliente = resumir_por_chave(registros, "categoria_cliente_base", "categoria_cliente")
    resumo_conceito_cliente = resumir_por_chave(registros, "conceito_cliente_base", "conceito_cliente")
    resumo_mensal = resumo_temporal(registros, "ano_mes", "ano_mes")
    resumo_semanal = resumo_temporal(registros, "ano_semana", "ano_semana")
    resumo_faixas = resumo_faixa_valor(registros)
    abc_clientes = curva_abc_clientes(registros)

    imprimir_resumo_executivo(resumo_executivo)
    imprimir_top("TOP 10 CLIENTES", resumo_clientes, "cliente", 10)
    imprimir_top("TOP 10 GRUPOS DE CLIENTE", resumo_grupos, "grupo_cliente", 10)
    imprimir_top("TOP 10 PLACAS", resumo_placas, "placa", 10)

    pasta_saida = garantir_pasta("saida")
    timestamp = datetime.now().strftime("%d-%m-%Y_%H-%M-%S")

    arquivos = {
        "analise_resumo_executivo": resumo_executivo,
        "analise_resumo_clientes": resumo_clientes,
        "analise_curva_abc_clientes": abc_clientes,
        "analise_resumo_grupos": resumo_grupos,
        "analise_resumo_placas": resumo_placas,
        "analise_resumo_classificacao_placa": resumo_classificacao,
        "analise_resumo_tipo_cliente": resumo_tipo_cliente,
        "analise_resumo_categoria_cliente": resumo_categoria_cliente,
        "analise_resumo_conceito_cliente": resumo_conceito_cliente,
        "analise_resumo_mensal": resumo_mensal,
        "analise_resumo_semanal": resumo_semanal,
        "analise_resumo_faixa_valor": resumo_faixas,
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
