# compras_180_resumo_saving.py

# ============================================================
# CRIAÇÃO DA TABELA TB_RESUMO_SAVING
# ============================================================

import duckdb


def run(caminho_banco):

    con = duckdb.connect(
        caminho_banco,
        read_only=False
    )

    con.execute("""
        DROP TABLE IF EXISTS
        tb_resumo_saving
    """)

    con.execute("""

        CREATE TABLE tb_resumo_saving AS

        SELECT

            COUNT(*)
                AS oportunidades_totais,

            COUNT(
                CASE
                    WHEN status = 'NORMAL'
                    THEN 1
                END
            ) AS qtd_normal,

            COUNT(
                CASE
                    WHEN status = 'ATENCAO'
                    THEN 1
                END
            ) AS qtd_atencao,

            COUNT(
                CASE
                    WHEN status = 'ANOMALIA'
                    THEN 1
                END
            ) AS qtd_anomalia,

            ROUND(
                COALESCE(SUM(saving_absoluto), 0),
                2
            ) AS saving_total,

            ROUND(
                COALESCE(AVG(saving_absoluto), 0),
                2
            ) AS saving_medio,

            COALESCE(
                MAX(saving_absoluto),
                0
            ) AS maior_saving,

            COALESCE(
                MAX(
                    CASE
                        WHEN status = 'NORMAL'
                        THEN saving_absoluto
                    END
                ),
                0
            ) AS maior_saving_normal,

            COALESCE(
                MAX(
                    CASE
                        WHEN status = 'ATENCAO'
                        THEN saving_absoluto
                    END
                ),
                0
            ) AS maior_saving_atencao,

            COALESCE(
                MAX(
                    CASE
                        WHEN status = 'ANOMALIA'
                        THEN saving_absoluto
                    END
                ),
                0
            ) AS maior_saving_anomalia

        FROM tb_saving_potencial

    """)

    resumo = con.execute("""

        SELECT *

        FROM tb_resumo_saving

    """).fetchone()

    print(
        "\n======== RESUMO DE SAVING ========\n"
    )

    print(
        f"Oportunidades Totais: "
        f"{resumo[0]}"
    )

    print(
        f"NORMAL: "
        f"{resumo[1]}"
    )

    print(
        f"ATENCAO: "
        f"{resumo[2]}"
    )

    print(
        f"ANOMALIA: "
        f"{resumo[3]}"
    )

    print(
        f"Saving Total: "
        f"{resumo[4]:,.2f}"
    )

    print(
        f"Saving Médio: "
        f"{resumo[5]:,.2f}"
    )

    print(
        f"Maior Saving: "
        f"{resumo[6]:,.2f}"
    )

    print(
        f"Maior Saving NORMAL: "
        f"{resumo[7]:,.2f}"
    )

    print(
        f"Maior Saving ATENCAO: "
        f"{resumo[8]:,.2f}"
    )

    print(
        f"Maior Saving ANOMALIA: "
        f"{resumo[9]:,.2f}"
    )

    con.close()