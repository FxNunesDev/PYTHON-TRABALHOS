import csv
import re
from datetime import datetime
from decimal import Decimal

from db import conectar, garantir_pasta


PLACA_REGEXES = [
    re.compile(r"PLACA:\s*([A-Z]{3}[0-9][A-Z0-9][0-9]{2})", re.IGNORECASE),  # Mercosul
    re.compile(r"PLACA:\s*([A-Z]{3}[0-9]{4})", re.IGNORECASE),  # Antigo
]


def buscar_base(cur):
    cur.execute(
        """
        SELECT
            os.codempresa,
            os.codordemservico,
            os.codcliente,
            os.data AS data_abertura,
            os.datafaturamento,
            os.datafechamento,
            os.status,
            os.placa AS placa_os,
            os.codveiculo,
            os.codcontroleveiculo,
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
        WHERE os.status = 'F'
          AND os.datafaturamento IS NOT NULL
          AND os.valortotalfaturado > 0
        ORDER BY os.datafaturamento DESC, os.codordemservico DESC;
        """
    )
    return cur.fetchall(), [desc[0] for desc in cur.description]


def limpar_texto(valor):
    if valor is None:
        return ""
    return str(valor).strip()


def normalizar_placa(valor):
    texto = limpar_texto(valor).upper().replace("-", "").replace(" ", "")
    return texto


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
    texto_limpo = limpar_texto(texto).upper()
    if not texto_limpo:
        return ""

    for regex in PLACA_REGEXES:
        match = regex.search(texto_limpo)
        if match:
            return normalizar_placa(match.group(1))

    return ""


def normalizar_cliente(valor):
    return limpar_texto(valor).upper()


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


def enriquecer_dados(colunas, linhas):
    dados = []

    novas_colunas = colunas + [
        "placa_extraida_info",
        "placa_final",
        "origem_placa",
        "chave_os",
        "cliente_padronizado",
    ]

    for linha in linhas:
        item = dict(zip(colunas, linha))

        placa_os = normalizar_placa(item.get("placa_os"))
        placa_extraida = extrair_placa_do_texto(item.get("informacoescomplementares"))

        if placa_valida(placa_os):
            placa_final = placa_os
            origem_placa = "placa_os"
        elif placa_valida(placa_extraida):
            placa_final = placa_extraida
            origem_placa = "informacoescomplementares"
        else:
            placa_final = ""
            origem_placa = "sem_placa"

        item["placa_os"] = placa_os
        item["placa_extraida_info"] = placa_extraida
        item["placa_final"] = placa_final
        item["origem_placa"] = origem_placa
        item["chave_os"] = str(item.get("codordemservico") or "").strip()
        item["cliente_padronizado"] = normalizar_cliente(
            item.get("nomecliente_os") or item.get("nome_cliente_cadastro")
        )

        dados.append(item)

    linhas_enriquecidas = [[item.get(col) for col in novas_colunas] for item in dados]
    return dados, novas_colunas, linhas_enriquecidas


def salvar_csv(colunas, linhas, caminho_arquivo):
    with open(caminho_arquivo, mode="w", newline="", encoding="utf-8-sig") as arquivo:
        writer = csv.writer(arquivo, delimiter=";")
        writer.writerow(colunas)
        writer.writerows(linhas)


def main():
    conn = conectar()
    cur = conn.cursor()

    try:
        print("=" * 100)
        print("EXPORTAÇÃO BASE OPERACIONAL DE OS")
        print("=" * 100)

        cur.execute("SELECT current_database(), current_user;")
        banco, usuario = cur.fetchone()
        print(f"Banco   : {banco}")
        print(f"Usuário : {usuario}")

        linhas, colunas = buscar_base(cur)
        print(f"Total de registros encontrados: {len(linhas)}")

        dados, colunas_finais, linhas_finais = enriquecer_dados(colunas, linhas)

        pasta_saida = garantir_pasta("saida")
        timestamp = datetime.now().strftime("%d-%m-%Y_%H-%M-%S")
        caminho_arquivo = pasta_saida / f"base_faturamento_os_{timestamp}.csv"

        salvar_csv(colunas_finais, linhas_finais, caminho_arquivo)

        total_os = sum(to_float(item["valortotalfaturado"]) for item in dados)
        ticket_medio_os = total_os / len(dados) if dados else 0.0
        qtd_com_placa = sum(1 for item in dados if item["placa_final"])
        qtd_sem_placa = len(dados) - qtd_com_placa
        qtd_placas_unicas = len({item["placa_final"] for item in dados if item["placa_final"]})

        print("-" * 100)
        print("Arquivo gerado com sucesso:")
        print(caminho_arquivo)
        print("-" * 100)
        print(f"Qtd. OS faturadas   : {len(dados):,}".replace(",", "."))
        print(f"Qtd. com placa      : {qtd_com_placa:,}".replace(",", "."))
        print(f"Qtd. sem placa      : {qtd_sem_placa:,}".replace(",", "."))
        print(f"Placas únicas       : {qtd_placas_unicas:,}".replace(",", "."))
        print(f"Total OS faturadas  : R$ {formatar_moeda_br(total_os)}")
        print(f"Ticket médio por OS : R$ {formatar_moeda_br(ticket_medio_os)}")

        print("-" * 100)
        print("Colunas novas adicionadas no CSV:")
        print("- placa_os")
        print("- placa_extraida_info")
        print("- placa_final")
        print("- origem_placa")
        print("- chave_os")
        print("- cliente_padronizado")

        print("=" * 100)
        print("PROCESSO FINALIZADO")
        print("=" * 100)

    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    main()