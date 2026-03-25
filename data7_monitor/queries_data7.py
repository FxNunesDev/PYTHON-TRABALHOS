"""
Queries SQL centralizadas do Data7.

Todos os scripts devem importar daqui
para evitar SQL espalhado pelo projeto.
"""

# =========================================================
# TESTES BÁSICOS
# =========================================================

QUERY_TESTE_CONEXAO = """
SELECT
    current_database() AS banco,
    current_user AS usuario,
    version() AS versao_postgres
"""

QUERY_LISTAR_SCHEMAS = """
SELECT schema_name
FROM information_schema.schemata
ORDER BY schema_name
"""

QUERY_LISTAR_TABELAS = """
SELECT
    table_schema,
    table_name
FROM information_schema.tables
WHERE table_type = 'BASE TABLE'
  AND table_schema NOT IN ('pg_catalog', 'information_schema')
ORDER BY table_schema, table_name
"""

QUERY_MAIORES_TABELAS = """
SELECT
    schemaname,
    relname,
    n_live_tup
FROM pg_stat_user_tables
ORDER BY n_live_tup DESC
"""

# =========================================================
# ORDEM DE SERVIÇO
# =========================================================

QUERY_ORDEM_SERVICO_BASE = """
SELECT *
FROM dbo.ordemservico
LIMIT 200
"""

QUERY_ORDEM_SERVICO_ESTRUTURA = """
SELECT
    ordinal_position,
    column_name,
    data_type,
    character_maximum_length,
    is_nullable
FROM information_schema.columns
WHERE table_schema = 'dbo'
  AND table_name = 'ordemservico'
ORDER BY ordinal_position
"""

QUERY_ORDEM_SERVICO_ULTIMOS_90_DIAS = """
SELECT *
FROM dbo.ordemservico
WHERE data >= CURRENT_DATE - INTERVAL '90 days'
ORDER BY data DESC
"""

QUERY_ORDEM_SERVICO_POR_DIA = """
SELECT
    DATE(data) AS dia,
    COUNT(*) AS total_os
FROM dbo.ordemservico
GROUP BY DATE(data)
ORDER BY dia DESC
"""

# =========================================================
# BUSCAS DE APOIO
# =========================================================

QUERY_TABELAS_RELEVANTES = """
SELECT
    table_schema,
    table_name
FROM information_schema.tables
WHERE table_schema NOT IN ('pg_catalog','information_schema')
  AND (
      table_name ILIKE '%ordem%'
      OR table_name ILIKE '%servico%'
      OR table_name ILIKE '%cliente%'
      OR table_name ILIKE '%veiculo%'
      OR table_name ILIKE '%placa%'
      OR table_name ILIKE '%nota%'
      OR table_name ILIKE '%nfe%'
      OR table_name ILIKE '%nfse%'
      OR table_name ILIKE '%fatur%'
  )
ORDER BY table_schema, table_name
"""

QUERY_COLUNAS_RELEVANTES = """
SELECT
    table_schema,
    table_name,
    column_name,
    data_type
FROM information_schema.columns
WHERE table_schema NOT IN ('pg_catalog','information_schema')
  AND (
      column_name ILIKE '%placa%'
      OR column_name ILIKE '%cliente%'
      OR column_name ILIKE '%valor%'
      OR column_name ILIKE '%total%'
      OR column_name ILIKE '%data%'
      OR column_name ILIKE '%nota%'
      OR column_name ILIKE '%nfe%'
      OR column_name ILIKE '%nfse%'
  )
ORDER BY table_schema, table_name, column_name
"""

QUERY_BASE_FATURAMENTO_OS = """
SELECT *
FROM dbo.vw_dashboard_faturamento_os
"""

QUERY_BASE_FATURAMENTO_OS = """
SELECT *
FROM vw_dashboard_faturamento_os
"""