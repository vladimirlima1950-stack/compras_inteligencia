# compras_330_envio_email.py

# ============================================================
# ENVIO DE E-MAIL DO COMPRAS INTELIGENCIA
# ============================================================

import os
import base64
import requests


def run(
        arquivo_xlsx: str,
        email_destino: str,
        nome: str = "Cliente",
        idioma: str = "PT"
        
):

    print(
        f"Enviando relatório para "
        f"{email_destino}"
    )

    RESEND_API_KEY = os.getenv(
        "RESEND_API_KEY"
    )

    if not RESEND_API_KEY:

        print(
            "ERRO: RESEND_API_KEY "
            "não configurada."
        )

        return False

    if not os.path.exists(
        arquivo_xlsx
    ):

        print(
            f"Arquivo não encontrado: "
            f"{arquivo_xlsx}"
        )

        return False

    with open(
        arquivo_xlsx,
        "rb"
    ) as f:

        arquivo_bytes = f.read()

    arquivo_base64 = (
        base64
        .b64encode(
            arquivo_bytes
        )
        .decode("utf-8")
    )

    primeiro_nome = (
        nome.split()[0]
        if nome
        else "Cliente"
    )

    if idioma.upper() == "EN":

        saudacao = f"Hi, {primeiro_nome}!"

        introducao = (
            "Your Purchasing Intelligence report "
            "is ready and attached for your review."
        )

        assunto = (
            "Purchasing Intelligence - "
            "Report Available"
        )

        planilha = (
            "The workbook brings together the key metrics, "
            "cost trends, and potential opportunities "
            "identified over the evaluated period."
        )

        conteudo_relatorio = (
            "The report includes:"
        )

        historico = (
            "The Historical Evolution worksheet presents the chronological "
            "purchasing history by item, allowing analysis of supplier evolution, "
            "unit cost evolution, purchased quantities and total amounts "
            "throughout the evaluated period."
        )

        nota_metodologia = (
            "<strong>Methodology note:</strong> opportunities compare the most "
            "recent unit cost against the lowest historical cost recorded for the "
            "same SKU over the evaluated period (regardless of supplier), acting "
            "as a single triage list before renegotiation, quoting, or master-data checks."
        )

        texto_anomalia = (
            "Please keep in mind that opportunities flagged "
            "as ANOMALY may stem from:"
        )

        aba_1 = "Executive Summary"
        aba_2 = "Monthly Purchases"
        aba_3 = "Top Suppliers"
        aba_4 = "ABC Suppliers"
        aba_5 = "Top Products"
        aba_6 = "Product Database"
        aba_7 = "ABC Products"
        aba_8 = "Top Opportunities"
        aba_9 = "Savings Opportunities"
        aba_10 = "Price Variation"
        aba_11 = "Historical Evolution"

        recomendacao = (
            "We recommend evaluating each opportunity "
            "before making negotiation decisions."
        )

        encerramento = "Best regards,"

        anomalia_1 = "Differences in unit of measure"
        anomalia_2 = "Packaging differences"
        anomalia_3 = "Specific commercial conditions"
        anomalia_4 = "Promotional purchases"
        anomalia_5 = "Potential master data inconsistencies"

    else:

        saudacao = f"Olá, {primeiro_nome}!"

        introducao = (
            "O relatório do módulo "
            "Compras Inteligência foi processado "
            "com sucesso e já está disponível para análise."
        )

        assunto = (
            "Compras Inteligência - "
            "Relatório Disponível"
        )

        planilha = (
            "A planilha Excel segue anexada contendo "
            "os principais indicadores, análises e oportunidades "
            "identificadas no período avaliado."
        )

        conteudo_relatorio = (
            "O relatório contém:"
        )

        historico = (
            "A aba Evolução Histórica apresenta o histórico cronológico das "
            "compras por item, permitindo analisar a evolução dos fornecedores, "
            "dos custos unitários, das quantidades adquiridas e dos valores totais "
            "comprados ao longo do período avaliado."
        )

        nota_metodologia = (
            "<strong>Metodologia de referência:</strong> as oportunidades comparam "
            "o último custo pago com o menor custo histórico registrado para o mesmo "
            "código de item no período avaliado (independentemente do fornecedor), "
            "servindo como lista única de triagem antes de renegociar, cotar ou "
            "validar cadastros."
        )

        texto_anomalia = (
            "Algumas oportunidades classificadas "
            "como ANOMALIA podem decorrer de:"
        )

        aba_1 = "Resumo Executivo"
        aba_2 = "Compras Mensais"
        aba_3 = "Top Fornecedores"
        aba_4 = "ABC Fornecedores"
        aba_5 = "Top Produtos"
        aba_6 = "Base Produtos"
        aba_7 = "ABC Produtos"
        aba_8 = "Top Oportunidades"
        aba_9 = "Oportunidades de Economia"
        aba_10 = "Variação de Preços"
        aba_11 = "Evolução Histórica"

        recomendacao = (
            "Recomendamos avaliar cada oportunidade "
            "antes de tomar decisões de negociação."
        )

        encerramento = "Atenciosamente,"

        anomalia_1 = "Diferenças de unidade de medida"
        anomalia_2 = "Diferenças de embalagem"
        anomalia_3 = "Condições comerciais específicas"
        anomalia_4 = "Compras promocionais"
        anomalia_5 = "Possíveis inconsistências cadastrais"

    payload = {

        "from":
        "MUPE Consultoria "
        "<noreply@mupeconsult.com>",

        "to":
        email_destino,

        "subject":
        assunto,

        "html": f"""

        <p style='font-family:Arial;
                  font-size:15px;
                  color:#333;'>

            {saudacao}

        </p>

        <p style='font-family:Arial;
                  font-size:15px;
                  color:#333;'>

            {introducao}

        </p>

        <p style='font-family:Arial;
                  font-size:15px;
                  color:#333;'>

            {planilha}

        </p>

        <p style='font-family:Arial;
                  font-size:15px;
                  color:#333;'>

            {conteudo_relatorio}

        </p>

        <ul style='font-family:Arial;
                   font-size:15px;
                   color:#333;'>

            <li>{aba_1}</li>
            <li>{aba_2}</li>
            <li>{aba_3}</li>
            <li>{aba_4}</li>
            <li>{aba_5}</li>
            <li>{aba_6}</li>
            <li>{aba_7}</li>
            <li>{aba_8}</li>
            <li>{aba_9}</li>
            <li>{aba_10}</li>
            <li>{aba_11}</li>

        </ul>

        <p style='font-family:Arial;
                  font-size:15px;
                  color:#333;'>

            {historico}

        </p>

        <p style='font-family:Arial;
                  font-size:15px;
                  color:#333;
                  background-color:#f4f6f9;
                  padding:10px 12px;
                  border-left:4px solid #1F4E78;'>

            {nota_metodologia}

        </p>

        <p style='font-family:Arial;
                  font-size:15px;
                  color:#333;'>

            {texto_anomalia}

        </p>

        <ul style='font-family:Arial;
                   font-size:15px;
                   color:#333;'>

            <li>{anomalia_1}</li>
            <li>{anomalia_2}</li>
            <li>{anomalia_3}</li>
            <li>{anomalia_4}</li>
            <li>{anomalia_5}</li>

        </ul>

        <p style='font-family:Arial;
                  font-size:15px;
                  color:#333;'>

            {recomendacao}

        </p>

        <p style='font-family:Arial;
                  font-size:15px;
                  color:#333;'>

            {encerramento}

        </p>

        <p style='font-family:Arial;
                  font-size:15px;
                  color:#333;'>

            MUPE Consultoria<br>

            Vladimir de Lima<br>

            WhatsApp
            55 (19) 99783-5054

        </p>

        """,

        "attachments": [

            {

                "filename":
                os.path.basename(
                    arquivo_xlsx
                ),

                "content":
                arquivo_base64,

                "type":
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

            }

        ]

    }

    response = requests.post(

        "https://api.resend.com/emails",

        headers={

            "Authorization":
            f"Bearer {RESEND_API_KEY}",

            "Content-Type":
            "application/json"

        },

        json=payload

    )

    if 200 <= response.status_code < 300:

        print(
            "E-mail enviado "
            "com sucesso."
        )

        return True

    else:

        print(
            f"Erro ao enviar e-mail: "
            f"{response.text}"
        )

        return False