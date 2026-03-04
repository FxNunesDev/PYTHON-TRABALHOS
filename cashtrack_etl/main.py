from dotenv import load_dotenv
import os
import requests

load_dotenv()

base=os.getenv('CASHTRACK_BASE','').rstrip('/')
token=os.getenv('CASHTRACK_TOKEN')
url=f'{base}/cliente/show/cadastros?pages=1'


headers={
    'Accept': 'application/json',
    'Content-Type': 'application/json',    
    'Authorization': f'Bearer {token}'
    }

payload={
    'id': None,
    'apelido': '',
    'empresa': ''
}


response=requests.post(url, headers=headers, json=payload, timeout=30)
print('Status:', response.status_code)
print('Resposta (inicio):', response.text[:400])