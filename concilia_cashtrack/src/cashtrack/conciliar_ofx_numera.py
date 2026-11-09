# -*- coding: utf-8 -*-
"""CLI do fluxo OFX no Numera OS (novo CashTrack).

Substitui o antigo fluxo Selenium/Livewire por:
    OFX bruto -> limpeza (engine_regras.tratador_ofx) -> importacao via API
    Numera -> classificacao em lote via regras YAML -> conciliador/bulk-classify.

Exemplos:

    # So diagnostica: login, lista contas, mostra pendentes (nao altera nada)
    python -m src.cashtrack.conciliar_ofx_numera --somente-diagnostico --mostrar-navegador

    # Simula: previa do OFX + plano de classificacao (nao sobe/nem classifica)
    python -m src.cashtrack.conciliar_ofx_numera --dry-run

    # Executa de verdade (importa e classifica)
    python -m src.cashtrack.conciliar_ofx_numera --aplicar

    # Importa sem classificar
    python -m src.cashtrack.conciliar_ofx_numera --sem-classificar
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from engine_regras.tratador_ofx import tratar_arquivo_ofx  # noqa: E402
from src.numera import a_pagar  # noqa: E402
from src.numera import calendario_financeiro as calendario  # noqa: E402
from src.numera import classificador_numera as classificador  # noqa: E402
from src.numera import corrigir_texto  # noqa: E402
from src.numera import fim_de_semana  # noqa: E402
from src.numera import importar_ofx  # noqa: E402
from src.numera import migrar_regras  # noqa: E402
from src.numera.diagnostico import Diagnostico  # noqa: E402
from src.numera.sessao_numera import NumeraErro, SessaoNumera  # noqa: E402


def _env(nome: str) -> str:
    return os.getenv(nome, "").strip()


_DIAG_ATIVO: Optional[Diagnostico] = None


def _log(msg: str) -> None:
    print(msg, flush=True)
    if _DIAG_ATIVO is not None:
        _DIAG_ATIVO.log(msg)


def achar_ofx_mais_recente(pasta: Path) -> Path:
    arquivos = list(pasta.rglob("*.ofx")) + list(pasta.rglob("*.OFX"))
    if not arquivos:
        raise FileNotFoundError(f"Nenhum arquivo OFX encontrado em: {pasta}")
    return max(arquivos, key=lambda p: p.stat().st_mtime)


def resolver_banco(sessao: SessaoNumera, nome: Optional[str], banco_id: Optional[str]) -> int:
    id_direto = banco_id or _env("NUMERA_BANCO_ID") or _env("CASH_BANCO_ID")
    if id_direto:
        return int(str(id_direto).replace(".0", "").strip())

    alvo = (nome or _env("CASH_BANCO") or "").strip()
    if not alvo:
        raise NumeraErro(
            "Informe --banco-id/--banco (ou NUMERA_BANCO_ID/CASH_BANCO no .env)."
        )

    bancos = sessao.listar_bancos()
    for banco in bancos:
        rotulos = [
            banco.get("nickname"),
            banco.get("name"),
            banco.get("bank_name"),
        ]
        bank = banco.get("bank")
        if isinstance(bank, dict):
            rotulos.append(bank.get("name"))
        rotulos_texto = [str(r).upper() for r in rotulos if r]
        if any(alvo.upper() in r for r in rotulos_texto):
            return int(banco["id"])

    disponiveis = ", ".join(
        str(b.get("nickname") or b.get("name") or b.get("id")) for b in bancos
    ) or "(nenhuma conta lida)"
    raise NumeraErro(f"Conta '{alvo}' nao encontrada. Disponiveis: {disponiveis}")


def _caminhos_regras(args: argparse.Namespace) -> List[str]:
    if args.regras:
        return list(args.regras)
    return [
        _env("CASH_RULES_YAML"),
        _env("CASH_RULES_APRENDIDAS_YAML"),
        str(PROJECT_ROOT / "Regras" / "regras_aprendidas_numera.yaml"),
    ]


def _periodos_amostra(quantidade: int = 6) -> List[str]:
    hoje = datetime.now()
    periodos = []
    ano, mes = hoje.year, hoje.month
    for _ in range(max(1, quantidade)):
        periodos.append(f"{ano:04d}-{mes:02d}")
        mes -= 1
        if mes == 0:
            mes = 12
            ano -= 1
    return periodos


def _periodos_a_pagar(resumo: Dict[str, Any]) -> List[str]:
    """Periodos (YYYY-MM) para consultar o card a_pagar no Numera.

    Usa as datas do OFX importado (resultado ou previa); sem elas, o mes atual.
    """
    importacao = resumo.get("importacao") or {}
    resultado = importacao.get("resultado") or {}
    previa = importacao.get("previa") or resumo.get("previa") or {}
    periodo = previa.get("period") or {}
    datas = [
        resultado.get("first_tx_date"),
        resultado.get("last_tx_date"),
        periodo.get("from"),
        periodo.get("to"),
    ]
    periodos = sorted({str(d)[:7] for d in datas if d})
    return periodos or _periodos_amostra(1)


def _dia_do_lote(
    resumo: Dict[str, Any],
    args: argparse.Namespace,
    pendentes: Optional[List[Dict[str, Any]]] = None,
) -> Optional[Any]:
    """Data de referencia do lote (ancora do fim de semana).

    Prioridade: ``--dia-lote`` (DD-MM-YYYY) → datas do OFX importado → maior
    data dos pendentes do conciliador (caso NERO/OpenFinance, sem importacao) →
    hoje.
    """
    direto = calendario.parse_data(getattr(args, "dia_lote", None))
    if direto is not None:
        return direto

    importacao = resumo.get("importacao") or {}
    resultado = importacao.get("resultado") or {}
    previa = importacao.get("previa") or resumo.get("previa") or {}
    period = previa.get("period") or {}
    for valor in (
        resultado.get("first_tx_date"),
        resultado.get("last_tx_date"),
        period.get("from"),
        period.get("to"),
    ):
        dia = calendario.parse_data(valor)
        if dia is not None:
            return dia

    datas_pend = [
        calendario.parse_data(p.get("pgto") or p.get("data"))
        for p in (pendentes or [])
    ]
    datas_pend = [d for d in datas_pend if d is not None]
    if datas_pend:
        return max(datas_pend)

    return calendario.parse_data(datetime.now().strftime("%Y-%m-%d"))


def _carregar_mapa(args: argparse.Namespace) -> Dict[str, Any]:
    caminho = Path(args.mapa) if args.mapa else (PROJECT_ROOT / "Regras" / "mapa_numera.json")
    if not caminho.is_absolute():
        caminho = (PROJECT_ROOT / caminho).resolve()
    mapa = migrar_regras.carregar_mapa(caminho)
    if mapa:
        _log(f"[mapa] carregado de {caminho}")
    return mapa


def _preparar_ofx(args: argparse.Namespace, diag: Diagnostico) -> Path:
    if args.arquivo:
        caminho = Path(args.arquivo)
        if not caminho.exists():
            raise FileNotFoundError(f"Arquivo informado nao existe: {caminho}")
        return caminho

    pasta_entrada = PROJECT_ROOT / "01_EntradaOFX" / "ofx"
    if not pasta_entrada.exists():
        raise FileNotFoundError(f"Pasta de entrada nao encontrada: {pasta_entrada}")

    bruto = achar_ofx_mais_recente(pasta_entrada)
    _log(f"[ofx] bruto mais recente: {bruto.name}")
    diag.evento("ofx_bruto", caminho=str(bruto))

    if args.nao_tratar:
        return bruto

    pasta_saida = PROJECT_ROOT / "01_EntradaOFX" / "ofx_tratado"
    tratado = tratar_arquivo_ofx(bruto, pasta_saida)
    _log(f"[ofx] tratado gerado: {Path(tratado).name}")
    diag.evento("ofx_tratado", caminho=str(tratado))
    return Path(tratado)


def executar(args: argparse.Namespace) -> int:
    global _DIAG_ATIVO
    diag = Diagnostico(nome="ofx_numera")
    _DIAG_ATIVO = diag
    diag.auditoria("inicio_execucao", comando=" ".join(sys.argv), argumentos=vars(args))
    _log("🧰 === [1/5] PREPARAÇÃO ===")
    _log(f"[diag] pasta: {diag.dir}")

    caminhos_regras = _caminhos_regras(args)
    regras = classificador.carregar_regras(caminhos_regras)
    _log(f"📚 Regras carregadas: {len(regras)}")
    for caminho in caminhos_regras:
        _log(f"   └─ {caminho or '(vazio)'}")
    diag.auditoria("regras_carregadas", total=len(regras), arquivos=caminhos_regras)

    sessao = SessaoNumera(headless=not args.mostrar_navegador, log=_log)
    resumo: Dict[str, Any] = {
        "arquivo": None,
        "banco_id": None,
        "regras": len(regras),
        "dry_run": args.dry_run,
    }

    try:
        _log("🔐 === [2/5] SESSÃO NUMERA ===")
        sessao.abrir()
        _log(f"[login] sessao ativa ({sessao.base_url})")
        diag.evento(
            "sessao_aberta",
            base_url=sessao.base_url,
            temp_playwright=str(sessao.temp_playwright) if sessao.temp_playwright else None,
        )

        catalogo = migrar_regras.catalogo_do_numera(sessao)
        mapa = _carregar_mapa(args)
        if args.construir_mapa:
            periodos = args.periodos or _periodos_amostra(6)
            _log(f"[mapa] construindo com periodos: {', '.join(periodos)}")
            mapa = migrar_regras.construir_mapa(
                sessao, regras, periodos, min_votos=args.mapa_min_votos
            )
            destino = Path(args.mapa) if args.mapa else (PROJECT_ROOT / "Regras" / "mapa_numera.json")
            if not destino.is_absolute():
                destino = (PROJECT_ROOT / destino).resolve()
            migrar_regras.salvar_mapa(mapa, destino)
            _log(f"[mapa] salvo em {destino} (meta={mapa.get('meta')})")
        resumo["mapa"] = {
            "cat": len(mapa.get("cat") or {}),
            "con": len(mapa.get("con") or {}),
            "cen": len(mapa.get("cen") or {}),
            "pm": len(mapa.get("pm") or {}),
            "dre": len(mapa.get("dre") or {}),
        }

        if args.somente_diagnostico:
            bancos = sessao.listar_bancos()
            _log("[bancos] " + (", ".join(
                f"{b.get('id')}:{b.get('nickname') or b.get('name')}" for b in bancos
            ) or "(nenhuma conta)"))
            pendentes = classificador.listar_pendentes(
                sessao, card=args.card, banks=args.banco_id, per_page=args.per_page, diag=diag
            )
            _log(f"[conciliador] {len(pendentes)} linha(s) pendente(s) no card '{args.card}'")
            resumo["bancos"] = len(bancos)
            resumo["pendentes"] = len(pendentes)
            diag.salvar_summary(resumo)
            return 0

        banco_id = resolver_banco(sessao, args.banco, args.banco_id)
        resumo["banco_id"] = banco_id
        _log(f"[banco] usando bank_account_id={banco_id}")

        _log("📥 === [3/5] IMPORTAÇÃO OFX ===")
        if not args.pular_importacao:
            caminho_ofx = _preparar_ofx(args, diag)
            resumo["arquivo"] = str(caminho_ofx)
            nome, conteudo = importar_ofx.ler_arquivo_ofx(caminho_ofx)

            if args.dry_run:
                previa = importar_ofx.preview(sessao, banco_id, conteudo, nome)
                resumo["previa"] = previa
                _log(f"[previa] status={previa.get('status')} novos={previa.get('new_count')} "
                     f"duplicados={previa.get('duplicate_count')} "
                     f"tirados_de_vez={previa.get('tirados_de_vez_count')}")
            else:
                resultado = importar_ofx.importar(
                    sessao,
                    banco_id,
                    conteudo,
                    nome,
                    permitir_duplicados=args.permitir_duplicados,
                    trazer_tirados_de_vez=args.trazer_tirados,
                    timeout_seg=args.timeout,
                    diag=diag,
                )
                resumo["importacao"] = resultado
                _log(f"[importacao] status={resultado.get('status')} batch={resultado.get('batch_id')}")
                if resultado.get("status") == "done":
                    final = resultado.get("resultado") or {}
                    _log(f"[importacao] novos={final.get('imported_count')} "
                         f"ignorados={final.get('ignored_count')} "
                         f"tirados_de_vez={final.get('tirados_de_vez_count')}")
        else:
            _log("[importacao] pulada (--pular-importacao)")

        _log("🤝 === [3.5/5] CASAMENTO 'A PAGAR' (titulos existentes) ===")
        ids_casados: set = set()
        if args.sem_a_pagar:
            _log("[a_pagar] pulado (--sem-a-pagar)")
        else:
            periodos_ap = _periodos_a_pagar(resumo)
            propostas = a_pagar.listar_propostas(sessao, periodos_ap, diag=diag)
            for proposta in propostas:
                ofx = proposta["ofx"]
                cand = proposta["cand"]
                _log(
                    f"[a_pagar] tx {ofx.get('tx_id')} '{str(ofx.get('desc') or '')[:60]}' "
                    f"-> titulo {cand.get('previsto_id')} '{cand.get('descricao')}'"
                )
            resumo["a_pagar"] = {"periodos": periodos_ap, "propostas": len(propostas)}
            if propostas and args.aplicar and not args.dry_run:
                saida = a_pagar.aplicar(
                    sessao, propostas, fechar_restante=args.a_pagar_fechar_restante
                )
                resumo["a_pagar"]["aplicado"] = saida["pairs"]
                _log(f"[a_pagar] baixados {saida['pairs']} titulo(s)")
            else:
                _log(f"[a_pagar] {len(propostas)} casamento(s) proposto(s) (dry-run/sem --aplicar)")
            for proposta in propostas:
                try:
                    ids_casados.add(int(proposta["ofx"]["tx_id"]))
                except (TypeError, ValueError):
                    pass

        _log("🗓️ === [3.8/5] RETIRADA SOCIOS (fim de semana) ===")
        if args.sem_retirada_socios:
            _log("[retirada_socios] pulado (--sem-retirada-socios)")
        else:
            pendentes = classificador.listar_pendentes(
                sessao, card=args.card, banks=banco_id, per_page=args.per_page, diag=diag
            )
            dia_lote = _dia_do_lote(resumo, args, pendentes)
            dias_fds = calendario.fim_de_semana_antes(dia_lote) if dia_lote else []
            tem_fds = bool(dia_lote) and calendario.tem_fim_de_semana_antes(dia_lote)
            resumo["retirada_socios"] = {
                "dia_lote": str(dia_lote) if dia_lote else None,
                "fim_de_semana": [str(d) for d in dias_fds],
                "candidatos": 0,
                "renomeados": 0,
            }
            if not tem_fds:
                _log(f"[retirada_socios] lote {dia_lote} nao e pos-fim-de-semana (sem acao)")
            else:
                plano = classificador.planejar(
                    pendentes, regras, mapa=mapa, catalogo=catalogo, rigoroso=args.rigoroso
                )
                candidatos = [
                    it
                    for it in fim_de_semana.selecionar_candidatos(plano["sem_regra"])
                    if it.get("source_table") == "tx"
                ]
                resumo["retirada_socios"]["candidatos"] = len(candidatos)
                _log(
                    f"[retirada_socios] fim de semana "
                    f"{', '.join(resumo['retirada_socios']['fim_de_semana'])} | "
                    f"{len(candidatos)} lancamento(s) sem dados"
                )
                for it in candidatos:
                    _log(f"[retirada_socios] tx {it['id']} v={it.get('valor_cents')} '{it.get('desc')}'")
                if candidatos and args.aplicar and not args.dry_run:
                    renomeados = 0
                    for it in candidatos:
                        try:
                            dados = sessao.edit_data(it["id"])
                            payload = corrigir_texto._montar_payload(
                                dados, fim_de_semana.DESCRICAO_RETIRADA
                            )
                            sessao.atualizar_transacao(it["id"], payload)
                            renomeados += 1
                            if diag is not None:
                                diag.evento(
                                    "retirada_socios_renomeada",
                                    id=it["id"],
                                    antes=it.get("desc"),
                                    depois=fim_de_semana.DESCRICAO_RETIRADA,
                                )
                        except Exception as exc:  # noqa: BLE001
                            _log(f"[retirada_socios] erro tx {it['id']}: {type(exc).__name__}: {exc}")
                    resumo["retirada_socios"]["renomeados"] = renomeados
                    _log(f"[retirada_socios] {renomeados} renomeado(s) para '{fim_de_semana.DESCRICAO_RETIRADA}'")
                elif candidatos:
                    _log("[retirada_socios] dry-run/sem --aplicar: nada gravado")

        _log("🧠 === [4/5] CLASSIFICAÇÃO (regras YAML) ===")
        if not args.sem_classificar:
            resumo["classificacao"] = classificador.classificar(
                sessao,
                regras=regras,
                card=args.card,
                banks=banco_id,
                aplicar_mudancas=args.aplicar and not args.dry_run,
                per_page=args.per_page,
                mapa=mapa,
                catalogo=catalogo,
                periodos=args.periodos or _periodos_amostra(2),
                verbose=not args.silencioso,
                rigoroso=args.rigoroso,
                excluir_ids=ids_casados,
                diag=diag,
            )
            cls = resumo["classificacao"]
            _log(f"[classificacao] pendentes={cls.get('pendentes')} grupos={cls.get('grupos')} "
                 f"sem_regra={cls.get('sem_regra')} invalidas={cls.get('invalidas')} "
                 f"transferencias={cls.get('transferencias', 0)} "
                 f"salvos={cls.get('salvos', 0)} falhas={cls.get('falhas', 0)} "
                 f"aplicado={cls.get('aplicado')}")
        else:
            _log("[classificacao] pulada (--sem-classificar)")

        if args.corrigir_texto:
            periodo = args.periodo or datetime.now().strftime("%Y-%m")
            resumo["correcao"] = corrigir_texto.corrigir_periodo(
                sessao,
                periodo,
                aplicar=not args.dry_run,
                filtros_extras={"bank_account_id": banco_id},
                diag=diag,
            )
            corr = resumo["correcao"]
            _log(f"[correcao] periodo={periodo} lidas={corr.get('lidas')} "
                 f"a_corrigir={corr.get('a_corrigir')} aplicado={corr.get('aplicado')}")

        _log("📋 === [5/5] RESUMO ===")
        caminho_summary = diag.salvar_summary(resumo)
        _log(f"[diag] summary: {caminho_summary}")
        diag.auditoria("fim_execucao", resumo=resumo)
        _log(f"📝 [diag] log textual: {diag.txt_path}")
        _log(f"🧾 [diag] auditoria: {diag.audit_path}")
        return 0

    except NumeraErro as exc:
        _log(f"[erro] {exc}")
        diag.evento("erro", mensagem=str(exc))
        diag.salvar_summary({**resumo, "erro": str(exc)})
        return 2
    except Exception as exc:  # noqa: BLE001
        _log(f"[erro inesperado] {type(exc).__name__}: {exc}")
        diag.evento("erro_inesperado", erro_tipo=type(exc).__name__, mensagem=str(exc))
        diag.salvar_summary({**resumo, "erro": f"{type(exc).__name__}: {exc}"})
        return 1
    finally:
        sessao.fechar()


def montar_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Fluxo OFX no Numera OS")
    p.add_argument("--arquivo", help="OFX especifico (bruto ou ja tratado)")
    p.add_argument("--banco", help="Nome da conta bancaria (ex.: SICOOB WAGNER)")
    p.add_argument("--banco-id", help="bank_account_id numerico")
    p.add_argument("--card", default="todos", help="Card do conciliador (default: todos)")
    p.add_argument("--regras", nargs="*", help="Caminhos YAML de regras")
    p.add_argument("--per-page", type=int, default=200)
    p.add_argument("--timeout", type=float, default=240.0, help="Timeout da importacao (s)")
    p.add_argument("--aplicar", action="store_true", help="Aplica a classificacao (bulk-classify)")
    p.add_argument("--sem-classificar", action="store_true", help="Importa sem classificar")
    p.add_argument("--pular-importacao", action="store_true", help="Nao importa OFX")
    p.add_argument("--sem-a-pagar", action="store_true", dest="sem_a_pagar",
                   help="Nao casa lancamentos com titulos 'A pagar' do Numera")
    p.add_argument("--a-pagar-fechar-restante", action="store_true", dest="a_pagar_fechar_restante",
                   help="Envia close_remainder=true no /conciliador/baixar")
    p.add_argument("--sem-retirada-socios", action="store_true", dest="sem_retirada_socios",
                   help="Nao trata lancamentos 'sem dados' pos-fim-de-semana como RETIRADA SOCIOS")
    p.add_argument("--dia-lote", dest="dia_lote",
                   help="Data do lote (DD-MM-YYYY) para ancorar o fim de semana")
    p.add_argument("--somente-diagnostico", action="store_true", help="Login + leitura, sem alterar")
    p.add_argument("--dry-run", action="store_true", help="Previa OFX + plano, sem gravar")
    p.add_argument("--permitir-duplicados", action="store_true")
    p.add_argument("--trazer-tirados", action="store_true", dest="trazer_tirados")
    p.add_argument("--nao-tratar", action="store_true", help="Nao limpa as descricoes do OFX")
    p.add_argument("--corrigir-texto", action="store_true", dest="corrigir_texto",
                   help="Corrige o campo description dos lancamentos do periodo")
    p.add_argument("--periodo", help="Periodo p/ correcao: YYYY-MM ou range:YYYY-MM-DD:YYYY-MM-DD")
    p.add_argument("--mapa", help="JSON do de/para de IDs (default: Regras/mapa_numera.json)")
    p.add_argument("--construir-mapa", action="store_true", dest="construir_mapa",
                   help="Gera o de/para cruzando lancamentos ja classificados com o YAML")
    p.add_argument("--periodos", nargs="*", help="Periodos YYYY-MM para amostra do mapa")
    p.add_argument("--mapa-min-votos", type=int, default=1, dest="mapa_min_votos")
    p.add_argument("--mostrar-navegador", action="store_true", help="Roda com a janela visivel")
    p.add_argument("--silencioso", action="store_true", help="Reduz o log detalhado por linha")
    p.add_argument("--rigoroso", action="store_true",
                   help="Exige todos os tokens da regra (desliga o match inteligente)")
    return p


def main(argv: Optional[List[str]] = None) -> int:
    args = montar_parser().parse_args(argv)
    return executar(args)


if __name__ == "__main__":
    raise SystemExit(main())
