from db import executar_query
from queries_data7 import QUERY_TESTE_CONEXAO

print("Iniciando teste de banco...")

df = executar_query(QUERY_TESTE_CONEXAO)

print("\nResultado da query de teste:")
print(df)

print("\n✅ Teste concluído com sucesso!")