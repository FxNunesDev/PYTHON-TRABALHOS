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

QUERY_BASE_MASTER_DADOS_V6 = """
WITH titulo_por_os AS (
    SELECT
        cr.codordemservico,
        COUNT(*) AS titulos_qtd,
        COUNT(*) FILTER (
            WHERE cr.datarecebimento IS NOT NULL
               OR COALESCE(cr.valorrecebido, 0) >= COALESCE(cr.valor, 0)
               OR cr.status = 'B'
        ) AS titulos_recebidos_qtd,
        COUNT(*) FILTER (
            WHERE cr.datarecebimento IS NULL
              AND COALESCE(cr.saldoreceber, 0) > 0
              AND cr.datavencimento < CURRENT_DATE
              AND cr.status = 'A'
        ) AS titulos_em_atraso_qtd,
        COUNT(*) FILTER (
            WHERE cr.datarecebimento IS NULL
              AND COALESCE(cr.saldoreceber, 0) > 0
              AND cr.datavencimento >= CURRENT_DATE
              AND cr.status = 'A'
        ) AS titulos_a_vencer_qtd,
        COUNT(*) FILTER (WHERE cr.status = 'P') AS titulos_parciais_qtd,
        SUM(COALESCE(cr.valorrecebido, 0)) AS valor_recebido,
        SUM(COALESCE(cr.saldoreceber, GREATEST(COALESCE(cr.valor, 0) - COALESCE(cr.valorrecebido, 0), 0), 0)) AS saldo_receber,
        SUM(
            CASE
                WHEN cr.datarecebimento IS NULL
                 AND COALESCE(cr.saldoreceber, 0) > 0
                 AND cr.datavencimento < CURRENT_DATE
                THEN COALESCE(cr.saldoreceber, 0)
                ELSE 0
            END
        ) AS saldo_atraso,
        SUM(
            CASE
                WHEN cr.datarecebimento IS NULL
                 AND COALESCE(cr.saldoreceber, 0) > 0
                 AND cr.datavencimento >= CURRENT_DATE
                THEN COALESCE(cr.saldoreceber, 0)
                ELSE 0
            END
        ) AS saldo_a_vencer,
        MIN(cr.datavencimento) AS data_vencimento,
        CASE
            WHEN COUNT(*) = 0 THEN NULL
            WHEN COUNT(*) FILTER (
                WHERE cr.datarecebimento IS NOT NULL
                   OR COALESCE(cr.valorrecebido, 0) >= COALESCE(cr.valor, 0)
                   OR cr.status = 'B'
            ) = COUNT(*) THEN 'RECEBIDO'
            WHEN COUNT(*) FILTER (
                WHERE cr.datarecebimento IS NULL
                  AND COALESCE(cr.saldoreceber, 0) > 0
                  AND cr.datavencimento < CURRENT_DATE
                  AND cr.status = 'A'
            ) > 0 THEN 'EM_ATRASO'
            WHEN COUNT(*) FILTER (
                WHERE cr.datarecebimento IS NULL
                  AND COALESCE(cr.saldoreceber, 0) > 0
                  AND cr.datavencimento >= CURRENT_DATE
                  AND cr.status = 'A'
            ) > 0 THEN 'A_VENCER'
            WHEN COUNT(*) FILTER (WHERE cr.status = 'P') > 0 THEN 'PARCIAL'
            ELSE 'INDEFINIDO'
        END AS status_titulo
    FROM dbo.contareceber cr
    WHERE cr.codordemservico IS NOT NULL
    GROUP BY cr.codordemservico
)
SELECT
    os.codempresa,
    os.codordemservico,
    os.codcliente,
    os.data AS data_os,
    os.data AS data_abertura,
    os.datafaturamento,
    os.datafechamento,
    os.status,
    os.valorservico,
    os.valorproduto,
    os.valortotal AS valor_os,
    os.valortotalfaturado,
    os.placa AS placa_os,
    NULLIF(TRIM(BOTH FROM os.placa), ''::text) AS placa_final,
    os.nomecliente AS nomecliente_os,
    c.nome AS nome_cliente_cadastro,
    c.nomefantasia,
    COALESCE(gc.nome, c.nomefantasia, c.nome, 'SEM_GRUPO') AS grupo,
    COALESCE(gc.nome, c.nomefantasia, c.nome, 'SEM_GRUPO') AS grupo_cliente,
    c.codgrupocliente,
    c.codcategoriacliente,
    c.codconceitocliente,
    c.tipocliente,
    os.informacoescomplementares,
    os.codcontroleveiculo,
    os.codveiculo,
    os.vendaid,
    COALESCE(v.id, os.vendaid) AS numero_venda,
    v.datavenda,
    COALESCE(v.valortotalvenda, v.valortotalservicos + v.valortotalprodutos, 0) AS valor_venda,
    COALESCE(v.valortotalprodutos, 0) AS valor_venda_produtos,
    COALESCE(v.valortotalservicos, 0) AS valor_venda_servicos,
    tp.titulos_qtd,
    tp.titulos_recebidos_qtd,
    tp.titulos_em_atraso_qtd,
    tp.titulos_a_vencer_qtd,
    tp.titulos_parciais_qtd,
    tp.valor_recebido,
    tp.saldo_receber,
    tp.saldo_atraso,
    tp.saldo_a_vencer,
    tp.data_vencimento,
    tp.status_titulo
FROM dbo.ordemservico os
LEFT JOIN dbo.cliente c
    ON c.codcliente = os.codcliente
LEFT JOIN dbo.grupocliente gc
    ON gc.codgrupocliente = c.codgrupocliente
LEFT JOIN venda.venda v
    ON v.id = os.vendaid
LEFT JOIN titulo_por_os tp
    ON tp.codordemservico = os.codordemservico
ORDER BY os.datafaturamento DESC NULLS LAST, os.data DESC, os.codordemservico DESC;
"""

# =========================================================
# FATURAMENTO FISCAL OFICIAL
# =========================================================

QUERY_FATURAMENTO_FISCAL_OFICIAL = """
/*
OBJETIVO:
Extrair faturamento fiscal real a partir das notas emitidas no periodo informado.

FONTES OFICIAIS:
- NFS-e / servico:
  venda.notafiscalservicovenda -> escritafiscal.notafiscalservico
- NF-e / peca:
  venda.notafiscalvenda -> escritafiscal.notafiscal

REGRAS:
- Considera a data real de emissao da nota fiscal
- Separa NFS-e e NF-e em fontes diferentes
- Usa a situacao operacional da OS via dbo.ordemservico -> dbo.tipoordemservico
- Evita duplicidade operacional consolidando a OS por vendaid antes do join fiscal
*/

WITH os_por_venda AS (
    SELECT
        os.vendaid,
        STRING_AGG(DISTINCT UPPER(COALESCE(tos.descricao, 'SEM_CLASSIFICACAO')), ' / ') AS situacao_operacional
    FROM dbo.ordemservico os
    LEFT JOIN dbo.tipoordemservico tos
        ON tos.codtipoordemservico = os.codtipoordemservico
    WHERE os.vendaid IS NOT NULL
    GROUP BY os.vendaid
),
nfse_emitidas AS (
    SELECT
        CAST(nfs.dataemissao AS date) AS data_emissao,
        COALESCE(gc.nome, c.nomefantasia, c.nome, 'SEM_GRUPO') AS grupo_cliente,
        'COM_NFS-E' AS situacao,
        COALESCE(opv.situacao_operacional, 'SEM_CLASSIFICACAO') AS situacao_operacional,
        COALESCE(nfs.valortotalservico, nfs.valortotalnota, 0) AS valor_servico,
        0::numeric AS valor_peca,
        COALESCE(nfs.valortotalservico, nfs.valortotalnota, 0) AS valor_total
    FROM venda.notafiscalservicovenda nsv
    JOIN escritafiscal.notafiscalservico nfs
        ON nfs.id = nsv.notafiscalservicoid
    LEFT JOIN venda.venda v
        ON v.id = nsv.vendaid
    LEFT JOIN dbo.cliente c
        ON c.codcliente = v.codcliente
    LEFT JOIN dbo.grupocliente gc
        ON gc.codgrupocliente = c.codgrupocliente
    LEFT JOIN os_por_venda opv
        ON opv.vendaid = v.id
    WHERE CAST(nfs.dataemissao AS date) BETWEEN %(data_inicio)s AND %(data_fim)s
      AND nfs.situacao = 'Autorizada'
),
nfe_emitidas AS (
    SELECT
        CAST(nf.dataemissao AS date) AS data_emissao,
        COALESCE(gc.nome, c.nomefantasia, c.nome, 'SEM_GRUPO') AS grupo_cliente,
        'COM_NF-E' AS situacao,
        COALESCE(opv.situacao_operacional, 'SEM_CLASSIFICACAO') AS situacao_operacional,
        0::numeric AS valor_servico,
        COALESCE(NULLIF(nf.valorproduto, 0), nf.valortotalnotafiscal, 0) AS valor_peca,
        COALESCE(NULLIF(nf.valorproduto, 0), nf.valortotalnotafiscal, 0) AS valor_total
    FROM venda.notafiscalvenda nfv
    JOIN escritafiscal.notafiscal nf
        ON nf.id = nfv.notafiscalid
    LEFT JOIN venda.venda v
        ON v.id = nfv.vendaid
    LEFT JOIN dbo.cliente c
        ON c.codcliente = v.codcliente
    LEFT JOIN dbo.grupocliente gc
        ON gc.codgrupocliente = c.codgrupocliente
    LEFT JOIN os_por_venda opv
        ON opv.vendaid = v.id
    WHERE CAST(nf.dataemissao AS date) BETWEEN %(data_inicio)s AND %(data_fim)s
      AND nf.situacao = 'AutorizadaSEFAZ'
),
base_fiscal AS (
    SELECT * FROM nfse_emitidas
    UNION ALL
    SELECT * FROM nfe_emitidas
)
SELECT
    data_emissao,
    grupo_cliente,
    situacao,
    situacao_operacional,
    SUM(valor_servico) AS valor_servico,
    SUM(valor_peca) AS valor_peca,
    SUM(valor_total) AS valor_total
FROM base_fiscal
GROUP BY
    data_emissao,
    grupo_cliente,
    situacao,
    situacao_operacional
ORDER BY
    data_emissao,
    grupo_cliente,
    situacao,
    situacao_operacional;
"""

QUERY_BASE_FISCAL_OFICIAL_V16 = """
/*
OBJETIVO:
Base espelho detalhada do RelatórioNotasEmitidasv16.rpt para consumo no dashboard.

FONTES OFICIAIS:
- NFS-e / servico:
  venda.notafiscalservicovenda -> escritafiscal.notafiscalservico
- NF-e / peca:
  venda.notafiscalvenda -> escritafiscal.notafiscal

REGRAS:
- Usa a data real de emissão da nota fiscal
- Preserva o número da venda para cruzamento com a ordem de serviço
- Mantém cliente, grupo, situação e valor total em nível detalhado
*/

WITH os_por_venda AS (
    SELECT
        os.vendaid,
        STRING_AGG(DISTINCT UPPER(COALESCE(tos.descricao, 'SEM_CLASSIFICACAO')), ' / ') AS situacao_operacional
    FROM dbo.ordemservico os
    LEFT JOIN dbo.tipoordemservico tos
        ON tos.codtipoordemservico = os.codtipoordemservico
    WHERE os.vendaid IS NOT NULL
    GROUP BY os.vendaid
),
nfse_emitidas AS (
    SELECT
        COALESCE(v.id, nsv.vendaid) AS numero_venda,
        CAST(nfs.dataemissao AS date) AS data_emissao,
        v.codcliente,
        COALESCE(c.nomefantasia, c.nome, 'SEM_INFORMACAO') AS cliente_nome,
        c.nome AS nome_cliente_cadastro,
        c.nomefantasia,
        COALESCE(gc.nome, c.nomefantasia, c.nome, 'SEM_GRUPO') AS grupo_cliente,
        'COM_NFS-E' AS situacao,
        COALESCE(opv.situacao_operacional, 'SEM_CLASSIFICACAO') AS situacao_operacional,
        'NFS-E' AS origem_fiscal,
        COALESCE(nfs.valortotalservico, nfs.valortotalnota, 0) AS valor_servico,
        0::numeric AS valor_peca,
        COALESCE(nfs.valortotalservico, nfs.valortotalnota, 0) AS valor_total
    FROM venda.notafiscalservicovenda nsv
    JOIN escritafiscal.notafiscalservico nfs
        ON nfs.id = nsv.notafiscalservicoid
    LEFT JOIN venda.venda v
        ON v.id = nsv.vendaid
    LEFT JOIN dbo.cliente c
        ON c.codcliente = v.codcliente
    LEFT JOIN dbo.grupocliente gc
        ON gc.codgrupocliente = c.codgrupocliente
    LEFT JOIN os_por_venda opv
        ON opv.vendaid = v.id
    WHERE CAST(nfs.dataemissao AS date) BETWEEN %(data_inicio)s AND %(data_fim)s
      AND nfs.situacao = 'Autorizada'
),
nfe_emitidas AS (
    SELECT
        COALESCE(v.id, nfv.vendaid) AS numero_venda,
        CAST(nf.dataemissao AS date) AS data_emissao,
        v.codcliente,
        COALESCE(c.nomefantasia, c.nome, 'SEM_INFORMACAO') AS cliente_nome,
        c.nome AS nome_cliente_cadastro,
        c.nomefantasia,
        COALESCE(gc.nome, c.nomefantasia, c.nome, 'SEM_GRUPO') AS grupo_cliente,
        'COM_NF-E' AS situacao,
        COALESCE(opv.situacao_operacional, 'SEM_CLASSIFICACAO') AS situacao_operacional,
        'NF-E' AS origem_fiscal,
        0::numeric AS valor_servico,
        COALESCE(NULLIF(nf.valorproduto, 0), nf.valortotalnotafiscal, 0) AS valor_peca,
        COALESCE(NULLIF(nf.valorproduto, 0), nf.valortotalnotafiscal, 0) AS valor_total
    FROM venda.notafiscalvenda nfv
    JOIN escritafiscal.notafiscal nf
        ON nf.id = nfv.notafiscalid
    LEFT JOIN venda.venda v
        ON v.id = nfv.vendaid
    LEFT JOIN dbo.cliente c
        ON c.codcliente = v.codcliente
    LEFT JOIN dbo.grupocliente gc
        ON gc.codgrupocliente = c.codgrupocliente
    LEFT JOIN os_por_venda opv
        ON opv.vendaid = v.id
    WHERE CAST(nf.dataemissao AS date) BETWEEN %(data_inicio)s AND %(data_fim)s
      AND nf.situacao = 'AutorizadaSEFAZ'
)
SELECT
    numero_venda,
    data_emissao,
    codcliente,
    cliente_nome,
    nome_cliente_cadastro,
    nomefantasia,
    grupo_cliente,
    situacao,
    situacao_operacional,
    origem_fiscal,
    valor_servico,
    valor_peca,
    valor_total
FROM nfse_emitidas
UNION ALL
SELECT
    numero_venda,
    data_emissao,
    codcliente,
    cliente_nome,
    nome_cliente_cadastro,
    nomefantasia,
    grupo_cliente,
    situacao,
    situacao_operacional,
    origem_fiscal,
    valor_servico,
    valor_peca,
    valor_total
FROM nfe_emitidas
ORDER BY
    data_emissao,
    grupo_cliente,
    cliente_nome,
    numero_venda;
"""

# =========================================================
# OS PENDENTES / CONTROLE OPERACIONAL
# =========================================================

QUERY_OS_PENDENTES_FATURAMENTO = """
SELECT
    os.codempresa,
    os.codordemservico,
    os.codcliente,
    os.data AS data_abertura,
    os.datafaturamento,
    os.datafechamento,
    os.status,
    os.placa AS placa_os,
    os.nomecliente,
    os.informacoescomplementares,
    os.valortotalfaturado,
    os.vendaid,
    c.nome AS nome_cliente_cadastro,
    c.nomefantasia,
    c.codgrupocliente,
    gc.nome AS grupo_cliente,
    os.codtipoordemservico,
    tos.descricao AS tipo_ordem_servico
FROM dbo.ordemservico os
LEFT JOIN dbo.cliente c
    ON c.codcliente = os.codcliente
LEFT JOIN dbo.grupocliente gc
    ON gc.codgrupocliente = c.codgrupocliente
LEFT JOIN dbo.tipoordemservico tos
    ON tos.codtipoordemservico = os.codtipoordemservico
WHERE COALESCE(os.status, '') <> 'F'
   OR os.datafaturamento IS NULL
   OR COALESCE(os.valortotalfaturado, 0) <= 0
ORDER BY COALESCE(os.datafaturamento, os.data) DESC, os.codordemservico DESC;
"""

# =========================================================
# CONTAS A RECEBER EM ABERTO
# =========================================================

QUERY_CONTAS_RECEBER_ABERTO_OFICIAL = """
SELECT
    cr.codempresa,
    cr.codcontareceber,
    cr.numerotitulo,
    cr.parcela,
    cr.codtipotitulo,
    cr.prefixo,
    cr.codcliente,
    cr.dataemissao,
    cr.datavencimento,
    cr.valor,
    cr.valorrecebido,
    cr.saldoreceber,
    cr.valordocumento,
    cr.historico,
    cr.status,
    cr.observacao,
    cr.codnatureza,
    cr.origem,
    cr.situacao,
    cr.codordemservico,
    cr.numerodocumento,
    cr.datarecebimento,
    cr.datacancelamento,
    c.nome AS nome_cliente_cadastro,
    c.nomefantasia
FROM dbo.contareceber cr
LEFT JOIN dbo.cliente c
    ON cr.codcliente = c.codcliente
  WHERE cr.status = 'A'
    AND COALESCE(cr.saldoreceber, 0) > 0
    AND cr.datarecebimento IS NULL
    AND cr.datacancelamento IS NULL
    AND cr.datavencimento < CURRENT_DATE
  ORDER BY cr.datavencimento ASC, cr.codcontareceber ASC;
  """

# =========================================================
# VISTA DO DASHBOARD
# =========================================================

QUERY_DEFINICAO_VIEW_DASHBOARD_FATURAMENTO_OS = """
SELECT
    schemaname,
    viewname,
    definition
FROM pg_views
WHERE schemaname NOT IN ('pg_catalog', 'information_schema')
  AND viewname = 'vw_dashboard_faturamento_os';
"""
