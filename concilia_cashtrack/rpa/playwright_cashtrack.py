# -*- coding: utf-8 -*-
"""Entrada principal do fluxo OFX.

O CashTrack migrou para o Numera OS (Laravel/Inertia, sem Livewire), entao este
entrypoint agora roda o fluxo novo em ``src/cashtrack/conciliar_ofx_numera.py``:

    OFX -> limpeza -> import via API -> classificacao por regras YAML

Uso:
    python rpa/playwright_cashtrack.py                # importa + classifica
    python rpa/playwright_cashtrack.py --dry-run      # previa + plano (nao grava)
    python rpa/playwright_cashtrack.py --sem-classificar
    python rpa/playwright_cashtrack.py --mostrar-navegador
    python rpa/playwright_cashtrack.py --dia-lote 05-10-2026   # ancora fim de semana

Inclui as etapas de casamento 'a pagar' e RETIRADA SOCIOS de fim de semana.

O antigo fluxo Selenium/Livewire (``selenium_cashtrack_v5``) nao e mais usado.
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


FLAGS_ACAO = (
    "--aplicar",
    "--dry-run",
    "--somente-diagnostico",
    "--pular-importacao",
    "--sem-classificar",
    "--a-pagar-fechar-restante",
)


def main() -> int:
    argumentos = sys.argv[1:]
    if not any(flag in argumentos for flag in FLAGS_ACAO):
        argumentos = ["--aplicar", *argumentos]
    if "--corrigir-texto" not in argumentos:
        argumentos = [*argumentos, "--corrigir-texto"]
    return numera_main(argumentos)


if __name__ == "__main__":
    raise SystemExit(main())
