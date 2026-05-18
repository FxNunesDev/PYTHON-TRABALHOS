# Padrão de Conexão Data7

## Diretriz
Usar sempre o padrão já adotado no projeto, baseado em `.env` e `db.py`.

## Referência de implementação
```python
import os
from sqlalchemy import create_engine

def get_engine():
    db_url = os.getenv("DATABASE_URL") or os.getenv("DATA7_DATABASE_URL")
    if db_url:
        return create_engine(db_url)

    host = os.getenv("PGHOST", "localhost")
    port = os.getenv("PGPORT", "7777")
    database = os.getenv("PGDATABASE", "RedeService")
    user = os.getenv("PGUSER", "postgres")
    password = os.getenv("PGPASSWORD", "")

    return create_engine(
        f"postgresql+psycopg2://{user}:{password}@{host}:{port}/{database}"
    )
```

## Regras
- Não duplicar esse padrão em vários arquivos sem necessidade.
- Se existir `db.py`, centralizar a conexão nele.
- Scripts devem importar a conexão central, não recriar lógica.

## Checklist
- `.env` carregado
- conexão sem segredo hardcoded
- logs sem exposição de senha
- engine reutilizável
