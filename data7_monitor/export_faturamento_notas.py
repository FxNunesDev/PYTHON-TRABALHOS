import csv
import re
from datetime import date, datetime
from decimal import Decimal

from db import conectar, garantir_pasta
from queries_data7 import QUERY_FATURAMENTO_FISCAL_OFICIAL, QUERY_OS_PENDENTES_FATURAMENTO


DATA_INICIO_PADRAO = date(2000, 1, 1)
DATA_FIM_PADRAO = datetime.now().date()


def log(msg):
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")


def limpar_texto(valor):
    if valor is None:
        return ""
    return str(valor).strip()


def normalizar_placa(valor):
    return limpar_texto(valor).upper().replace("-", "").replace(" ", "")


def placa_valida(valor):
    texto = normalizar_placa(valor)
    if not texto:
        return False

    if re.fullmatch(r"[A-Z]{3}[0-9]{4}", texto):
        return True

    if re.fullmatch(r"[A-Z]{3}[0-9][A-Z0-9][0-9]{2}", texto):
        return True

    return False


def extrair_placa_do_texto(texto):
    texto = limpar_texto(texto).upper()

    padroes = [
        r"PLACA[: ]+([A-Z]{3}[0-9][A-Z0-9][0-9]{2})",
        r"PLACA[: ]+([A-Z]{3}[0-9]{4})",
    ]

    for padrao in padroes:
        match = re.search(padrao, texto)
        if match:
            placa = normalizar_placa(match.group(1))
            if placa_valida(placa):
                return placa

    return ""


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

    return float(texto)


def formatar_moeda_br(valor):
    numero = f"{to_float(valor):,.2f}"
    return numero.replace(",", "X").replace(".", ",").replace("X", ".")


def normalizar_valor_csv(valor):
    if isinstance(valor, Decimal):
        return float(valor)
    if isinstance(valor, datetime):
        return valor.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(valor, date):
        return valor.strftime("%Y-%m-%d")
    return valor


def executar_query(cur, sql, params=None):
    cur.execute(sql, params)
    colunas = [desc[0] for desc in cur.description]
    linhas = cur.fetchall()
    return colunas, linhas


def montar_dicts(colunas, linhas):
    return [dict(zip(colunas, linha)) for linha in linhas]


def buscar_faturamento_fiscal(cur, data_inicio, data_fim):
    params = {"data_inicio": data_inicio, "data_fim": data_fim}
    return executar_query(cur, QUERY_FATURAMENTO_FISCAL_OFICIAL, params)


def buscar_os_pendentes(cur):
    return executar_query(cur, QUERY_OS_PENDENTES_FATURAMENTO)


def enriquecer_fiscal(registros):
    base_final = []

    for item in registros:
        item["tipo_registro"] = "FISCAL_OFICIAL"
        item["valor_servico"] = to_float(item.get("valor_servico"))
        item["valor_peca"] = to_float(item.get("valor_peca"))
        item["valor_total"] = to_float(item.get("valor_total"))
        item["valor_base_exportada"] = item["valor_total"]
        base_final.append(item)

    return base_final


def enriquecer_os_pendentes(registros):
    base_final = []

    for item in registros:
        texto = limpar_texto(item.get("informacoescomplementares"))
        placa_os = normalizar_placa(item.get("placa_os"))
        placa_texto = extrair_placa_do_texto(texto)

        if placa_valida(placa_os):
            placa_final = placa_os
            origem_placa = "ordemservico"
        elif placa_valida(placa_texto):
            placa_final = placa_texto
            origem_placa = "texto_os"
        else:
            placa_final = ""
            origem_placa = "sem_placa"

        status = limpar_texto(item.get("status"))
        data_faturamento = item.get("datafaturamento")
        valor_total_faturado = to_float(item.get("valortotalfaturado"))
        pendente = (
            status.upper() != "F"
            or data_faturamento is None
            or valor_total_faturado <= 0
        )

        item["placa_os"] = placa_os
        item["placa_texto_os"] = placa_texto
        item["placa_final"] = placa_final
        item["origem_placa"] = origem_placa
        item["cliente_padronizado"] = limpar_texto(item.get("nomecliente")).upper()
        item["status_pendencia"] = "SIM" if pendente else "NAO"
        item["motivo_pendencia"] = (
            "status_aberto"
            if status.upper() != "F"
            else "sem_datafaturamento"
            if data_faturamento is None
            else "sem_valor_faturado"
            if valor_total_faturado <= 0
            else "concluida"
        )
        item["valor_total_faturado"] = valor_total_faturado
        base_final.append(item)

    return base_final


def salvar_csv_dicts(registros, caminho_arquivo):
    if not registros:
        with open(caminho_arquivo, mode="w", newline="", encoding="utf-8-sig") as arquivo:
            arquivo.write("")
        return

    colunas = list(registros[0].keys())
    with open(caminho_arquivo, mode="w", newline="", encoding="utf-8-sig") as arquivo:
        writer = csv.DictWriter(arquivo, fieldnames=colunas, delimiter=";")
        writer.writeheader()
        for registro in registros:
            writer.writerow({k: normalizar_valor_csv(v) for k, v in registro.items()})


def main():
    conn = conectar()
    cur = conn.cursor()

    try:
        print("=" * 100)
        print("EXPORTACAO FATURAMENTO FISCAL + CONTROLE DE OS")
        print("=" * 100)

        log("Buscando faturamento fiscal oficial...")
        col_fiscal, lin_fiscal = buscar_faturamento_fiscal(cur, DATA_INICIO_PADRAO, DATA_FIM_PADRAO)
        base_fiscal = enriquecer_fiscal(montar_dicts(col_fiscal, lin_fiscal))
        log(f"Linhas fiscais oficiais: {len(base_fiscal):,}".replace(",", "."))

        log("Buscando OS pendentes / abertas...")
        col_os, lin_os = buscar_os_pendentes(cur)
        base_os_pendentes = enriquecer_os_pendentes(montar_dicts(col_os, lin_os))
        log(f"Linhas OS pendentes: {len(base_os_pendentes):,}".replace(",", "."))

        pasta_saida = garantir_pasta("saida")
        timestamp = datetime.now().strftime("%d-%m-%Y_%H-%M-%S")
        caminho_fiscal = pasta_saida / f"faturamento_fiscal_oficial_{timestamp}.csv"
        caminho_os = pasta_saida / f"os_pendentes_faturamento_{timestamp}.csv"

        salvar_csv_dicts(base_fiscal, caminho_fiscal)
        salvar_csv_dicts(base_os_pendentes, caminho_os)

        total_fiscal = sum(to_float(item["valor_base_exportada"]) for item in base_fiscal)
        total_os_pendente = sum(to_float(item["valor_total_faturado"]) for item in base_os_pendentes)
        qtd_os_pendentes = len(base_os_pendentes)
        qtd_os_com_placa = sum(1 for item in base_os_pendentes if limpar_texto(item.get("placa_final")))

        print("-" * 100)
        print("Arquivos gerados com sucesso:")
        print(caminho_fiscal)
        print(caminho_os)
        print("-" * 100)
        print(f"Linhas fiscais oficiais   : {len(base_fiscal):,}".replace(",", "."))
        print(f"Valor faturamento fiscal  : R$ {formatar_moeda_br(total_fiscal)}")
        print(f"OS pendentes / abertas    : {qtd_os_pendentes:,}".replace(",", "."))
        print(f"OS com placa identificada : {qtd_os_com_placa:,}".replace(",", "."))
        print(f"Valor OS pendentes        : R$ {formatar_moeda_br(total_os_pendente)}")
        print("=" * 100)
        print("PROCESSO FINALIZADO")
        print("=" * 100)

    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    main()
