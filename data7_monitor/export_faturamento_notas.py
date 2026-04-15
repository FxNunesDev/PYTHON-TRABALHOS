import csv
import re
from datetime import datetime
from decimal import Decimal

from db import conectar, garantir_pasta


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


def extrair_os_do_texto(texto):
    texto = limpar_texto(texto).upper()

    padroes = [
        r"ORDEM DE SERVI[ÇC]O\s*(?:N[Oº°.]*)?\s*([0-9]+)",
        r"OS\s*(?:N[Oº°.]*)?\s*([0-9]+)",
    ]

    for padrao in padroes:
        match = re.search(padrao, texto)
        if match:
            return limpar_texto(match.group(1))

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


def executar_query(cur, sql):
    cur.execute(sql)
    colunas = [desc[0] for desc in cur.description]
    linhas = cur.fetchall()
    return colunas, linhas


def buscar_vendas(cur):
    sql = """
    SELECT
        v.id AS venda_id,
        v.codempresa,
        v.codcliente,
        v.datavenda,
        v.horavenda,
        v.situacao,
        v.origem,
        v.valortotalprodutos,
        v.valortotalservicos,
        v.valortotalvenda,
        v.informacaocomplementarcontribuinte
    FROM venda.venda v
    WHERE v.situacao = 'Concluida'
    ORDER BY v.datavenda DESC, v.id DESC
    """
    return executar_query(cur, sql)


def buscar_notas_servico(cur):
    sql = """
    SELECT
        vendaid,
        notafiscalservicoid,
        codempresaorigem
    FROM venda.notafiscalservicovenda
    """
    return executar_query(cur, sql)


def buscar_ordens_servico(cur):
    sql = """
    SELECT
        os.codempresa,
        os.codordemservico,
        os.codcliente,
        os.data AS data_abertura,
        os.datafaturamento,
        os.datafechamento,
        os.status,
        os.placa AS placa_os,
        os.nomecliente,
        os.informacoescomplementares,
        os.valortotalfaturado
    FROM dbo.ordemservico os
    """
    return executar_query(cur, sql)


def montar_dicts(colunas, linhas):
    return [dict(zip(colunas, linha)) for linha in linhas]


def indexar_por_os(dados_os):
    mapa = {}

    for item in dados_os:
        chave = limpar_texto(item.get("codordemservico"))
        if chave and chave not in mapa:
            mapa[chave] = item

    return mapa


def indexar_notas_servico_por_venda(dados_nf_servico):
    mapa = {}

    for item in dados_nf_servico:
        venda_id = limpar_texto(item.get("vendaid"))
        if not venda_id:
            continue

        if venda_id not in mapa:
            mapa[venda_id] = []

        mapa[venda_id].append(item)

    return mapa


def enriquecer_base(dados_venda, mapa_os, mapa_nf_servico):
    base_final = []

    for item in dados_venda:
        venda_id = limpar_texto(item.get("venda_id"))
        texto_venda = limpar_texto(item.get("informacaocomplementarcontribuinte"))

        codordemservico_texto = extrair_os_do_texto(texto_venda)
        placa_texto = extrair_placa_do_texto(texto_venda)

        os_item = mapa_os.get(codordemservico_texto, {})

        placa_os = normalizar_placa(os_item.get("placa_os"))
        if placa_valida(placa_os):
            placa_final = placa_os
            origem_placa = "ordemservico"
        elif placa_valida(placa_texto):
            placa_final = placa_texto
            origem_placa = "texto_venda"
        else:
            placa_final = ""
            origem_placa = "sem_placa"

        notas_servico = mapa_nf_servico.get(venda_id, [])

        valor_total_venda = to_float(item.get("valortotalvenda"))
        valor_total_produtos_venda = to_float(item.get("valortotalprodutos"))
        valor_total_servicos_venda = to_float(item.get("valortotalservicos"))

        if notas_servico:
            for nf in notas_servico:
                linha = {
                    "tipo_registro": "COM_NOTA_SERVICO",
                    "tipo_nota": "SERVICO",
                    "origem_nota": "venda.notafiscalservicovenda",
                    "venda_id": venda_id,
                    "nota_id": limpar_texto(nf.get("notafiscalservicoid")),
                    "codempresa": item.get("codempresa"),
                    "codcliente_venda": item.get("codcliente"),
                    "datavenda": item.get("datavenda"),
                    "horavenda": item.get("horavenda"),
                    "situacao_venda": item.get("situacao"),
                    "origem_venda": item.get("origem"),
                    "valor_total_venda": valor_total_venda,
                    "valor_total_produtos_venda": valor_total_produtos_venda,
                    "valor_total_servicos_venda": valor_total_servicos_venda,
                    "valor_base_exportada": valor_total_venda,
                    "texto_venda": texto_venda,
                    "codordemservico": codordemservico_texto,
                    "placa_os": placa_os,
                    "placa_texto_venda": placa_texto,
                    "placa_final": placa_final,
                    "origem_placa": origem_placa,
                    "nomecliente_os": limpar_texto(os_item.get("nomecliente")),
                    "status_os": limpar_texto(os_item.get("status")),
                    "datafaturamento_os": os_item.get("datafaturamento"),
                    "valor_os_faturado": to_float(os_item.get("valortotalfaturado")),
                }
                base_final.append(linha)
        else:
            linha = {
                "tipo_registro": "SEM_NOTA_SERVICO",
                "tipo_nota": "",
                "origem_nota": "sem_relacao_em_venda.notafiscalservicovenda",
                "venda_id": venda_id,
                "nota_id": "",
                "codempresa": item.get("codempresa"),
                "codcliente_venda": item.get("codcliente"),
                "datavenda": item.get("datavenda"),
                "horavenda": item.get("horavenda"),
                "situacao_venda": item.get("situacao"),
                "origem_venda": item.get("origem"),
                "valor_total_venda": valor_total_venda,
                "valor_total_produtos_venda": valor_total_produtos_venda,
                "valor_total_servicos_venda": valor_total_servicos_venda,
                "valor_base_exportada": 0.0,
                "texto_venda": texto_venda,
                "codordemservico": codordemservico_texto,
                "placa_os": placa_os,
                "placa_texto_venda": placa_texto,
                "placa_final": placa_final,
                "origem_placa": origem_placa,
                "nomecliente_os": limpar_texto(os_item.get("nomecliente")),
                "status_os": limpar_texto(os_item.get("status")),
                "datafaturamento_os": os_item.get("datafaturamento"),
                "valor_os_faturado": to_float(os_item.get("valortotalfaturado")),
            }
            base_final.append(linha)

    return base_final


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
        print("EXPORTAÇÃO FATURAMENTO NOTAS - BASE SERVIÇO")
        print("=" * 100)

        log("Buscando vendas...")
        col_venda, lin_venda = buscar_vendas(cur)
        dados_venda = montar_dicts(col_venda, lin_venda)
        log(f"Vendas encontradas: {len(dados_venda):,}".replace(",", "."))

        log("Buscando relação de notas de serviço...")
        col_nf_serv, lin_nf_serv = buscar_notas_servico(cur)
        dados_nf_serv = montar_dicts(col_nf_serv, lin_nf_serv)
        log(f"Relações nota serviço: {len(dados_nf_serv):,}".replace(",", "."))

        log("Buscando ordens de serviço...")
        col_os, lin_os = buscar_ordens_servico(cur)
        dados_os = montar_dicts(col_os, lin_os)
        log(f"OS carregadas: {len(dados_os):,}".replace(",", "."))

        mapa_os = indexar_por_os(dados_os)
        mapa_nf_servico = indexar_notas_servico_por_venda(dados_nf_serv)

        log("Montando base final...")
        base_final = enriquecer_base(dados_venda, mapa_os, mapa_nf_servico)

        if not base_final:
            raise RuntimeError("Nenhum registro foi montado na base final.")

        colunas_finais = list(base_final[0].keys())
        linhas_finais = [[item.get(col) for col in colunas_finais] for item in base_final]

        pasta_saida = garantir_pasta("saida")
        timestamp = datetime.now().strftime("%d-%m-%Y_%H-%M-%S")
        caminho_arquivo = pasta_saida / f"faturamento_notas_servico_{timestamp}.csv"

        salvar_csv(colunas_finais, linhas_finais, caminho_arquivo)

        registros_com_nota = [item for item in base_final if limpar_texto(item["nota_id"])]
        total_base_exportada = sum(to_float(item["valor_base_exportada"]) for item in registros_com_nota)

        qtd_com_os = sum(1 for item in base_final if limpar_texto(item["codordemservico"]))
        qtd_com_placa = sum(1 for item in base_final if limpar_texto(item["placa_final"]))
        qtd_com_nota_servico = len(registros_com_nota)
        qtd_sem_nota_servico = len(base_final) - qtd_com_nota_servico

        print("-" * 100)
        print("Arquivo gerado com sucesso:")
        print(caminho_arquivo)
        print("-" * 100)
        print(f"Registros base final      : {len(base_final):,}".replace(",", "."))
        print(f"Registros com OS          : {qtd_com_os:,}".replace(",", "."))
        print(f"Registros com placa       : {qtd_com_placa:,}".replace(",", "."))
        print(f"Registros com nota serviço: {qtd_com_nota_servico:,}".replace(",", "."))
        print(f"Registros sem nota serviço: {qtd_sem_nota_servico:,}".replace(",", "."))
        print(f"Valor base exportada      : R$ {formatar_moeda_br(total_base_exportada)}")
        print("=" * 100)
        print("PROCESSO FINALIZADO")
        print("=" * 100)

    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    main()