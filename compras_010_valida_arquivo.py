# compras_010_valida_arquivo

from pathlib import Path
import glob
import os
import re

import duckdb
import pandas as pd
import requests


UPLOAD_DIR = "uploads"


# =====================================================
# NORMALIZACAO DE CODIGOS (PRODUTO / FORNECEDOR)
# =====================================================

def normalizar_codigo(valor):
    if pd.isna(valor):
        return ""

    # Se vier do Excel como float exato (ex: 12345.0), remove o .0
    if isinstance(valor, float) and valor.is_integer():
        return str(int(valor)).strip()

    texto = str(valor).strip()

    # Trata strings como "12345.0" vindas de leitura mista
    if re.fullmatch(r"\d+\.0+", texto):
        return texto.split(".")[0]

    return texto


# =====================================================
# CONVERSAO NUMERICA
# SUPORTA BR E EUA
# =====================================================

def converter_numero(valor):
    if pd.isna(valor):
        return None

    if isinstance(valor, (int, float)):
        return float(valor)

    valor = str(valor).strip()

    if valor == "":
        return None

    try:
        # Ex:
        # BR  -> 1.234,56
        # EUA -> 1,234.56
        if "," in valor and "." in valor:
            if valor.rfind(",") > valor.rfind("."):
                # formato brasileiro
                valor = valor.replace(".", "").replace(",", ".")
            else:
                # formato americano
                valor = valor.replace(",", "")
        elif "," in valor:
            # assume decimal brasileiro
            valor = valor.replace(".", "").replace(",", ".")

        return float(valor)

    except Exception:
        return None


# =====================================================
# CONVERSAO DE DATAS
# SUPORTA:
# - Datas nativas Excel / Timestamp / datetime
# - YYYY-MM-DD / YYYY/MM/DD
# - DD/MM/AAAA / DD-MM-AAAA (PT)
# - MM/DD/AAAA / MM-DD-AAAA (EN)
# =====================================================

def converter_data(coluna, idioma="PT"):
    en = idioma.upper() == "EN"

    def parse_celula(valor):
        if pd.isna(valor):
            return pd.NaT

        # 1. Ja e data/timestamp (muito comum em XLSX/XLS)
        if isinstance(valor, (pd.Timestamp,)):
            ts = valor
            if ts.tzinfo is not None:
                ts = ts.tz_localize(None)
            return ts.normalize()

        if hasattr(valor, "year") and hasattr(valor, "month") and hasattr(valor, "day"):
            ts = pd.to_datetime(valor, errors="coerce")
            if pd.isna(ts):
                return pd.NaT
            if getattr(ts, "tzinfo", None) is not None:
                ts = ts.tz_localize(None)
            return ts.normalize()

        texto = str(valor).strip()
        if not texto:
            return pd.NaT

        # 2. Tenta ISO primeiro (sem ambiguidade)
        for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M:%S"):
            try:
                return pd.to_datetime(texto, format=fmt).normalize()
            except Exception:
                pass

        # 3. Tenta formato explicito do idioma
        formatos_idioma = (
            ("%m/%d/%Y", "%m-%d-%Y", "%m/%d/%y", "%m-%d-%y")
            if en
            else ("%d/%m/%Y", "%d-%m-%Y", "%d/%m/%y", "%d-%m-%y")
        )
        for fmt in formatos_idioma:
            try:
                return pd.to_datetime(texto, format=fmt).normalize()
            except Exception:
                pass

        # 4. Fallback generico respeitando idioma
        ts = pd.to_datetime(
            texto,
            dayfirst=not en,
            errors="coerce"
        )
        if pd.isna(ts):
            return pd.NaT

        if getattr(ts, "tzinfo", None) is not None:
            ts = ts.tz_localize(None)

        return ts.normalize()

    return coluna.apply(parse_celula)


# =====================================================
# LEITURA DE ARQUIVOS
# CSV / XLS / XLSX
# =====================================================

def carregar_arquivo(caminho):
    extensao = Path(caminho).suffix.lower()

    if extensao == ".csv":
        ultimo_erro = None
        for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
            try:
                return pd.read_csv(
                    caminho,
                    sep=None,
                    engine="python",
                    encoding=encoding,
                    dtype=str
                )
            except Exception as e:
                ultimo_erro = e

        # Fallback explicito para separadores comuns
        for encoding in ("utf-8-sig", "cp1252", "latin-1"):
            for sep in (";", ","):
                try:
                    return pd.read_csv(
                        caminho,
                        sep=sep,
                        encoding=encoding,
                        dtype=str
                    )
                except Exception as e:
                    ultimo_erro = e

        raise Exception(f"Não foi possível ler o CSV: {ultimo_erro}")

    elif extensao == ".xlsx":
        return pd.read_excel(
            caminho,
            engine="openpyxl"
        )

    elif extensao == ".xls":
        return pd.read_excel(
            caminho,
            engine="xlrd"
        )

    else:
        raise Exception(
            f"Formato não suportado: {extensao}"
        )


# =====================================================
# LOCALIZA ULTIMO ARQUIVO
# =====================================================

def obter_ultimo_arquivo():
    arquivos = []
    arquivos.extend(glob.glob(f"{UPLOAD_DIR}/*.csv"))
    arquivos.extend(glob.glob(f"{UPLOAD_DIR}/*.xls"))
    arquivos.extend(glob.glob(f"{UPLOAD_DIR}/*.xlsx"))

    if not arquivos:
        return None

    return max(
        arquivos,
        key=lambda x: Path(x).stat().st_mtime
    )


# =====================================================
# PROCESSAMENTO
# =====================================================

def processar_compras(
    email_cliente,
    nome_cliente,
    idioma="PT"
):
    if not email_cliente:
        return {
            "status": "erro",
            "mensagem": "Email do cliente não informado."
        }

    if not nome_cliente:
        return {
            "status": "erro",
            "mensagem": "Nome do cliente não informado."
        }

    caminho = obter_ultimo_arquivo()

    if not caminho:
        return {
            "status": "erro",
            "mensagem": (
                "Nenhum arquivo encontrado "
                "na pasta uploads."
            )
        }

    try:
        nome_arquivo = Path(caminho).name
        df = carregar_arquivo(caminho)

        # --------------------------------
        # valida número mínimo de colunas
        # --------------------------------
        if len(df.columns) < 5:
            return retornar_erro(
                nome_cliente,
                email_cliente,
                nome_arquivo,
                "Arquivo possui menos de 5 colunas.",
                0,
                []
            )

        # --------------------------------
        # cabeçalhos obrigatórios
        # --------------------------------
        cabecalhos = [str(c).strip() for c in df.columns]

        if any(not str(c).strip() for c in cabecalhos):
            return retornar_erro(
                nome_cliente,
                email_cliente,
                nome_arquivo,
                "Existem colunas sem nome no cabeçalho.",
                0,
                []
            )

        # --------------------------------
        # usa apenas as 5 primeiras colunas
        # --------------------------------
        df = df.iloc[:, :5].copy()
        cabecalhos_origem = list(df.columns)

        # --------------------------------
        # nomes internos padronizados
        # --------------------------------
        df.columns = [
            "codigo_produto",
            "codigo_fornecedor",
            "data_nf",
            "quantidade",
            "custo_unitario"
        ]

        # --------------------------------
        # normalização de códigos
        # --------------------------------
        df["codigo_produto"] = df["codigo_produto"].apply(normalizar_codigo)
        df["codigo_fornecedor"] = df["codigo_fornecedor"].apply(normalizar_codigo)

        # --------------------------------
        # conversão data
        # --------------------------------
        df["data_nf"] = converter_data(df["data_nf"], idioma)

        # --------------------------------
        # conversão quantidade
        # --------------------------------
        df["quantidade"] = df["quantidade"].apply(converter_numero)

        # --------------------------------
        # conversão custo unitário
        # --------------------------------
        df["custo_unitario"] = df["custo_unitario"].apply(converter_numero)

        # --------------------------------
        # validação de datas
        # --------------------------------
        linhas_data_invalida = df[df["data_nf"].isna()].index.tolist()

        if linhas_data_invalida:
            linhas_excel = [x + 2 for x in linhas_data_invalida]
            mensagem = (
                "Foram encontradas datas inválidas.\n"
                f"Linhas: {linhas_excel}"
            )
            return retornar_erro(
                nome_cliente,
                email_cliente,
                nome_arquivo,
                mensagem,
                len(linhas_excel),
                linhas_excel
            )

        # --------------------------------
        # validação de quantidade inválida
        # --------------------------------
        linhas_quantidade_invalida = df[df["quantidade"].isna()].index.tolist()

        if linhas_quantidade_invalida:
            linhas_excel = [x + 2 for x in linhas_quantidade_invalida]
            mensagem = (
                "Foram encontradas quantidades inválidas.\n"
                f"Linhas: {linhas_excel}"
            )
            return retornar_erro(
                nome_cliente,
                email_cliente,
                nome_arquivo,
                mensagem,
                len(linhas_excel),
                linhas_excel
            )

        # --------------------------------
        # validação de custo inválido
        # --------------------------------
        linhas_custo_invalido = df[df["custo_unitario"].isna()].index.tolist()

        if linhas_custo_invalido:
            linhas_excel = [x + 2 for x in linhas_custo_invalido]
            mensagem = (
                "Foram encontrados custos inválidos.\n"
                f"Linhas: {linhas_excel}"
            )
            return retornar_erro(
                nome_cliente,
                email_cliente,
                nome_arquivo,
                mensagem,
                len(linhas_excel),
                linhas_excel
            )

        # --------------------------------
        # quantidade <= 0
        # --------------------------------
        linhas_quantidade_zero = df[df["quantidade"] <= 0].index.tolist()

        if linhas_quantidade_zero:
            linhas_excel = [x + 2 for x in linhas_quantidade_zero]
            mensagem = (
                "Existem quantidades menores ou iguais a zero.\n"
                f"Linhas: {linhas_excel}"
            )
            return retornar_erro(
                nome_cliente,
                email_cliente,
                nome_arquivo,
                mensagem,
                len(linhas_excel),
                linhas_excel
            )

        # --------------------------------
        # custo <= 0
        # --------------------------------
        linhas_custo_zero = df[df["custo_unitario"] <= 0].index.tolist()

        if linhas_custo_zero:
            linhas_excel = [x + 2 for x in linhas_custo_zero]
            mensagem = (
                "Existem custos unitários menores ou iguais a zero.\n"
                f"Linhas: {linhas_excel}"
            )
            return retornar_erro(
                nome_cliente,
                email_cliente,
                nome_arquivo,
                mensagem,
                len(linhas_excel),
                linhas_excel
            )

        # --------------------------------
        # CRIAÇÃO DA TABELA TB_COMPRAS_VALIDADA
        # --------------------------------
        caminho_banco = "compras_inteligencia.duckdb"

        with duckdb.connect(caminho_banco, read_only=False) as con:
            con.execute("DROP TABLE IF EXISTS tb_compras_validada")
            con.register("df_compras_validada", df)
            con.execute("""
                CREATE TABLE tb_compras_validada AS
                SELECT
                    codigo_produto,
                    codigo_fornecedor,
                    CAST(data_nf AS DATE) AS data_nf,
                    CAST(quantidade AS DOUBLE) AS quantidade,
                    CAST(custo_unitario AS DOUBLE) AS custo_unitario
                FROM df_compras_validada
            """)

            total = con.execute("""
                SELECT COUNT(*)
                FROM tb_compras_validada
            """).fetchone()[0]

            print(f"tb_compras_validada criada com {total} registros.")

        # --------------------------------
        # PROCESSAMENTO VALIDADO
        # --------------------------------
        return {
            "status": "ok",
            "mensagem": "Arquivo validado com sucesso.",
            "sistema": "compras_inteligencia",
            "arquivo": nome_arquivo,
            "linhas": int(len(df)),
            "colunas": int(len(df.columns)),
            "cabecalhos_origem": cabecalhos_origem,
            "nomes_colunas": [
                "codigo_produto",
                "codigo_fornecedor",
                "data_nf",
                "quantidade",
                "custo_unitario"
            ]
        }

    except Exception as e:
        return {
            "status": "erro",
            "mensagem": str(e)
        }


def enviar_email_erro(
    nome_cliente,
    email_destino,
    nome_arquivo,
    mensagem_erro
):
    api_key = os.getenv("RESEND_API_KEY")

    if not api_key:
        print("RESEND_API_KEY não encontrada.")
        return

    html_body = f"""
    <h2>Processamento interrompido</h2>

    <p>Olá, {nome_cliente}.</p>

    <p>
    O arquivo <b>{nome_arquivo}</b> não pôde ser processado pelo sistema
    Compras Inteligência.
    </p>

    <p>
    Motivo:
    </p>

    <pre>
{mensagem_erro}
    </pre>

    <p>
    Arquivo analisado:
    <b>{nome_arquivo}</b>
    </p>

    <p>
    Corrija os dados da planilha e realize um novo envio.
    </p>

    <p>
    Atenciosamente<br>
    MUPE Consultoria
    </p>
    """

    payload = {
        "from": "MUPE Consultoria <vladimir.lima@mupeconsult.com>",
        "to": [email_destino],
        "subject": "Erro no processamento do Compras Inteligência",
        "html": html_body
    }

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    try:
        r = requests.post(
            "https://api.resend.com/emails",
            json=payload,
            headers=headers,
            timeout=30
        )

        print("RESEND STATUS:", r.status_code)
        print("RESEND RESPOSTA:", r.text)

        r.raise_for_status()
        print("EMAIL ENVIADO COM SUCESSO.")

    except Exception as e:
        print("ERRO NO ENVIO DO EMAIL:", str(e))


def retornar_erro(
    nome_cliente,
    email_cliente,
    nome_arquivo,
    mensagem,
    quantidade,
    linhas
):
    if email_cliente:
        enviar_email_erro(
            nome_cliente=nome_cliente or "Cliente",
            email_destino=email_cliente,
            nome_arquivo=nome_arquivo,
            mensagem_erro=mensagem
        )

    return {
        "status": "erro",
        "mensagem": mensagem,
        "quantidade_erros": quantidade,
        "linhas": linhas
    }