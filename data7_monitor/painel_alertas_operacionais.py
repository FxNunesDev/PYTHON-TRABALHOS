import csv
from pathlib import Path
from typing import Any, Dict, List, Optional

DELIMITADOR = ";"
ENCODINGS_TENTATIVOS = ("utf-8-sig", "utf-8", "latin-1")


# ============================================================
# HELPERS
# ============================================================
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


def to_int(valor: Any) -> int:
    try:
        return int(float(str(valor).strip().replace(",", ".")))
    except Exception:
        return 0


def fmt_moeda_br(valor: Any) -> str:
    numero = to_float(valor)
    texto = f"{numero:,.2f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_int(valor: Any) -> str:
    return f"{to_int(valor):,}".replace(",", ".")


def buscar_valor_indicador(registros: List[Dict[str, Any]], indicador: str) -> Any:
    for r in registros:
        if str(r.get("indicador")) == indicador:
            return r.get("valor")
    return ""


def linha(label: str, valor: str) -> str:
    return f"{label:<38} {valor}"


def titulo_bloco(titulo: str) -> None:
    print("-" * 110)
    print(titulo)
    print("-" * 110)


def imprimir_lista_os(titulo: str, registros: List[Dict[str, Any]], limite: int = 10) -> None:
    titulo_bloco(titulo)
    if not registros:
        print("Nenhum registro encontrado.")
        return

    for i, r in enumerate(registros[:limite], start=1):
        print(
            f"{i:02d}. OS {str(r.get('codordemservico', '')):<8} | "
            f"Placa: {str(r.get('placa_final', '')):<10} | "
            f"Cliente: {str(r.get('cliente', '')):<28} | "
            f"Dias: {str(r.get('dias_aberto', 0)):>4} | "
            f"Prio: {str(r.get('prioridade', '')):<7} | "
            f"Valor: R$ {fmt_moeda_br(r.get('valor_total_estimado', 0)):>12}"
        )


def imprimir_lista_resumo(titulo: str, registros: List[Dict[str, Any]], chave: str, limite: int = 10) -> None:
    titulo_bloco(titulo)
    if not registros:
        print("Nenhum registro encontrado.")
        return

    for i, r in enumerate(registros[:limite], start=1):
        print(
            f"{i:02d}. {str(r.get(chave, '')):<40} | "
            f"OS: {fmt_int(r.get('qtd_os', 0)):>5} | "
            f"Placas: {fmt_int(r.get('qtd_placas', 0)):>5} | "
            f"Valor: R$ {fmt_moeda_br(r.get('valor_total_estimado', 0)):>14} | "
            f"Críticas: {fmt_int(r.get('qtd_critica', 0)):>4}"
        )


# ============================================================
# MAIN
# ============================================================
def main() -> None:
    pasta_saida = Path(__file__).resolve().parent / "saida"

    arq_geral = localizar_mais_recente(pasta_saida, "analise_resumo_executivo_*.csv")
    arq_sem_placa = localizar_mais_recente(pasta_saida, "analise_classificacao_os_sem_placa_*.csv")
    arq_recorrencia = localizar_mais_recente(pasta_saida, "analise_recorrencia_placas_resumo_executivo_*.csv")
    arq_abc = localizar_mais_recente(pasta_saida, "analise_curva_abc_placas_resumo_executivo_*.csv")

    arq_abertas_resumo = localizar_mais_recente(pasta_saida, "monitor_os_abertas_resumo_executivo_*.csv")
    arq_criticas_resumo = localizar_mais_recente(pasta_saida, "monitor_os_abertas_criticas_resumo_executivo_*.csv")
    arq_criticas_lista = localizar_mais_recente(pasta_saida, "monitor_os_abertas_criticas_lista_*.csv")
    arq_envelhecidas = localizar_mais_recente(pasta_saida, "monitor_os_abertas_envelhecidas_lista_*.csv")
    arq_sem_previsao = localizar_mais_recente(pasta_saida, "monitor_os_abertas_sem_previsao_lista_*.csv")
    arq_valor_simbolico = localizar_mais_recente(pasta_saida, "monitor_os_abertas_valor_simbolico_lista_*.csv")
    arq_clientes_criticos = localizar_mais_recente(pasta_saida, "monitor_os_abertas_criticas_clientes_*.csv")
    arq_placas_criticas = localizar_mais_recente(pasta_saida, "monitor_os_abertas_criticas_placas_*.csv")

    print("=" * 110)
    print("PAINEL DE ALERTAS OPERACIONAIS")
    print("=" * 110)

    # BLOCO 1 - DIRETORIA
    titulo_bloco("BLOCO 1 - INDICADORES ESTRATEGICOS")
    if arq_geral and arq_geral.exists():
        geral = carregar_csv(arq_geral)
        print(linha("Faturamento total", f"R$ {fmt_moeda_br(buscar_valor_indicador(geral, 'total_faturado'))}"))
        print(linha("OS faturadas", fmt_int(buscar_valor_indicador(geral, 'qtd_os_faturadas'))))
        print(linha("Placas únicas", fmt_int(buscar_valor_indicador(geral, 'qtd_placas_unicas'))))
        print(linha("Ticket médio por OS", f"R$ {fmt_moeda_br(buscar_valor_indicador(geral, 'ticket_medio_os'))}"))
        print(linha("Ticket médio por placa", f"R$ {fmt_moeda_br(buscar_valor_indicador(geral, 'ticket_medio_placa'))}"))

    if arq_abertas_resumo and arq_abertas_resumo.exists():
        abertas = carregar_csv(arq_abertas_resumo)
        print(linha("OS abertas sem faturamento", fmt_int(buscar_valor_indicador(abertas, 'qtd_os_abertas'))))
        print(linha("Valor total aberto", f"R$ {fmt_moeda_br(buscar_valor_indicador(abertas, 'valor_total_estimado'))}"))
        print(linha("Dias médios em aberto", str(buscar_valor_indicador(abertas, 'dias_aberto_medio'))))
        print(linha("Dias máximo em aberto", fmt_int(buscar_valor_indicador(abertas, 'dias_aberto_maximo'))))

    if arq_criticas_resumo and arq_criticas_resumo.exists():
        crit = carregar_csv(arq_criticas_resumo)
        print(linha("OS críticas", fmt_int(buscar_valor_indicador(crit, 'qtd_os_criticas'))))
        print(linha("OS alta prioridade", fmt_int(buscar_valor_indicador(crit, 'qtd_os_alta'))))
        print(linha("OS sem previsão", fmt_int(buscar_valor_indicador(crit, 'qtd_os_sem_previsao'))))
        print(linha("Valor total crítico", f"R$ {fmt_moeda_br(buscar_valor_indicador(crit, 'valor_total_critico'))}"))

    # BLOCO 2 - GOVERNANÇA
    titulo_bloco("BLOCO 2 - GOVERNANCA E QUALIDADE DE PROCESSO")
    if arq_sem_placa and arq_sem_placa.exists():
        sem_placa = carregar_csv(arq_sem_placa)
        for r in sem_placa:
            cls = str(r.get("classificacao_sem_placa", ""))
            if cls == "SEM_PLACA_SERVICO_GERAL":
                print(linha("Sem placa - serviço geral", f"{fmt_int(r.get('qtd_os', 0))} OS | R$ {fmt_moeda_br(r.get('valor_faturado', 0))}"))
            elif cls == "SEM_PLACA_ANALISAR":
                print(linha("Sem placa - analisar", f"{fmt_int(r.get('qtd_os', 0))} OS | R$ {fmt_moeda_br(r.get('valor_faturado', 0))}"))

    if arq_valor_simbolico and arq_valor_simbolico.exists():
        valor_simbolico = carregar_csv(arq_valor_simbolico)
        print(linha("OS com valor zero/simbólico", fmt_int(len(valor_simbolico))))

    if arq_sem_previsao and arq_sem_previsao.exists():
        sem_prev = carregar_csv(arq_sem_previsao)
        print(linha("OS sem previsão de entrega", fmt_int(len(sem_prev))))

    # BLOCO 3 - RESPONSABILIZAÇÃO
    if arq_clientes_criticos and arq_clientes_criticos.exists():
        clientes = carregar_csv(arq_clientes_criticos)
        imprimir_lista_resumo("BLOCO 3 - TOP CLIENTES PARA COBRANCA", clientes, "cliente", limite=10)

    if arq_placas_criticas and arq_placas_criticas.exists():
        placas = carregar_csv(arq_placas_criticas)
        imprimir_lista_resumo("BLOCO 4 - TOP PLACAS CRITICAS", placas, "placa", limite=10)

    # BLOCO 5 - AÇÃO IMEDIATA
    if arq_criticas_lista and arq_criticas_lista.exists():
        criticas_lista = carregar_csv(arq_criticas_lista)
        imprimir_lista_os("BLOCO 5 - TOP 15 OS PARA ACAO IMEDIATA", criticas_lista, limite=15)

    if arq_envelhecidas and arq_envelhecidas.exists():
        envelhecidas = carregar_csv(arq_envelhecidas)
        imprimir_lista_os("BLOCO 6 - TOP 15 OS ENVELHECIDAS", envelhecidas, limite=15)

    # BLOCO 6 - CONTEXTO DE FROTA
    titulo_bloco("BLOCO 7 - CONTEXTO DE FROTA E RENTABILIDADE")
    if arq_recorrencia and arq_recorrencia.exists():
        recorrencia = carregar_csv(arq_recorrencia)
        print(linha("Placas recorrentes", fmt_int(buscar_valor_indicador(recorrencia, 'qtd_placas_recorrentes'))))
        print(linha("Placas alta recorrência", fmt_int(buscar_valor_indicador(recorrencia, 'qtd_placas_alta_recorrencia'))))
        print(linha("Top placa por recorrência", str(buscar_valor_indicador(recorrencia, 'top_placa_qtd_os'))))
        print(linha("Qtd. OS top recorrência", fmt_int(buscar_valor_indicador(recorrencia, 'top_placa_qtd_os_valor') or 0)))

    if arq_abc and arq_abc.exists():
        abc = carregar_csv(arq_abc)
        print(linha("Top placa por faturamento", str(buscar_valor_indicador(abc, 'top_placa_faturamento'))))
        print(linha("Valor top placa", f"R$ {fmt_moeda_br(buscar_valor_indicador(abc, 'top_placa_valor'))}"))
        print(linha("Placas classe A", fmt_int(buscar_valor_indicador(abc, 'qtd_placas_classe_a') or 0)))

    print("=" * 110)
    print("FIM DO PAINEL DE ALERTAS OPERACIONAIS")
    print("=" * 110)


if __name__ == "__main__":
    main()
