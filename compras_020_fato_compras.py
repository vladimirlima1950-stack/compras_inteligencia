# compras_020_fato_compras

# compras_020_fato_compras.py

# ============================================================
# CRIAÇÃO DA TABELA TB_FATO_COMPRAS
# ============================================================

import duckdb


def run(caminho_banco):
    with duckdb.connect(caminho_banco, read_only=False) as con:
        con.execute("DROP TABLE IF EXISTS tb_fato_compras")

        con.execute("""
            CREATE TABLE tb_fato_compras AS
            WITH base AS (
                SELECT
                    TRIM(CAST(codigo_produto AS VARCHAR)) AS codigo_produto,
                    TRIM(CAST(codigo_fornecedor AS VARCHAR)) AS codigo_fornecedor,
                    CAST(data_nf AS DATE) AS data_nf,
                    CAST(quantidade AS DOUBLE) AS quantidade,
                    CAST(custo_unitario AS DOUBLE) AS custo_unitario
                FROM tb_compras_validada
                WHERE data_nf IS NOT NULL
                  AND quantidade > 0
                  AND custo_unitario > 0
            )
            SELECT
                codigo_produto,
                codigo_fornecedor,
                data_nf,
                quantidade,
                custo_unitario,
                quantidade * custo_unitario AS valor_total,
                EXTRACT(YEAR FROM data_nf)::INTEGER AS ano,
                EXTRACT(MONTH FROM data_nf)::INTEGER AS mes,
                STRFTIME(data_nf, '%Y-%m') AS ano_mes
            FROM base
            WHERE codigo_produto <> ''
              AND codigo_fornecedor <> ''
        """)

        total = con.execute("""
            SELECT COUNT(*)
            FROM tb_fato_compras
        """).fetchone()[0]

        periodo = con.execute("""
            SELECT
                MIN(data_nf),
                MAX(data_nf)
            FROM tb_fato_compras
        """).fetchone()

        print(
            f"Período encontrado: "
            f"{periodo[0]} até {periodo[1]}"
        )

        amostra = con.execute("""
            SELECT
                codigo_produto,
                quantidade,
                custo_unitario,
                valor_total,
                ano_mes
            FROM tb_fato_compras
            LIMIT 5
        """).fetchall()

        print(amostra)

        print(
            f"tb_fato_compras criada com "
            f"{total} registros."
        )