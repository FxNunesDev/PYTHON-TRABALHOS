# -*- coding: utf-8 -*-
"""Entrada do fluxo OFX para a conta SICOOB NERO.

Mesmo fluxo real do ``playwright_cashtrack`` (``src/cashtrack/conciliar_ofx_numera.py``),
porem com a conta bancaria fixada em **SICOOB NERO** (``bank_account_id=3457``).

As regras de classificacao sao as mesmas do SICOOB WAGNER: a base
``Regras/regras_auto.yaml`` + ``Regras/regras_aprendidas_*`` e global (o ``when_all``
casa pela descricao, nao pelo banco). Por isso os títulos que ja estao no
conciliador do NERO sao classificados com as regras existentes.

Diferente do SICOOB WAGNER (OFX importado manualmente), o **SICOOB NERO vem do
OpenFinance** e ja cai direto no conciliador do Numera. Portanto este fluxo
**nunca importa OFX**: apenas classifica o que ja esta pendente no conciliador.

Por padrao este fluxo:
    - NAO importa OFX (``--pular-importacao`` sempre ligado): o extrato ja chegou;
    - NAO mexe no card ``a pagar`` (``--sem-a-pagar``): foco em classificar os títulos;
    - aplica a classificacao (``--aplicar``), como no ``playwright_cashtrack``.

Uso:
    python rpa/playwright_cashtrack_nero.py                # classifica o NERO
    python rpa/playwright_cashtrack_nero.py --dry-run      # previa, nao grava
    python rpa/playwright_cashtrack_nero.py --somente-diagnostico
    python rpa/playwright_cashtrack_nero.py --sem-classificar
    python rpa/playwright_cashtrack_nero.py --banco-id 3457   # explicito (idem)

Tambem roda as etapas comuns do fluxo real: casamento 'a pagar' (pulado aqui) e
RETIRADA SOCIOS de fim de semana (ancorada em ``--dia-lote DD-MM-YYYY``). Como o
NERO e OpenFinance e nao importa OFX, a data do lote vem dos pendentes do
conciliador quando ``--dia-lote`` nao e informado.
"""

import os
import sys
from pathlib import Path

os.environ["PYTHONUTF8"] = "1"
os.environ["PYTHONIOENCODING"] = "utf-8"

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.cashtrack.conciliar_ofx_numera import main as numera_main


BANCO_NERO_ID = "3457"
BANCO_NERO = "SICOOB NERO"

FLAGS_ACAO = (
    "--aplicar",
    "--dry-run",
    "--somente-diagnostico",
    "--pular-importacao",
    "--sem-classificar",
)


def _tem_banco(argumentos: list) -> bool:
    return any(
        arg in ("--banco", "--banco-id") or arg.startswith("--banco=") or arg.startswith("--banco-id=")
        for arg in argumentos
    )


def main() -> int:
    argumentos = sys.argv[1:]

    if not any(flag in argumentos for flag in FLAGS_ACAO):
        argumentos = ["--aplicar", *argumentos]

    if not _tem_banco(argumentos):
        argumentos = ["--banco-id", BANCO_NERO_ID, *argumentos]

    # OpenFinance: o extrato ja cai no conciliador do Numera. Nunca importa OFX.
    if "--pular-importacao" not in argumentos:
        argumentos = ["--pular-importacao", *argumentos]

    # Foco: classificar. Nao mexe no casamento 'a pagar' de outras contas.
    if "--sem-a-pagar" not in argumentos:
        argumentos = ["--sem-a-pagar", *argumentos]

    # Padroniza automaticamente as descricoes do Nero, removendo marcadores
    # tecnicos do OpenFinance e preservando o texto humano.
    if "--corrigir-texto" not in argumentos:
        argumentos = ["--corrigir-texto", *argumentos]

    return numera_main(argumentos)


if __name__ == "__main__":
    raise SystemExit(main())
