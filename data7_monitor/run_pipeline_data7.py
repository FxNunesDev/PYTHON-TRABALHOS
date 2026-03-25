#Aqui está o orquestrador

import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

scripts = [
    "export_base_faturamento.py",
    "analise_geral_profissional.py",
    "analise_os_sem_placa_profissional.py",
    "leitura_analitica_os_sem_placa.py",
    "analise_recorrencia_placas.py",
    "analise_curva_abc_placas.py",
    "painel_executivo_terminal.py"
]

print("=" * 100)
print("PIPELINE ANALITICO DATA7")
print("=" * 100)

for script in scripts:

    script_path = BASE_DIR / script

    print("\n" + "-" * 100)
    print(f"Executando: {script}")
    print("-" * 100)

    try:
        subprocess.run(
            [sys.executable, str(script_path)],
            check=True
        )
    except subprocess.CalledProcessError:
        print(f"\nERRO ao executar {script}")
        sys.exit(1)

print("\n" + "=" * 100)
print("PIPELINE FINALIZADO COM SUCESSO")
print("=" * 100)