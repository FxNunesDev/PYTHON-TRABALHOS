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
