import csv
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


DELIMITADOR = ";"
ENCODINGS_TENTATIVOS = ("utf-8-sig", "utf-8", "latin-1")


def carregar_csv(caminho: Path) -> List[Dict[str, Any]]:
    ultimo_erro = None
    for enc in ENCODINGS_TENTATIVOS:
        try:
            with open(caminho, mode="r", encoding=enc, newline="") as f:
                reader = csv.DictReader(f, delimiter=DELIMITADOR)
                return [dict(linha) for linha in reader]
        except Exception as e:
            ultimo_erro = e
    raise RuntimeError(f"Falha ao ler CSV: {caminho}. Erro: {ultimo_erro}")


def localizar_mais_recente(pasta: Path, padrao: str) -> Optional[Path]:
    arquivos = sorted(pasta.glob(padrao), key=lambda p: p.stat().st_mtime, reverse=True)
    return arquivos[0] if arquivos else None


def to_float(valor: Any) -> float:
    if valor is None:
        return 0.0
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
    return f"{int(float(valor)):,}".replace(",", ".")


def buscar_valor_indicador(registros: List[Dict[str, Any]], indicador: str) -> Any:
    for r in registros:
        if str(r.get("indicador")) == indicador:
            return r.get("valor")
    return ""


def linha(label: str, valor: str) -> str:
    return f"{label:<32} {valor}"


def main() -> None:
    pasta_saida = Path(__file__).resolve().parent / "saida"

    arq_geral = localizar_mais_recente(pasta_saida, "analise_resumo_executivo_*.csv")
    arq_sem_placa = localizar_mais_recente(pasta_saida, "analise_classificacao_os_sem_placa_*.csv")
    arq_recorrencia = localizar_mais_recente(pasta_saida, "analise_recorrencia_placas_resumo_executivo_*.csv")
    arq_abc = localizar_mais_recente(pasta_saida, "analise_curva_abc_placas_resumo_executivo_*.csv")
    arq_clientes_geral = localizar_mais_recente(pasta_saida, "analise_resumo_clientes_*.csv")
    arq_placas_geral = localizar_mais_recente(pasta_saida, "analise_resumo_placas_*.csv")

    print("=" * 90)
    print("PAINEL EXECUTIVO DATA7")
    print("=" * 90)

    if arq_geral and arq_geral.exists():
        geral = carregar_csv(arq_geral)
        print(linha("Faturamento total", f"R$ {fmt_moeda_br(buscar_valor_indicador(geral, 'total_faturado'))}"))
        print(linha("OS faturadas", fmt_int(buscar_valor_indicador(geral, 'qtd_os_faturadas'))))
        print(linha("Placas únicas", fmt_int(buscar_valor_indicador(geral, 'qtd_placas_unicas'))))
        print(linha("Ticket médio por OS", f"R$ {fmt_moeda_br(buscar_valor_indicador(geral, 'ticket_medio_os'))}"))
        print(linha("Ticket médio por placa", f"R$ {fmt_moeda_br(buscar_valor_indicador(geral, 'ticket_medio_placa'))}"))
        print("-" * 90)

    if arq_sem_placa and arq_sem_placa.exists():
        sem_placa = carregar_csv(arq_sem_placa)
        for r in sem_placa:
            cls = str(r.get("classificacao_sem_placa", ""))
            if cls == "SEM_PLACA_SERVICO_GERAL":
                print(linha("Sem placa - serviço geral", f"{fmt_int(r.get('qtd_os', 0))} OS | R$ {fmt_moeda_br(r.get('valor_faturado', 0))}"))
            elif cls == "SEM_PLACA_ANALISAR":
                print(linha("Sem placa - analisar", f"{fmt_int(r.get('qtd_os', 0))} OS | R$ {fmt_moeda_br(r.get('valor_faturado', 0))}"))
        print("-" * 90)

    if arq_recorrencia and arq_recorrencia.exists():
        recorrencia = carregar_csv(arq_recorrencia)
        print(linha("Placas recorrentes", fmt_int(buscar_valor_indicador(recorrencia, 'qtd_placas_recorrentes'))))
        print(linha("Placas alta recorrência", fmt_int(buscar_valor_indicador(recorrencia, 'qtd_placas_alta_recorrencia'))))
        print(linha("Top placa por recorrência", str(buscar_valor_indicador(recorrencia, 'top_placa_qtd_os'))))
        print(linha("Top placa - qtd OS", fmt_int(buscar_valor_indicador(recorrencia, 'top_placa_qtd_os_valor') or 0)))
        print("-" * 90)

    if arq_abc and arq_abc.exists():
        abc = carregar_csv(arq_abc)
        print(linha("Top placa por faturamento", str(buscar_valor_indicador(abc, 'top_placa_faturamento'))))
        print(linha("Valor top placa", f"R$ {fmt_moeda_br(buscar_valor_indicador(abc, 'top_placa_valor'))}"))
        print(linha("Placas classe A", fmt_int(buscar_valor_indicador(abc, 'qtd_placas_classe_a') or 0)))
        print("-" * 90)

    if arq_clientes_geral and arq_clientes_geral.exists():
        clientes = carregar_csv(arq_clientes_geral)
        if clientes:
            top_cliente = clientes[0]
            print(linha("Top cliente geral", str(top_cliente.get("cliente", ""))))
            print(linha("Fat. top cliente", f"R$ {fmt_moeda_br(top_cliente.get('valor_faturado', 0))}"))
        print("-" * 90)

    if arq_placas_geral and arq_placas_geral.exists():
        placas = carregar_csv(arq_placas_geral)
        placas_validas = [x for x in placas if str(x.get("placa")) != "SEM_PLACA"]
        if placas_validas:
            top_placa = placas_validas[0]
            print(linha("Top placa geral", str(top_placa.get("placa", ""))))
            print(linha("Fat. top placa geral", f"R$ {fmt_moeda_br(top_placa.get('valor_faturado', 0))}"))

    print("=" * 90)


if __name__ == "__main__":
    main()
