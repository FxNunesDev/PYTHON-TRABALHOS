import csv
import os
import re
from datetime import datetime, date
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import psycopg2
from dotenv import load_dotenv


load_dotenv()

DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT")
DB_NAME = os.getenv("DB_NAME")
DB_USER = os.getenv("DB_USER")
DB_PASS = os.getenv("DB_PASS")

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
    if placa in {"SEMPLACA", "SEM_PLACA", "NAN", "NONE", "0"}:
        return "SEM_PLACA"
    return placa


PLACA_MERCOSUL = re.compile(r"\b([A-Z]{3}[0-9][A-Z0-9][0-9]{2})\b")
PLACA_ANTIGA = re.compile(r"\b([A-Z]{3}[0-9]{4})\b")


def extrair_placa_do_texto(texto: str) -> str:
    texto = limpar_texto(texto).upper()
    if not texto:
        return ""
    for padrao in (PLACA_MERCOSUL, PLACA_ANTIGA):
        m = padrao.search(texto)
        if m:
            return m.group(1)
    return ""


def classificar_faixa_dias(dias: int) -> str:
    if dias <= 7:
        return "01_ATE_7_DIAS"
    if dias <= 15:
        return "02_8_A_15_DIAS"
    if dias <= 30:
        return "03_16_A_30_DIAS"
    if dias <= 60:
        return "04_31_A_60_DIAS"
    if dias <= 90:
        return "05_61_A_90_DIAS"
    return "06_ACIMA_90_DIAS"


def classificar_prioridade(dias_aberto: int, atraso_previsto: int, valor: float) -> str:
    if dias_aberto > 90 or atraso_previsto > 15 or valor >= 10000:
        return "CRITICA"
    if dias_aberto > 60 or atraso_previsto > 7 or valor >= 5000:
        return "ALTA"
    if dias_aberto > 30 or atraso_previsto > 0 or valor >= 2000:
        return "MEDIA"
    return "NORMAL"


def classificar_tipo_valor(valor: float) -> str:
    if valor <= 0:
        return "SEM_VALOR"
    if valor <= 10:
        return "VALOR_SIMBOLICO"
    if valor <= 300:
        return "VALOR_BAIXO"
    if valor <= 3000:
        return "VALOR_MEDIO"
    return "VALOR_ALTO"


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


def buscar_os_abertas(cur):
    cur.execute("""
        SELECT
            os.codempresa,
            os.codordemservico,
            os.codcliente,
            os.data AS data_abertura,
            os.datafaturamento,
            os.datafechamento,
            os.dataprevisaoentrega,
            os.status,
            os.placa AS placa_os,
            os.informacoescomplementares,
            os.nomecliente AS nomecliente_os,
            os.valorservico,
            os.valorproduto,
            os.valortotal,
            os.valortotalfaturado,
            c.nome AS nome_cliente_cadastro,
            c.nomefantasia,
            c.codgrupocliente,
            c.codcategoriacliente,
            c.codconceitocliente,
            c.tipocliente
        FROM dbo.ordemservico os
        LEFT JOIN dbo.cliente c
            ON os.codcliente = c.codcliente
        WHERE os.datafaturamento IS NULL
          AND COALESCE(os.valortotalfaturado, 0) = 0
          AND COALESCE(os.datacancelamento, DATE '1900-01-01') = DATE '1900-01-01'
          AND COALESCE(os.status, '') <> 'F'
        ORDER BY os.data ASC, os.codordemservico ASC;
    """)
    return cur.fetchall(), [desc[0] for desc in cur.description]


def escolher_nome_cliente(item: Dict[str, Any]) -> str:
    return (
        limpar_texto(item.get("nomefantasia"))
        or limpar_texto(item.get("nome_cliente_cadastro"))
        or limpar_texto(item.get("nomecliente_os"))
        or f"CLIENTE_{limpar_texto(item.get('codcliente')) or 'NAO_IDENTIFICADO'}"
    )


def preparar_registros(linhas: List[Tuple], colunas: List[str]) -> List[Dict[str, Any]]:
    hoje = datetime.now().date()
    registros = []

    for linha in linhas:
        item = dict(zip(colunas, linha))

        data_abertura = parse_data(item.get("data_abertura"))
        data_prevista = parse_data(item.get("dataprevisaoentrega"))
        placa_os = limpar_texto(item.get("placa_os"))
        placa_extraida = extrair_placa_do_texto(limpar_texto(item.get("informacoescomplementares")))
        placa_final = normalizar_placa(placa_os or placa_extraida)

        if placa_os:
            origem_placa = "placa_os"
        elif placa_extraida:
            origem_placa = "info_complementar"
        else:
            origem_placa = "sem_placa"

        dias_aberto = 0
        if data_abertura:
            dias_aberto = max((hoje - data_abertura.date()).days, 0)

        atraso_previsto = 0
        if data_prevista:
            atraso_previsto = (hoje - data_prevista.date()).days

        valor_total = round(to_float(item.get("valortotal")), 2)
        valor_servico = round(to_float(item.get("valorservico")), 2)
        valor_produto = round(to_float(item.get("valorproduto")), 2)

        registros.append({
            "codempresa": limpar_texto(item.get("codempresa")),
            "codordemservico": limpar_texto(item.get("codordemservico")),
            "codcliente": limpar_texto(item.get("codcliente")),
            "cliente": escolher_nome_cliente(item),
            "grupo_cliente": limpar_texto(item.get("codgrupocliente")) or "SEM_GRUPO",
            "categoria_cliente": limpar_texto(item.get("codcategoriacliente")) or "SEM_CATEGORIA",
            "conceito_cliente": limpar_texto(item.get("codconceitocliente")) or "SEM_CONCEITO",
            "tipo_cliente": limpar_texto(item.get("tipocliente")) or "SEM_TIPO",
            "status": limpar_texto(item.get("status")),
            "data_abertura": fmt_data(data_abertura),
            "data_previsao_entrega": fmt_data(data_prevista),
            "dias_aberto": dias_aberto,
            "dias_atraso_previsto": atraso_previsto if data_prevista else 0,
            "faixa_dias_aberto": classificar_faixa_dias(dias_aberto),
            "valor_servico": valor_servico,
            "valor_produto": valor_produto,
            "valor_total_estimado": valor_total,
            "tipo_valor": classificar_tipo_valor(valor_total),
            "prioridade": classificar_prioridade(dias_aberto, atraso_previsto if data_prevista else 0, valor_total),
            "placa_os": placa_os,
            "placa_extraida_info": placa_extraida,
            "placa_final": placa_final,
            "origem_placa": origem_placa,
            "tem_previsao_entrega": "SIM" if data_prevista else "NAO",
            "informacoescomplementares": limpar_texto(item.get("informacoescomplementares")),
        })

    return registros


def resumir_por_chave(registros: List[Dict[str, Any]], chave: str, titulo: str) -> List[Dict[str, Any]]:
    grupos: Dict[str, Dict[str, Any]] = {}

    for r in registros:
        nome = limpar_texto(r.get(chave)) or "NAO_INFORMADO"
        if nome not in grupos:
            grupos[nome] = {
                titulo: nome,
                "qtd_os": 0,
                "qtd_placas": set(),
                "valor_total_estimado": 0.0,
                "dias_aberto_total": 0,
                "qtd_critica": 0,
                "qtd_alta": 0,
                "qtd_sem_previsao": 0,
            }

        g = grupos[nome]
        g["qtd_os"] += 1
        if r.get("placa_final") and r.get("placa_final") != "SEM_PLACA":
            g["qtd_placas"].add(r["placa_final"])
        g["valor_total_estimado"] += to_float(r.get("valor_total_estimado"))
        g["dias_aberto_total"] += int(r.get("dias_aberto", 0))
        if r.get("prioridade") == "CRITICA":
            g["qtd_critica"] += 1
        if r.get("prioridade") == "ALTA":
            g["qtd_alta"] += 1
        if r.get("tem_previsao_entrega") == "NAO":
            g["qtd_sem_previsao"] += 1

    saida = []
    for g in grupos.values():
        qtd_os = g["qtd_os"]
        saida.append({
            titulo: g[titulo],
            "qtd_os": qtd_os,
            "qtd_placas": len(g["qtd_placas"]),
            "valor_total_estimado": round(g["valor_total_estimado"], 2),
            "ticket_medio_os": round(g["valor_total_estimado"] / qtd_os, 2) if qtd_os else 0.0,
            "dias_aberto_medio": round(g["dias_aberto_total"] / qtd_os, 2) if qtd_os else 0.0,
            "qtd_critica": g["qtd_critica"],
            "qtd_alta": g["qtd_alta"],
            "qtd_sem_previsao": g["qtd_sem_previsao"],
        })

    saida.sort(key=lambda x: (-x["qtd_critica"], -x["dias_aberto_medio"], -x["valor_total_estimado"], x[titulo]))
    return saida


def resumo_exec(registros: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    qtd_os = len(registros)
    placas_validas = {r["placa_final"] for r in registros if r.get("placa_final") != "SEM_PLACA"}
    valor_total = sum(to_float(r["valor_total_estimado"]) for r in registros)
    dias = [int(r["dias_aberto"]) for r in registros]
    criticas = sum(1 for r in registros if r.get("prioridade") == "CRITICA")
    altas = sum(1 for r in registros if r.get("prioridade") == "ALTA")
    sem_placa = sum(1 for r in registros if r.get("placa_final") == "SEM_PLACA")
    atrasadas = sum(1 for r in registros if int(r.get("dias_atraso_previsto", 0)) > 0)
    sem_previsao = sum(1 for r in registros if r.get("tem_previsao_entrega") == "NAO")
    valor_critico = sum(to_float(r["valor_total_estimado"]) for r in registros if r.get("prioridade") == "CRITICA")

    return [
        {"indicador": "qtd_os_abertas", "valor": qtd_os},
        {"indicador": "qtd_placas_abertas", "valor": len(placas_validas)},
        {"indicador": "qtd_os_sem_placa", "valor": sem_placa},
        {"indicador": "valor_total_estimado", "valor": round(valor_total, 2)},
        {"indicador": "ticket_medio_os_aberta", "valor": round(valor_total / qtd_os, 2) if qtd_os else 0.0},
        {"indicador": "dias_aberto_medio", "valor": round(sum(dias) / len(dias), 2) if dias else 0.0},
        {"indicador": "dias_aberto_maximo", "valor": max(dias) if dias else 0},
        {"indicador": "qtd_os_criticas", "valor": criticas},
        {"indicador": "qtd_os_alta", "valor": altas},
        {"indicador": "qtd_os_atrasadas_previsto", "valor": atrasadas},
        {"indicador": "qtd_os_sem_previsao", "valor": sem_previsao},
        {"indicador": "valor_total_critico", "valor": round(valor_critico, 2)},
    ]


def filtrar_criticas(registros: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    criticas = [r for r in registros if r.get("prioridade") in {"CRITICA", "ALTA"}]
    criticas.sort(
        key=lambda x: (
            0 if x.get("prioridade") == "CRITICA" else 1,
            -int(x.get("dias_aberto", 0)),
            -to_float(x.get("valor_total_estimado", 0)),
            x.get("cliente", "")
        )
    )
    return criticas


def filtrar_envelhecidas(registros: List[Dict[str, Any]], dias_min: int = 30) -> List[Dict[str, Any]]:
    dados = [r for r in registros if int(r.get("dias_aberto", 0)) > dias_min]
    dados.sort(key=lambda x: (-int(x.get("dias_aberto", 0)), -to_float(x.get("valor_total_estimado", 0))))
    return dados


def filtrar_sem_previsao(registros: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    dados = [r for r in registros if r.get("tem_previsao_entrega") == "NAO"]
    dados.sort(key=lambda x: (-int(x.get("dias_aberto", 0)), -to_float(x.get("valor_total_estimado", 0))))
    return dados


def filtrar_valor_simbolico(registros: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    dados = [r for r in registros if r.get("tipo_valor") in {"SEM_VALOR", "VALOR_SIMBOLICO"}]
    dados.sort(key=lambda x: (-int(x.get("dias_aberto", 0)), x.get("tipo_valor", "")))
    return dados


def top_placas_abertas(registros: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    validos = [r for r in registros if r.get("placa_final") != "SEM_PLACA"]
    return resumir_por_chave(validos, "placa_final", "placa")


def imprimir_resumo_exec(resumo: List[Dict[str, Any]]) -> None:
    mapa = {x["indicador"]: x["valor"] for x in resumo}
    print("=" * 110)
    print("MONITOR OS ABERTAS CRITICAS - RESUMO EXECUTIVO")
    print("=" * 110)
    print(f"Qtd. OS abertas                : {fmt_int(mapa['qtd_os_abertas'])}")
    print(f"Qtd. placas abertas            : {fmt_int(mapa['qtd_placas_abertas'])}")
    print(f"Qtd. OS sem placa              : {fmt_int(mapa['qtd_os_sem_placa'])}")
    print(f"Valor total estimado aberto    : R$ {fmt_moeda_br(mapa['valor_total_estimado'])}")
    print(f"Valor total crítico            : R$ {fmt_moeda_br(mapa['valor_total_critico'])}")
    print(f"Ticket médio OS aberta         : R$ {fmt_moeda_br(mapa['ticket_medio_os_aberta'])}")
    print(f"Dias abertos médio             : {mapa['dias_aberto_medio']}")
    print(f"Dias abertos máximo            : {fmt_int(mapa['dias_aberto_maximo'])}")
    print(f"Qtd. OS críticas               : {fmt_int(mapa['qtd_os_criticas'])}")
    print(f"Qtd. OS alta                   : {fmt_int(mapa['qtd_os_alta'])}")
    print(f"Qtd. OS atrasadas no previsto  : {fmt_int(mapa['qtd_os_atrasadas_previsto'])}")
    print(f"Qtd. OS sem previsão           : {fmt_int(mapa['qtd_os_sem_previsao'])}")


def imprimir_top(titulo: str, registros: List[Dict[str, Any]], chave: str, limite: int = 10) -> None:
    print("-" * 110)
    print(titulo)
    print("-" * 110)
    for i, item in enumerate(registros[:limite], start=1):
        print(
            f"{i:02d}. {str(item.get(chave, '')):<40} | "
            f"OS: {fmt_int(item.get('qtd_os', 0)):>5} | "
            f"Placas: {fmt_int(item.get('qtd_placas', 0)):>5} | "
            f"Valor: R$ {fmt_moeda_br(item.get('valor_total_estimado', 0)):>14} | "
            f"Dias médios: {item.get('dias_aberto_medio', 0)}"
        )


def imprimir_top_detalhado(titulo: str, registros: List[Dict[str, Any]], limite: int = 15) -> None:
    print("-" * 110)
    print(titulo)
    print("-" * 110)
    for i, r in enumerate(registros[:limite], start=1):
        print(
            f"{i:02d}. OS {r.get('codordemservico', ''):<8} | "
            f"Placa: {r.get('placa_final', ''):<10} | "
            f"Cliente: {r.get('cliente', ''):<28} | "
            f"Dias: {str(r.get('dias_aberto', 0)):>4} | "
            f"Prio: {r.get('prioridade', ''):<7} | "
            f"Valor: R$ {fmt_moeda_br(r.get('valor_total_estimado', 0)):>10}"
        )


def main():
    print("=" * 110)
    print("MONITOR OS ABERTAS CRITICAS")
    print("=" * 110)

    conn = conectar()
    cur = conn.cursor()

    linhas, colunas = buscar_os_abertas(cur)
    registros = preparar_registros(linhas, colunas)

    resumo = resumo_exec(registros)
    top_clientes = resumir_por_chave(registros, "cliente", "cliente")
    top_placas = top_placas_abertas(registros)
    faixas = resumir_por_chave(registros, "faixa_dias_aberto", "faixa_dias_aberto")
    prioridades = resumir_por_chave(registros, "prioridade", "prioridade")
    criticas = filtrar_criticas(registros)
    envelhecidas = filtrar_envelhecidas(registros, dias_min=30)
    sem_previsao = filtrar_sem_previsao(registros)
    valor_simbolico = filtrar_valor_simbolico(registros)

    imprimir_resumo_exec(resumo)
    imprimir_top("TOP CLIENTES - OS ABERTAS CRITICAS", top_clientes, "cliente", 10)
    imprimir_top("TOP PLACAS ABERTAS CRITICAS", top_placas, "placa", 10)
    imprimir_top_detalhado("TOP 15 OS CRITICAS / ALTAS", criticas, 15)
    imprimir_top_detalhado("TOP 15 OS ENVELHECIDAS (>30 DIAS)", envelhecidas, 15)

    pasta_saida = garantir_pasta(PASTA_SAIDA)
    timestamp = datetime.now().strftime("%d-%m-%Y_%H-%M-%S")

    arquivos = {
        "monitor_os_abertas_criticas_resumo_executivo": resumo,
        "monitor_os_abertas_criticas_base_detalhada": registros,
        "monitor_os_abertas_criticas_clientes": top_clientes,
        "monitor_os_abertas_criticas_placas": top_placas,
        "monitor_os_abertas_criticas_faixa_tempo": faixas,
        "monitor_os_abertas_criticas_prioridade": prioridades,
        "monitor_os_abertas_criticas_lista": criticas,
        "monitor_os_abertas_envelhecidas_lista": envelhecidas,
        "monitor_os_abertas_sem_previsao_lista": sem_previsao,
        "monitor_os_abertas_valor_simbolico_lista": valor_simbolico,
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
