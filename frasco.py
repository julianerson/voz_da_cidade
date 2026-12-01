import os
import math
from datetime import datetime
from pathlib import Path

from flask import Flask, render_template, jsonify, request
from dotenv import load_dotenv
from supabase import create_client
from docx import Document


# ==================================================
# 1. CONFIGURAÇÃO
# ==================================================

BASE_DIR = Path(__file__).resolve().parent

ARQUIVO_ENV = BASE_DIR / ".env"

if not ARQUIVO_ENV.exists():
    raise FileNotFoundError(
        f"Arquivo .env não encontrado em: {ARQUIVO_ENV}"
    )

load_dotenv(ARQUIVO_ENV, override=True)

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_PUBLISHABLE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    raise RuntimeError(
        "Configuração do Supabase ausente. "
        "Confira SUPABASE_URL e SUPABASE_PUBLISHABLE_KEY no .env."
    )

if not SUPABASE_KEY.startswith("sb_publishable_"):
    raise RuntimeError(
        "A chave configurada não parece ser uma chave Publishable."
    )

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

app = Flask(
    __name__,
    template_folder=str(BASE_DIR),
    static_folder=str(BASE_DIR / "src"),
    static_url_path="/src"
)


# ==================================================
# 2. RELATÓRIO MENSAL
# ==================================================

def verificar_e_gerar_relatorio_mensal():
    hoje = datetime.now()

    if hoje.day != 30:
        return

    nome_arquivo = (
        BASE_DIR /
        f"relatorio_reclamacoes_{hoje.strftime('%m_%Y')}.docx"
    )

    if nome_arquivo.exists():
        return

    try:
        resposta = (
            supabase.table("ocorrencias_mapa")
            .select(
                "id, descricao, latitude, longitude, "
                "precisao_metros, nivel_urgencia, "
                "status, created_at, categoria"
            )
            .order("created_at", desc=True)
            .execute()
        )

        ocorrencias = resposta.data or []

        doc = Document()

        doc.add_heading(
            f"Relatório de Ocorrências - {hoje.strftime('%m/%Y')}",
            level=1
        )

        doc.add_paragraph(
            f"Relatório gerado em "
            f"{hoje.strftime('%d/%m/%Y às %H:%M:%S')}."
        )

        doc.add_paragraph(
            "Este relatório contém somente ocorrências disponíveis "
            "na visualização pública do sistema."
        )

        doc.add_paragraph(
            f"Total de ocorrências públicas: {len(ocorrencias)}"
        )

        if ocorrencias:
            for item in ocorrencias:

                doc.add_heading(
                    f"Ocorrência {item.get('id', '')}",
                    level=2
                )

                doc.add_paragraph(
                    f"Categoria: {item.get('categoria') or 'Não informada'}"
                )

                doc.add_paragraph(
                    f"Descrição: {item.get('descricao') or 'Não informada'}"
                )

                doc.add_paragraph(
                    f"Urgência: {item.get('nivel_urgencia') or 'Não informada'}"
                )

                doc.add_paragraph(
                    f"Status: {item.get('status') or 'Não informado'}"
                )

                doc.add_paragraph(
                    f"Localização: {item.get('latitude')}, "
                    f"{item.get('longitude')}"
                )

                doc.add_paragraph(
                    f"Precisão GPS: "
                    f"{item.get('precisao_metros') or 'Não informada'}"
                )

                doc.add_paragraph(
                    f"Data: {item.get('created_at') or 'Não informada'}"
                )

        else:
            doc.add_paragraph(
                "Nenhuma ocorrência pública encontrada."
            )

        doc.save(nome_arquivo)

        print(f"[INFO] Relatório gerado: {nome_arquivo}")

    except Exception as erro:
        print(f"[ERRO] Relatório mensal: {repr(erro)}")


# ==================================================
# 3. PÁGINAS
# ==================================================

@app.route("/")
def hello():
    return render_template("index.html")


@app.route("/reclame_aqui.html")
def reclame_aqui():
    return render_template("reclame_aqui.html")


# ==================================================
# 4. CADASTRAR OCORRÊNCIA
# ==================================================

@app.route("/api/reclamacao", methods=["POST"])
def receber_reclamacao():

    dados = request.get_json(silent=True)

    if not isinstance(dados, dict):
        return jsonify({
            "status": "erro",
            "mensagem": "Envie os dados da ocorrência em formato JSON."
        }), 400

    nome = str(dados.get("nome") or "").strip()
    email = str(dados.get("email") or "").strip()

    descricao = str(
        dados.get("descricao") or dados.get("reclamacao") or ""
    ).strip()

    if not nome or not email or not descricao:
        return jsonify({
            "status": "erro",
            "mensagem": "Nome, e-mail e descrição são obrigatórios."
        }), 400

    if len(nome) > 120:
        return jsonify({
            "status": "erro",
            "mensagem": "O nome deve ter no máximo 120 caracteres."
        }), 400

    if len(email) < 5 or len(email) > 254 or "@" not in email:
        return jsonify({
            "status": "erro",
            "mensagem": "Informe um e-mail válido."
        }), 400

    if len(descricao) < 10 or len(descricao) > 5000:
        return jsonify({
            "status": "erro",
            "mensagem": "A descrição deve ter entre 10 e 5000 caracteres."
        }), 400

    # ----------------------------------------------
    # VALIDAÇÃO NUMÉRICA
    # ----------------------------------------------

    try:
        latitude = float(dados.get("latitude"))
        longitude = float(dados.get("longitude"))

        precisao_original = dados.get("precisao_metros")

        precisao = (
            float(precisao_original)
            if precisao_original is not None
            else None
        )

        categoria_original = dados.get("categoria_id")
        urgencia_original = dados.get("nivel_urgencia")

        if isinstance(categoria_original, bool):
            raise ValueError("Categoria inválida.")

        if isinstance(urgencia_original, bool):
            raise ValueError("Urgência inválida.")

        categoria_id = int(categoria_original)
        nivel_urgencia = int(urgencia_original)

        if str(categoria_original).strip() != str(categoria_id):
            raise ValueError("Categoria inválida.")

        if str(urgencia_original).strip() != str(nivel_urgencia):
            raise ValueError("Urgência inválida.")

        if not math.isfinite(latitude) or not -90 <= latitude <= 90:
            raise ValueError("Latitude inválida.")

        if not math.isfinite(longitude) or not -180 <= longitude <= 180:
            raise ValueError("Longitude inválida.")

        if precisao is not None:
            if not math.isfinite(precisao) or not 0 <= precisao <= 100000:
                raise ValueError("Precisão inválida.")

        if not 1 <= categoria_id <= 32767:
            raise ValueError("Categoria inválida.")

        if not 1 <= nivel_urgencia <= 5:
            raise ValueError("Urgência deve ficar entre 1 e 5.")

    except (ValueError, TypeError, OverflowError):
        return jsonify({
            "status": "erro",
            "mensagem": "Os dados numéricos da ocorrência são inválidos."
        }), 400

    # ----------------------------------------------
    # ENVIO AO SUPABASE
    # ----------------------------------------------

    try:
        resposta = supabase.rpc(
            "registrar_ocorrencia",
            {
                "p_nome": nome,
                "p_email": email,
                "p_descricao": descricao,
                "p_latitude": latitude,
                "p_longitude": longitude,
                "p_precisao_metros": precisao,
                "p_categoria_id": categoria_id,
                "p_nivel_urgencia": nivel_urgencia
            }
        ).execute()

        print("[INFO] Ocorrência registrada no Supabase.")

        return jsonify({
            "status": "sucesso",
            "mensagem": "Ocorrência registrada com sucesso!",
            "dados": resposta.data
        }), 201

    except Exception as erro:
        print(f"[ERRO SUPABASE - CADASTRO] {repr(erro)}")

        return jsonify({
            "status": "erro",
            "mensagem": "Não foi possível registrar a ocorrência no banco de dados."
        }), 500


# ==================================================
# 5. CONSULTAR OCORRÊNCIAS PÚBLICAS
# ==================================================

@app.route("/api/reclamacoes", methods=["GET"])
def listar_reclamacoes():

    try:
        resposta = (
            supabase.table("ocorrencias_mapa")
            .select(
                "id, descricao, latitude, longitude, "
                "precisao_metros, nivel_urgencia, "
                "status, created_at, categoria"
            )
            .order("created_at", desc=True)
            .execute()
        )

        return jsonify(resposta.data or []), 200

    except Exception as erro:

        print("\n========== ERRO SUPABASE - CONSULTA ==========")
        print(f"Tipo: {type(erro).__name__}")
        print(f"Detalhes: {repr(erro)}")
        print("==============================================\n")

        return jsonify({
            "status": "erro",
            "mensagem": "Não foi possível consultar as ocorrências."
        }), 500


# ==================================================
# 6. INICIALIZAÇÃO
# ==================================================

if __name__ == "__main__":

    verificar_e_gerar_relatorio_mensal()

    print("[INFO] Iniciando Vozeirão da Cidade...")

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False,
        use_reloader=False
    )
