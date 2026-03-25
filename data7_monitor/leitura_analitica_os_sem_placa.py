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


def classificar_sem_placa(info: str, descricao_servico: str) -> str:
    base = f"{limpar_texto(info)} {limpar_texto(descricao_servico)}".upper()

    palavras_servico_geral = [
        "DIARIA", "DIÁRIA", "PATIO", "PÁTIO", "ROCAGEM", "ROÇAGEM",
        "LIMPEZA", "SERVICO GERAL", "SERVIÇO GERAL", "GERAL",
        "PARK", "PARQUEAMENTO", "PATIO MOVIMENTACAO", "PÁTIO MOVIMENTAÇÃO"
    ]

    for termo in palavras_servico_geral:
        if termo in base:
            return "SEM_PLACA_SERVICO_GERAL"

    if not base.strip():
        return "SEM_PLACA_SEM_DESCRICAO"

    return "SEM_PLACA_ANALISAR"


def extrair_descricao_servico(item: Dict[str, Any]) -> str:
    candidatos = [
        "produto_servico",
        "produto/servico",
        "produto_serviço",
        "descricao_servico",
        "descricao_produto_servico",
        "servico",
        "produto",
        "item",
        "descricao_item",
        "informacoescomplementares",
    ]
    for coluna in candidatos:
        valor = limpar_texto(item.get(coluna))
        if valor:
            return valor
    return ""


def preparar_registros_sem_placa(linhas: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    saida = []

    for linha in linhas:
        placa_fonte = linha.get("placa_final", linha.get("placa", ""))
        placa_norm = normalizar_placa(placa_fonte)
        if placa_norm != "SEM_PLACA":
            continue

        info = limpar_texto(linha.get("informacoescomplementares"))
        descricao_servico = extrair_descricao_servico(linha)
        classificacao = classificar_sem_placa(info, descricao_servico)

        item = {
            "codempresa": limpar_texto(linha.get("codempresa")),
            "codordemservico": limpar_texto(linha.get("codordemservico")),
            "codcliente": limpar_texto(linha.get("codcliente")),
            "cliente": escolher_nome_cliente(linha),
            "status": limpar_texto(linha.get("status")),
            "data_abertura": fmt_data(parse_data(linha.get("data_abertura"))),
            "data_faturamento": fmt_data(parse_data(linha.get("datafaturamento"))),
            "valor_servico": round(to_float(linha.get("valorservico")), 2),
            "valor_produto": round(to_float(linha.get("valorproduto")), 2),
            "valor_total": round(to_float(linha.get("valortotal")), 2),
            "valor_faturado": round(to_float(linha.get("valortotalfaturado")), 2),
            "placa_os": limpar_texto(linha.get("placa_os")),
            "placa_extraida_info": limpar_texto(linha.get("placa_extraida_info")),
            "placa_final": limpar_texto(linha.get("placa_final")),
            "origem_placa": limpar_texto(linha.get("origem_placa")),
            "descricao_servico_lida": descricao_servico,
            "informacoescomplementares": info,
            "classificacao_sem_placa": classificacao,
        }
        saida.append(item)

    return saida


def resumir_por_classificacao(registros: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    grupos: Dict[str, Dict[str, Any]] = {}

    for r in registros:
        chave = r["classificacao_sem_placa"]
        if chave not in grupos:
            grupos[chave] = {
                "classificacao_sem_placa": chave,
                "qtd_os": 0,
                "valor_faturado": 0.0,
                "valor_servico": 0.0,
                "valor_produto": 0.0,
            }

        grupos[chave]["qtd_os"] += 1
        grupos[chave]["valor_faturado"] += to_float(r["valor_faturado"])
        grupos[chave]["valor_servico"] += to_float(r["valor_servico"])
        grupos[chave]["valor_produto"] += to_float(r["valor_produto"])

    saida = []
    for item in grupos.values():
        qtd = item["qtd_os"]
        faturado = item["valor_faturado"]
        saida.append(
            {
                "classificacao_sem_placa": item["classificacao_sem_placa"],
                "qtd_os": qtd,
                "valor_faturado": round(faturado, 2),
                "valor_servico": round(item["valor_servico"], 2),
                "valor_produto": round(item["valor_produto"], 2),
                "ticket_medio_os": round(faturado / qtd, 2) if qtd else 0.0,
            }
        )

    saida.sort(key=lambda x: x["valor_faturado"], reverse=True)
    return saida


def resumir_por_cliente(registros: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    grupos: Dict[str, Dict[str, Any]] = {}

    for r in registros:
        chave = r["cliente"]
        if chave not in grupos:
            grupos[chave] = {
                "cliente": chave,
                "qtd_os": 0,
                "valor_faturado": 0.0,
            }

        grupos[chave]["qtd_os"] += 1
        grupos[chave]["valor_faturado"] += to_float(r["valor_faturado"])

    saida = []
    for item in grupos.values():
        qtd = item["qtd_os"]
        faturado = item["valor_faturado"]
        saida.append(
            {
                "cliente": item["cliente"],
                "qtd_os": qtd,
                "valor_faturado": round(faturado, 2),
                "ticket_medio_os": round(faturado / qtd, 2) if qtd else 0.0,
            }
        )

    saida.sort(key=lambda x: x["valor_faturado"], reverse=True)
    return saida


def salvar_csv_dicts(registros: List[Dict[str, Any]], caminho_arquivo: Path) -> None:
    if not registros:
        with open(caminho_arquivo, mode="w", newline="", encoding="utf-8-sig") as f:
            f.write("")
        return

    colunas = list(registros[0].keys())
    with open(caminho_arquivo, mode="w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=colunas, delimiter=DELIMITADOR)
        writer.writeheader()
        writer.writerows(registros)


def main() -> None:
    print("=" * 100)
    print("LEITURA ANALITICA - OS SEM PLACA")
    print("=" * 100)

    caminho_entrada = Path(sys.argv[1]) if len(sys.argv) > 1 else localizar_arquivo_mais_recente()
    print(f"Arquivo base utilizado: {caminho_entrada}")

    linhas, colunas = carregar_csv(caminho_entrada)
    print(f"Total de linhas lidas : {fmt_int(len(linhas))}")
    print(f"Total de colunas      : {fmt_int(len(colunas))}")

    registros_sem_placa = preparar_registros_sem_placa(linhas)
    resumo_classificacao = resumir_por_classificacao(registros_sem_placa)
    resumo_cliente = resumir_por_cliente(registros_sem_placa)

    print("-" * 100)
    print(f"Qtd. OS sem placa     : {fmt_int(len(registros_sem_placa))}")
    print(f"Faturamento sem placa : R$ {fmt_moeda_br(sum(to_float(x['valor_faturado']) for x in registros_sem_placa))}")
    print("-" * 100)
    print("RESUMO POR CLASSIFICAÇÃO")
    print("-" * 100)
    for item in resumo_classificacao:
        print(
            f"{item['classificacao_sem_placa']:<28} | "
            f"OS: {fmt_int(item['qtd_os']):>5} | "
            f"Fat.: R$ {fmt_moeda_br(item['valor_faturado']):>14} | "
            f"Tk OS: R$ {fmt_moeda_br(item['ticket_medio_os']):>12}"
        )

    print("-" * 100)
    print("TOP 10 CLIENTES - OS SEM PLACA")
    print("-" * 100)
    for item in resumo_cliente[:10]:
        print(
            f"{item['cliente']:<40} | "
            f"OS: {fmt_int(item['qtd_os']):>5} | "
            f"Fat.: R$ {fmt_moeda_br(item['valor_faturado']):>14} | "
            f"Tk OS: R$ {fmt_moeda_br(item['ticket_medio_os']):>12}"
        )

    pasta_saida = garantir_pasta("saida")
    timestamp = datetime.now().strftime("%d-%m-%Y_%H-%M-%S")

    caminho_detalhado = pasta_saida / f"analise_leitura_os_sem_placa_{timestamp}.csv"
    caminho_class = pasta_saida / f"analise_classificacao_os_sem_placa_{timestamp}.csv"
    caminho_cliente = pasta_saida / f"analise_clientes_os_sem_placa_{timestamp}.csv"

    salvar_csv_dicts(registros_sem_placa, caminho_detalhado)
    salvar_csv_dicts(resumo_classificacao, caminho_class)
    salvar_csv_dicts(resumo_cliente, caminho_cliente)

    print("-" * 100)
    print("ARQUIVOS GERADOS")
    print("-" * 100)
    print(caminho_detalhado)
    print(caminho_class)
    print(caminho_cliente)
    print("=" * 100)
    print("PROCESSO FINALIZADO")
    print("=" * 100)


if __name__ == "__main__":
    main()
