import csv
from datetime import date, datetime
from decimal import Decimal

from db import conectar, garantir_pasta
from queries_data7 import QUERY_CONTAS_RECEBER_ABERTO_OFICIAL


def limpar_texto(valor):
    if valor is None:
        return ""
    return str(valor).strip()


def to_float(valor):
    if valor is None:
        return 0.0
    if isinstance(valor, (int, float)):
        return float(valor)
    if isinstance(valor, Decimal):
        return float(valor)

    texto = str(valor).strip()
    if not texto:
        return 0.0

    if "," in texto:
        texto = texto.replace(".", "").replace(",", ".")

    try:
        return float(texto)
    except ValueError:
        return 0.0


def formatar_moeda_br(valor):
    numero = f"{to_float(valor):,.2f}"
    return numero.replace(",", "X").replace(".", ",").replace("X", ".")


def normalizar_valor_csv(valor):
    if isinstance(valor, Decimal):
        return float(valor)
    if isinstance(valor, datetime):
        return valor.strftime("%Y-%m-%d %H:%M:%S")
    return valor


def executar_query(cur, sql):
    cur.execute(sql)
    colunas = [desc[0] for desc in cur.description]
    linhas = cur.fetchall()
    return colunas, linhas


def montar_dicts(colunas, linhas):
    return [dict(zip(colunas, linha)) for linha in linhas]


def calcular_valor_aberto(item):
    saldo = round(to_float(item.get("saldoreceber")), 2)
    if saldo > 0:
        return saldo

    valor_documento = round(to_float(item.get("valor")), 2)
    valor_recebido = round(to_float(item.get("valorrecebido")), 2)
    return round(max(valor_documento - valor_recebido, 0), 2)


def parse_data(valor):
    if valor is None:
        return None
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor

    texto = limpar_texto(valor)
    if not texto:
        return None

    formatos = [
        "%Y-%m-%d",
        "%Y-%m-%d %H:%M:%S",
        "%d/%m/%Y",
        "%d/%m/%Y %H:%M:%S",
        "%Y-%m-%d %H:%M:%S.%f",
    ]
    for fmt in formatos:
        try:
            return datetime.strptime(texto, fmt).date()
        except ValueError:
            continue
    return None


def preparar_registros(colunas, linhas):
    registros = []
    for linha in linhas:
        item = dict(zip(colunas, linha))
        item["cliente"] = limpar_texto(item.get("nomefantasia")) or limpar_texto(item.get("nome_cliente_cadastro")) or f"CLIENTE_{limpar_texto(item.get('codcliente')) or 'NAO_IDENTIFICADO'}"
        item["data_vencimento"] = parse_data(item.get("data_vencimento"))
        item["data_emissao"] = parse_data(item.get("data_emissao"))
        item["dias_atraso"] = (
            (datetime.now().date() - item["data_vencimento"]).days
            if item["data_vencimento"]
            else 0
        )
        item["valor_aberto"] = calcular_valor_aberto(item)
        item["valor_original"] = round(to_float(item.get("valor")), 2)
        item["valor_recebido"] = round(to_float(item.get("valorrecebido")), 2)
        item["valor_saldo_receber"] = round(to_float(item.get("saldoreceber")), 2)
        item["valor_documento"] = round(to_float(item.get("valordocumento")), 2)
        registros.append(item)

    registros.sort(key=lambda x: (-to_float(x["valor_aberto"]), limpar_texto(x.get("cliente")), limpar_texto(x.get("numero_documento"))))
    return registros


def salvar_csv_dicts(registros, caminho_arquivo):
    if not registros:
        with open(caminho_arquivo, mode="w", newline="", encoding="utf-8-sig") as f:
            f.write("")
        return

    colunas = list(registros[0].keys())
    with open(caminho_arquivo, mode="w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=colunas, delimiter=";")
        writer.writeheader()
        for registro in registros:
            writer.writerow({k: normalizar_valor_csv(v) for k, v in registro.items()})


def resumo_exec(registros):
    total = sum(to_float(r["valor_aberto"]) for r in registros)
    return [
        {"indicador": "qtd_titulos_vencidos", "valor": len(registros)},
        {"indicador": "qtd_clientes", "valor": len({limpar_texto(r["cliente"]) for r in registros if limpar_texto(r["cliente"])})},
        {"indicador": "valor_total_inadimplencia", "valor": round(total, 2)},
        {"indicador": "ticket_medio_titulo", "valor": round(total / len(registros), 2) if registros else 0.0},
    ]


def main():
    conn = conectar()
    cur = conn.cursor()

    try:
        print("=" * 100)
        print("EXPORTACAO CONTAS A RECEBER EM ABERTO")
        print("=" * 100)

        colunas, linhas = executar_query(cur, QUERY_CONTAS_RECEBER_ABERTO_OFICIAL)
        registros = preparar_registros(colunas, linhas)

        if not registros:
            print("Nenhum titulo em aberto encontrado.")
            return

        resumo = resumo_exec(registros)
        total_aberto = next((r["valor"] for r in resumo if r["indicador"] == "valor_total_inadimplencia"), 0.0)

        pasta_saida = garantir_pasta("saida")
        timestamp = datetime.now().strftime("%d-%m-%Y_%H-%M-%S")
        caminho_base = pasta_saida / f"contas_receber_aberto_base_detalhada_{timestamp}.csv"
        caminho_resumo = pasta_saida / f"contas_receber_aberto_resumo_{timestamp}.csv"

        salvar_csv_dicts(registros, caminho_base)
        salvar_csv_dicts(resumo, caminho_resumo)

        print("-" * 100)
        print("Arquivos gerados com sucesso:")
        print(caminho_base)
        print(caminho_resumo)
        print("-" * 100)
        print(f"Titulos vencidos        : {len(registros):,}".replace(",", "."))
        print(f"Valor inadimplencia     : R$ {formatar_moeda_br(total_aberto)}")
        print("=" * 100)
        print("PROCESSO FINALIZADO")
        print("=" * 100)

    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    main()
