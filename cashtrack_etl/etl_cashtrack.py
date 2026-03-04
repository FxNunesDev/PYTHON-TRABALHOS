from __future__ import annotations
from dotenv import load_dotenv
import os
import time
import requests
import pandas as pd

load_dotenv()

base=os.getenv('CASHTRACK_BASE', '').rstrip('/')
token=os.getenv('CASHTRACK_TOKEN')

if not base or not token:
    raise RuntimeError('Faltou CASHTRACK_BASE ou CASHTRACK_TOKEN no .env')

headers={
    'Accept': 'application/json',
    'Content-Type': 'application/json',
    'Authorization': f'Bearer {token}',
}


def fetch_all(endpoint: str, payload: dict, max_pages: int = 20000) -> list[dict]:
    all_rows: list[dict] = []

    for page in range(1, max_pages + 1):
        url = f"{base}{endpoint}?page={page}"
        r = requests.post(url, headers=headers, json=payload, timeout=(10, 60))

        if r.status_code != 200:
            raise RuntimeError(f"Erro {r.status_code} em {url}: {r.text[:300]}")

        data = r.json()

        # formato padrão da Cashtrack
        if isinstance(data, dict) and isinstance(data.get("data"), list):
            rows = data["data"]
            last_page = data.get("last_page")
            total = data.get("total")
            next_url = data.get("next_page_url")

            pct=(page/last_page)*100 if last_page else 0
            print(
                f"[{endpoint}] page={page}/{last_page} rows={len(rows)} total_api={total} next={bool(next_url)}",
                flush=True
            )

            if not rows:
                break

            all_rows.extend(rows)

            # ✅ acabou de verdade
            if not next_url:
                break

        # fallback se vier lista direta
        elif isinstance(data, list):
            rows = data
            print(f"[{endpoint}] page={page} rows={len(rows)}", flush=True)

            if not rows:
                break

            all_rows.extend(rows)

        else:
            raise RuntimeError(f"Formato inesperado em {url}: {str(data)[:300]}")

        time.sleep(0.05)

    return all_rows

    print("TOTAL BAIXADO:", len(all_rows), "| TOTAL API:", data.get("total"))


def main():
    payload_base = {'id': None}

    receitas = fetch_all('/cliente/show/receitas', payload_base)
    gastos = fetch_all('/cliente/show/gastos', payload_base)

    df_receitas = pd.json_normalize(receitas)
    df_gastos = pd.json_normalize(gastos)

    df_receitas["tipo"] = "receita"
    df_gastos["tipo"] = "gasto"

    from pathlib import Path
    out_dir = Path(__file__).resolve().parent / "output"
    out_dir.mkdir(parents=True, exist_ok=True)

    df_receitas.to_csv(out_dir / "cashtrack_receitas.csv", index=False, encoding="utf-8-sig")
    df_gastos.to_csv(out_dir / "cashtrack_gastos.csv", index=False, encoding="utf-8-sig")

    print("Arquivos gerados:")
    print(out_dir / "cashtrack_receitas.csv")
    print(out_dir / "cashtrack_gastos.csv")


if __name__=='__main__':
    main()

