import re
import sys
from pathlib import Path
from datetime import datetime

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
SAIDA_DIR = BASE_DIR / 'saida'
SAIDA_DIR.mkdir(parents=True, exist_ok=True)

PLACA_REGEX = re.compile(r"\b([A-Z]{3}[0-9][A-Z0-9][0-9]{2}|[A-Z]{3}-?[0-9]{4})\b", re.IGNORECASE)


def log(msg: str) -> None:
    agora = datetime.now().strftime('%H:%M:%S')
    print(f'[{agora}] {msg}')


def conectar():
    if str(BASE_DIR) not in sys.path:
        sys.path.insert(0, str(BASE_DIR))

    import db  # type: ignore

    if hasattr(db, 'get_engine') and callable(db.get_engine):
        log('Conectando via db.py -> get_engine()...')
        return db.get_engine()

    if hasattr(db, 'conectar') and callable(db.conectar):
        log('Conectando via db.py -> conectar()...')
        return db.conectar()

    raise RuntimeError('db.py não possui get_engine() nem conectar().')


def _is_engine(conexao_ou_engine) -> bool:
    return hasattr(conexao_ou_engine, 'connect') and callable(getattr(conexao_ou_engine, 'connect'))


def carregar_dataframe(conexao_ou_engine, query_sql: str) -> pd.DataFrame:
    if _is_engine(conexao_ou_engine):
        with conexao_ou_engine.connect() as conn:
            return pd.read_sql_query(query_sql, conn)

    cursor = conexao_ou_engine.cursor()
    try:
        cursor.execute(query_sql)
        linhas = cursor.fetchall()
        colunas = [desc[0] for desc in cursor.description]
        return pd.DataFrame(linhas, columns=colunas)
    finally:
        cursor.close()


def fechar_conexao(conexao_ou_engine) -> None:
    if not _is_engine(conexao_ou_engine) and hasattr(conexao_ou_engine, 'close'):
        try:
            conexao_ou_engine.close()
        except Exception:
            pass


def obter_colunas(conexao_ou_engine, schema: str, tabela: str) -> set[str]:
    sql = f"""
    SELECT column_name
    FROM information_schema.columns
    WHERE table_schema = '{schema}'
      AND table_name = '{tabela}'
    """
    df = carregar_dataframe(conexao_ou_engine, sql)
    return {str(x).lower() for x in df['column_name'].tolist()} if not df.empty else set()


def escolher(alias: str, colunas_existentes: set[str], candidatos: list[tuple[str, str]], cast: str | None = None) -> str:
    for coluna, saida in candidatos:
        if coluna.lower() in colunas_existentes:
            expr = f"{alias}.{coluna}"
            if cast:
                expr = f"CAST({expr} AS {cast})"
            return f"{expr} AS {saida}"
    return f"NULL AS {candidatos[0][1]}"


def normalizar_placa(valor):
    if pd.isna(valor):
        return None
    texto = str(valor).upper().strip()
    texto = re.sub(r'[^A-Z0-9-]', '', texto)
    match = PLACA_REGEX.search(texto)
    if not match:
        return None
    placa = match.group(1).replace('-', '')
    return placa if len(placa) == 7 else None


def extrair_placa_texto(valor):
    if pd.isna(valor):
        return None
    match = PLACA_REGEX.search(str(valor).upper())
    return match.group(1).replace('-', '') if match else None


def construir_query(conexao_ou_engine) -> str:
    cols_nsv = obter_colunas(conexao_ou_engine, 'venda', 'notafiscalservicovenda')
    cols_v = obter_colunas(conexao_ou_engine, 'venda', 'venda')
    cols_os = obter_colunas(conexao_ou_engine, 'dbo', 'ordemservico')
    cols_pv = obter_colunas(conexao_ou_engine, 'dbo', 'produtovendido')
    cols_sp = obter_colunas(conexao_ou_engine, 'dbo', 'saidaproduto')
    cols_nsp = obter_colunas(conexao_ou_engine, 'dbo', 'notafiscalsaidaproduto')
    cols_df = obter_colunas(conexao_ou_engine, 'dbo', 'documentofiscal')
    cols_isp = obter_colunas(conexao_ou_engine, 'dbo', 'itemsaidaproduto')

    if 'id' not in cols_v:
        raise RuntimeError("Tabela venda.venda sem coluna 'id'.")
    if 'vendaid' not in cols_pv:
        raise RuntimeError("Tabela dbo.produtovendido sem coluna 'vendaid'.")
    if 'codprodutovendido' not in cols_pv or 'codprodutovendido' not in cols_sp:
        raise RuntimeError("Ligação produto -> saída não encontrada por codprodutovendido.")

    nsv_vendaid = 'nsv.vendaid' if 'vendaid' in cols_nsv else 'NULL'
    nsv_numero = escolher('nsv', cols_nsv, [('numeronota', 'numero_nota_servico'), ('numeronf', 'numero_nota_servico')])
    nsv_data = escolher('nsv', cols_nsv, [('dataemissao', 'data_emissao_nota_servico')])
    nsv_valor = escolher('nsv', cols_nsv, [('valortotalnota', 'valor_nota_servico'), ('valortotal', 'valor_nota_servico')])

    query = f"""
WITH vendas AS (
    SELECT
        v.id AS venda_id,
        v.datavenda,
        v.valortotalvenda,
        v.valortotalprodutos,
        v.valortotalservicos,
        v.informacaocomplementarcontribuinte
    FROM venda.venda v
),
servico AS (
    SELECT
        v.venda_id,
        {nsv_numero},
        {nsv_data},
        {nsv_valor},
        os.codempresa AS codempresa_os,
        os.codordemservico,
        os.placa AS placa_os,
        os.nomecliente AS nomecliente_os,
        os.valortotalfaturado AS valor_faturado_os,
        os.data AS data_abertura_os,
        os.datafaturamento AS data_faturamento_os,
        os.datafechamento AS data_fechamento_os,
        os.status AS status_os,
        os.vendaid AS os_venda_id
    FROM vendas v
    LEFT JOIN venda.notafiscalservicovenda nsv
        ON v.venda_id = {nsv_vendaid}
    LEFT JOIN dbo.ordemservico os
        ON os.vendaid = v.venda_id
),
produto AS (
    SELECT
        v.venda_id,
        pv.codempresa,
        pv.codprodutovendido,
        pv.vendaid,
        pv.datavenda AS produto_data_venda,
        pv.codcliente AS produto_codcliente,
        pv.nomecliente,
        pv.placa AS placa_produto,
        pv.valorbruto AS produto_valorbruto,
        pv.valordesconto AS produto_valordesconto,
        pv.valorliquido AS produto_valorliquido,
        pv.numeronf AS produto_numeronf,
        pv.serienf AS produto_serienf,
        pv.numerodocumentonfe AS produto_numero_nfe,
        pv.dataemissaonfe AS produto_data_nfe,
        pv.chaveacessonfe AS produto_chave_nfe,
        sp.codsaidaproduto,
        sp.codcliente AS saida_codcliente,
        sp.codclientefornecedor AS saida_codclientefornecedor,
        sp.numeronf AS saida_numeronf,
        sp.serienf AS saida_serienf,
        sp.dataemissao AS saida_dataemissao,
        sp.numerodocumentonfe AS saida_numero_nfe,
        sp.serienfe AS saida_serie_nfe,
        sp.dataemissaonfe AS saida_data_nfe,
        sp.chaveacessonfe AS saida_chave_nfe,
        sp.valortotal AS saida_valortotal,
        sp.valordesconto AS saida_valordesconto,
        sp.valoracrescimo AS saida_valoracrescimo,
        sp.cancelada,
        sp.datacancelamento,
        sp.origem AS saida_origem,
        sp.codorigem AS saida_codorigem,
        nsp.notafiscalid,
        df.numerodocumento AS df_numero_documento,
        df.seriedocumento AS df_serie_documento,
        df.dataemissao AS df_dataemissao,
        df.valortotal AS df_valortotal,
        df.valortotalmercadoria,
        df.situacaodocumento,
        df.chavenfe AS df_chave_nfe
    FROM vendas v
    LEFT JOIN dbo.produtovendido pv
        ON v.venda_id = pv.vendaid
    LEFT JOIN dbo.saidaproduto sp
        ON pv.codempresa = sp.codempresa
       AND pv.codprodutovendido = sp.codprodutovendido
    LEFT JOIN dbo.notafiscalsaidaproduto nsp
        ON sp.codempresa = nsp.codempresa
       AND sp.codsaidaproduto = nsp.codsaidaproduto
    LEFT JOIN dbo.documentofiscal df
        ON nsp.notafiscalid = df.notafiscalid
),
itens_produto AS (
    SELECT
        isp.codempresa,
        isp.codsaidaproduto,
        COUNT(*) AS qtd_itens_produto,
        SUM(COALESCE(isp.quantidade, 0)) AS qtd_total_itens,
        SUM(COALESCE(isp.valoritem, 0)) AS soma_valor_itens,
        SUM(COALESCE(isp.valordesconto, 0)) AS soma_desconto_itens,
        SUM(COALESCE(isp.valoracrescimo, 0)) AS soma_acrescimo_itens
    FROM dbo.itemsaidaproduto isp
    GROUP BY isp.codempresa, isp.codsaidaproduto
)
SELECT
    v.venda_id,
    v.datavenda,
    v.valortotalvenda,
    v.valortotalprodutos,
    v.valortotalservicos,
    v.informacaocomplementarcontribuinte,

    s.numero_nota_servico,
    s.data_emissao_nota_servico,
    s.valor_nota_servico,
    s.codempresa_os,
    s.codordemservico,
    s.placa_os,
    s.nomecliente_os,
    s.valor_faturado_os,
    s.data_abertura_os,
    s.data_faturamento_os,
    s.data_fechamento_os,
    s.status_os,

    p.codempresa AS codempresa_produto,
    p.codprodutovendido,
    p.codsaidaproduto,
    p.produto_codcliente,
    p.saida_codcliente,
    p.saida_codclientefornecedor,
    p.nomecliente,
    p.placa_produto,
    p.produto_data_venda,
    p.produto_valorbruto,
    p.produto_valordesconto,
    p.produto_valorliquido,
    p.produto_numeronf,
    p.produto_serienf,
    p.produto_numero_nfe,
    p.produto_data_nfe,
    p.produto_chave_nfe,
    p.saida_numeronf,
    p.saida_serienf,
    p.saida_dataemissao,
    p.saida_numero_nfe,
    p.saida_serie_nfe,
    p.saida_data_nfe,
    p.saida_chave_nfe,
    p.saida_valortotal,
    p.saida_valordesconto,
    p.saida_valoracrescimo,
    p.cancelada,
    p.datacancelamento,
    p.saida_origem,
    p.saida_codorigem,
    p.notafiscalid,
    p.df_numero_documento,
    p.df_serie_documento,
    p.df_dataemissao,
    p.df_valortotal,
    p.valortotalmercadoria,
    p.situacaodocumento,
    p.df_chave_nfe,

    ip.qtd_itens_produto,
    ip.qtd_total_itens,
    ip.soma_valor_itens,
    ip.soma_desconto_itens,
    ip.soma_acrescimo_itens
FROM vendas v
LEFT JOIN servico s
    ON v.venda_id = s.venda_id
LEFT JOIN produto p
    ON v.venda_id = p.venda_id
LEFT JOIN itens_produto ip
    ON p.codempresa = ip.codempresa
   AND p.codsaidaproduto = ip.codsaidaproduto
"""
    return query


def tratar_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df

    for col in [
        'placa_os', 'placa_produto', 'informacaocomplementarcontribuinte',
        'valortotalvenda', 'valortotalprodutos', 'valortotalservicos',
        'valor_nota_servico', 'valor_faturado_os', 'produto_valorbruto',
        'produto_valordesconto', 'produto_valorliquido', 'saida_valortotal',
        'saida_valordesconto', 'saida_valoracrescimo', 'df_valortotal',
        'valortotalmercadoria', 'soma_valor_itens', 'soma_desconto_itens',
        'soma_acrescimo_itens'
    ]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')

    for col in [
        'datavenda', 'data_emissao_nota_servico', 'data_abertura_os',
        'data_faturamento_os', 'data_fechamento_os', 'produto_data_venda',
        'produto_data_nfe', 'saida_dataemissao', 'saida_data_nfe',
        'df_dataemissao', 'datacancelamento'
    ]:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors='coerce')

    if 'placa_os' in df.columns:
        df['placa_os'] = df['placa_os'].apply(normalizar_placa)
    if 'placa_produto' in df.columns:
        df['placa_produto'] = df['placa_produto'].apply(normalizar_placa)

    if 'informacaocomplementarcontribuinte' in df.columns:
        df['placa_texto_venda'] = df['informacaocomplementarcontribuinte'].apply(extrair_placa_texto)
    else:
        df['placa_texto_venda'] = None

    df['placa_final'] = (
        df.get('placa_os')
        .combine_first(df.get('placa_produto'))
        .combine_first(df.get('placa_texto_venda'))
    )

    df['numero_nota_produto_final'] = (
        df.get('saida_numeronf')
        .combine_first(df.get('saida_numero_nfe'))
        .combine_first(df.get('df_numero_documento'))
        .combine_first(df.get('produto_numeronf'))
        .combine_first(df.get('produto_numero_nfe'))
    )

    df['serie_nota_produto_final'] = (
        df.get('saida_serienf')
        .combine_first(df.get('saida_serie_nfe'))
        .combine_first(df.get('df_serie_documento'))
        .combine_first(df.get('produto_serienf'))
    )

    df['data_nota_produto_final'] = (
        df.get('saida_dataemissao')
        .combine_first(df.get('saida_data_nfe'))
        .combine_first(df.get('df_dataemissao'))
        .combine_first(df.get('produto_data_nfe'))
    )

    df['chave_nfe_produto_final'] = (
        df.get('saida_chave_nfe')
        .combine_first(df.get('df_chave_nfe'))
        .combine_first(df.get('produto_chave_nfe'))
    )

    df['valor_total_base_exportada'] = df.get('valortotalvenda')
    df['valor_servico_base_exportada'] = df.get('valor_nota_servico').combine_first(df.get('valor_faturado_os'))
    df['valor_produto_base_exportada'] = df.get('saida_valortotal').combine_first(df.get('produto_valorliquido')).combine_first(df.get('df_valortotal'))

    df['diff_produto_saida_vs_documento'] = df.get('saida_valortotal') - df.get('df_valortotal')
    df['diff_produto_saida_vs_itens'] = df.get('saida_valortotal') - df.get('soma_valor_itens')
    df['diff_produto_venda_vs_saida'] = df.get('produto_valorliquido') - df.get('saida_valortotal')

    colunas_principais = [
        'venda_id', 'datavenda', 'placa_final', 'valortotalvenda',
        'valor_servico_base_exportada', 'valor_produto_base_exportada',
        'numero_nota_servico', 'data_emissao_nota_servico',
        'numero_nota_produto_final', 'serie_nota_produto_final',
        'data_nota_produto_final', 'chave_nfe_produto_final',
        'codordemservico', 'codprodutovendido', 'codsaidaproduto',
        'df_numero_documento', 'df_valortotal', 'soma_valor_itens',
        'diff_produto_saida_vs_documento', 'diff_produto_saida_vs_itens',
        'diff_produto_venda_vs_saida'
    ]
    resto = [c for c in df.columns if c not in colunas_principais]
    return df[colunas_principais + resto]


def main() -> None:
    print('=' * 100)
    print('EXPORTAÇÃO CONSOLIDADA - FATURAMENTO SERVIÇO + PRODUTO')
    print('=' * 100)

    conexao = conectar()
    try:
        log('Lendo metadados das tabelas para montar query compatível...')
        query = construir_query(conexao)
        log('Executando query consolidada...')
        df = carregar_dataframe(conexao, query)
        log(f'Registros retornados: {len(df):,}'.replace(',', '.'))

        log('Tratando base...')
        df = tratar_dataframe(df)

        timestamp = datetime.now().strftime('%d-%m-%Y_%H-%M-%S')
        csv_path = SAIDA_DIR / f'faturamento_notas_consolidado_{timestamp}.csv'
        xlsx_path = SAIDA_DIR / f'faturamento_notas_consolidado_{timestamp}.xlsx'

        log(f'Salvando CSV: {csv_path.name}')
        df.to_csv(csv_path, index=False, sep=';', encoding='utf-8-sig')

        log(f'Salvando XLSX: {xlsx_path.name}')
        with pd.ExcelWriter(xlsx_path, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='faturamento', index=False)

        print('-' * 100)
        print(f'Arquivo CSV : {csv_path}')
        print(f'Arquivo XLSX: {xlsx_path}')
        print('-' * 100)
        print('Concluído com sucesso.')
    finally:
        fechar_conexao(conexao)


if __name__ == '__main__':
    main()
