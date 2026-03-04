import os
import requests
from pathlib import Path
from dotenv import load_dotenv

env_path=Path(__file__).resolve().parent/'.env'
load_dotenv(env_path)

print("=== INICIO SCRIPT ===")

# carrega .env
#load_dotenv()
#print('BASE_URL:', BASE_URL)
#print('TOKEN existe?:', bool(os.getenv('CASHTRACK_TOKEN')))

BASE_URL = os.getenv("CASHTRACK_BASE")
TOKEN = os.getenv("CASHTRACK_TOKEN")
TH = os.getenv("CASHTRACK_TH")

print('ENV_PATH:', env_path)
print("BASE_URL:", BASE_URL)
print("TOKEN existe?:", bool(TOKEN))
print("TH existe?:", bool(TH))

if not BASE_URL or not TOKEN:
    raise RuntimeError("ENV não carregou corretamente")

url=f'{BASE_URL}/cliente/show/receitas'

headers = {
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json"
}

if TH:
    headers["TH"] = TH

payload = {
    "id": None
}

print("Chamando URL:", url)

resp = requests.post(
    url,
    headers=headers,
    json=payload,
    timeout=30   # ← ISSO EVITA TRAVAR
)

print("Status:", resp.status_code)
print("Resposta, resp.text[:300]")

print("=== FIM SCRIPT ===")