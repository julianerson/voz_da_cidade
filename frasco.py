import math
import os
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from docx import Document
from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request, session
from supabase import create_client

from cpf_service import (
    ServicoCPFIndisponivel,
    cpf_tem_digitos_validos,
    hash_cpf,
    somente_digitos,
    verificar_cpf,
)
from imagens_service import (
    MAX_BYTES,
    MAX_IMAGENS,
    ImagemInvalida,
    processar_imagem,
)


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
SUPABASE_SECRET = os.getenv("SUPABASE_SECRET_KEY")   # NOVO: só no servidor!
SECRET_KEY = os.getenv("FLASK_SECRET_KEY")           # NOVO: assina o cookie de sessão

EM_PRODUCAO = os.getenv("APP_ENV", "desenvolvimento") == "producao"
BUCKET_IMAGENS = "ocorrencias-imagens"

if not SUPABASE_URL or not SUPABASE_KEY:
    raise RuntimeError(
        "Configuração do Supabase ausente. "
        "Confira SUPABASE_URL e SUPABASE_PUBLISHABLE_KEY no .env."
    )

if not SUPABASE_KEY.startswith("sb_publishable_"):
    raise RuntimeError(
        "A chave configurada não parece ser uma chave Publishable."
    )

if not SUPABASE_SECRET or not SUPABASE_SECRET.startswith("sb_secret_"):
    raise RuntimeError(
        "Defina SUPABASE_SECRET_KEY (chave sb_secret_...) no .env. "
        "Ela é usada só no servidor para criar contas e enviar imagens."
    )

if not SECRET_KEY or len(SECRET_KEY) < 32:
    raise RuntimeError(
        "Defina FLASK_SECRET_KEY no .env com pelo menos 32 caracteres aleatórios."
    )


def cliente_anonimo():
    """Cliente NOVO a cada uso: login/sessão de um usuário não pode vazar para outro."""
    return create_client(SUPABASE_URL, SUPABASE_KEY)


def cliente_do_usuario(token):
    """Cliente que fala com o banco COMO o usuário logado (auth.uid() passa a valer)."""
    cliente = create_client(SUPABASE_URL, SUPABASE_KEY)
    cliente.postgrest.auth(token)
    return cliente


# Leituras públicas (o mapa) continuam com a chave publicável, como antes.
supabase = cliente_anonimo()

# Chave secreta: ignora RLS. Só é usada em 3 lugares: criar conta, gravar perfil, enviar imagem.
supabase_admin = create_client(SUPABASE_URL, SUPABASE_SECRET)

app = Flask(
    __name__,
    template_folder=str(BASE_DIR),
    static_folder=str(BASE_DIR / "src"),
    static_url_path="/src"
)

app.config.update(
    SECRET_KEY=SECRET_KEY,
    SESSION_COOKIE_HTTPONLY=True,        # JavaScript não consegue ler o cookie
    SESSION_COOKIE_SAMESITE="Lax",       # cookie não vai em POST vindo de outro site (anti-CSRF)
    SESSION_COOKIE_SECURE=EM_PRODUCAO,   # em produção, só por HTTPS
    PERMANENT_SESSION_LIFETIME=timedelta(days=7),
    MAX_CONTENT_LENGTH=MAX_IMAGENS * MAX_BYTES + 512 * 1024,
)


@app.errorhandler(413)
def corpo_grande_demais(_erro):
    return jsonify({
        "status": "erro",
        "mensagem": "O envio é grande demais. Use até 3 imagens de 5 MB cada."
    }), 413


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


@app.route("/cadastro.html")
def pagina_cadastro():
    return render_template("cadastro.html")


@app.route("/login.html")
def pagina_login():
    return render_template("login.html")


# ==================================================
# 4. AUTENTICAÇÃO (cadastro, login, logout, quem sou eu)
# ==================================================

def erro_json(mensagem, codigo):
    return jsonify({"status": "erro", "mensagem": mensagem}), codigo


def usuario_atual():
    """
    Lê o token da sessão, confere com o Supabase e, se tiver expirado (1 h),
    renova com o refresh token. Devolve dict com id/email/token ou None.
    """
    token = session.get("access_token")

    if not token:
        return None

    try:
        resposta = cliente_anonimo().auth.get_user(token)
        if resposta and resposta.user:
            return {
                "id": resposta.user.id,
                "email": resposta.user.email,
                "token": token
            }
    except Exception:
        pass

    refresh = session.get("refresh_token")

    if refresh:
        try:
            resposta = cliente_anonimo().auth.refresh_session(refresh)
            session["access_token"] = resposta.session.access_token
            session["refresh_token"] = resposta.session.refresh_token
            return {
                "id": resposta.user.id,
                "email": resposta.user.email,
                "token": resposta.session.access_token
            }
        except Exception:
            pass

    session.clear()
    return None


@app.route("/api/cadastro", methods=["POST"])
def cadastrar_usuario():

    dados = request.get_json(silent=True)

    if not isinstance(dados, dict):
        return erro_json("Envie os dados em formato JSON.", 400)

    nome = str(dados.get("nome") or "").strip()
    email = str(dados.get("email") or "").strip().lower()
    senha = str(dados.get("senha") or "")
    cpf = somente_digitos(dados.get("cpf"))
    nascimento = str(dados.get("data_nascimento") or "").strip()

    if dados.get("consentimento") is not True:
        return erro_json(
            "É preciso autorizar o uso do CPF para verificar a sua identidade.", 400
        )

    if not nome or len(nome) > 120:
        return erro_json("Informe seu nome completo (até 120 caracteres).", 400)

    if len(email) < 5 or len(email) > 254 or "@" not in email:
        return erro_json("Informe um e-mail válido.", 400)

    if len(senha) < 8 or len(senha) > 72:
        return erro_json("A senha deve ter entre 8 e 72 caracteres.", 400)

    if not cpf_tem_digitos_validos(cpf):
        return erro_json("CPF inválido.", 400)

    # ----- verificação do CPF na base da Receita (via provedor) -----
    try:
        resultado = verificar_cpf(cpf, nascimento, nome)
    except ServicoCPFIndisponivel as erro:
        print(f"[ERRO CPF] {erro}")
        return erro_json(
            "Não foi possível verificar o CPF agora. Tente novamente em alguns minutos.",
            503
        )

    if not resultado.ok:
        return erro_json(resultado.motivo, 422)

    # ----- 1 CPF = 1 conta (comparando só o hash) -----
    cpf_hash = hash_cpf(cpf)

    try:
        ja_existe = (
            supabase_admin.table("perfis")
            .select("id")
            .eq("cpf_hash", cpf_hash)
            .limit(1)
            .execute()
        )
    except Exception as erro:
        print(f"[ERRO SUPABASE - CPF DUPLICADO] {type(erro).__name__}")
        return erro_json("Não foi possível concluir o cadastro agora.", 500)

    if ja_existe.data:
        return erro_json("Este CPF já possui uma conta.", 409)

    # ----- cria o usuário no Supabase Auth -----
    try:
        novo = supabase_admin.auth.admin.create_user({
            "email": email,
            "password": senha,
            "email_confirm": True,
            "user_metadata": {"nome": nome}
        })
        user_id = novo.user.id
    except Exception as erro:
        print(f"[ERRO SUPABASE - CRIAR USUARIO] {type(erro).__name__}")
        return erro_json(
            "Não foi possível criar a conta. Verifique os dados ou tente outro e-mail.",
            409
        )

    # ----- grava o perfil (se falhar, desfaz a conta para não sobrar usuário "sem CPF") -----
    try:
        supabase_admin.table("perfis").insert({
            "id": user_id,
            "nome": resultado.nome_oficial or nome,
            "cpf_hash": cpf_hash,
            "cpf_verificado_em": datetime.now(timezone.utc).isoformat()
        }).execute()
    except Exception as erro:
        print(f"[ERRO SUPABASE - PERFIL] {type(erro).__name__}")

        try:
            supabase_admin.auth.admin.delete_user(user_id)
        except Exception:
            print("[ERRO] Falha ao desfazer a conta; remova o usuário manualmente.")

        return erro_json("Não foi possível concluir o cadastro. Tente novamente.", 500)

    return jsonify({
        "status": "sucesso",
        "mensagem": "Conta criada com sucesso! Agora é só entrar."
    }), 201


@app.route("/api/login", methods=["POST"])
def entrar():

    dados = request.get_json(silent=True)

    if not isinstance(dados, dict):
        return erro_json("Envie os dados em formato JSON.", 400)

    email = str(dados.get("email") or "").strip().lower()
    senha = str(dados.get("senha") or "")

    if not email or not senha:
        return erro_json("Informe e-mail e senha.", 400)

    try:
        resposta = cliente_anonimo().auth.sign_in_with_password({
            "email": email,
            "password": senha
        })
    except Exception:
        # Mensagem única: não revela se o e-mail existe.
        return erro_json("E-mail ou senha incorretos.", 401)

    session.clear()
    session.permanent = True
    session["access_token"] = resposta.session.access_token
    session["refresh_token"] = resposta.session.refresh_token

    return jsonify({"status": "sucesso", "mensagem": "Login realizado."}), 200


@app.route("/api/logout", methods=["POST"])
def sair():
    session.clear()
    return jsonify({"status": "sucesso"}), 200


@app.route("/api/me", methods=["GET"])
def quem_sou_eu():

    usuario = usuario_atual()

    if not usuario:
        return erro_json("Você não está logado.", 401)

    nome = None

    try:
        perfil = (
            cliente_do_usuario(usuario["token"])
            .table("perfis")
            .select("nome")
            .eq("id", usuario["id"])
            .limit(1)
            .execute()
        )
        if perfil.data:
            nome = perfil.data[0]["nome"]
    except Exception as erro:
        print(f"[ERRO SUPABASE - PERFIL] {type(erro).__name__}")

    return jsonify({
        "status": "sucesso",
        "nome": nome,
        "email": usuario["email"],
        "verificado": nome is not None
    }), 200


# ==================================================
# 5. CADASTRAR OCORRÊNCIA (agora: logado + imagens)
# ==================================================

def ler_dados_da_ocorrencia(form):
    """Mesmas validações de antes, agora lendo um formulário multipart."""

    descricao = str(form.get("descricao") or form.get("reclamacao") or "").strip()

    if len(descricao) < 10 or len(descricao) > 5000:
        raise ValueError("A descrição deve ter entre 10 e 5000 caracteres.")

    try:
        latitude = float(form.get("latitude"))
        longitude = float(form.get("longitude"))

        precisao_original = form.get("precisao_metros")
        precisao = (
            float(precisao_original)
            if precisao_original not in (None, "", "null", "undefined")
            else None
        )

        categoria_id = int(form.get("categoria_id"))
        nivel_urgencia = int(form.get("nivel_urgencia"))

    except (ValueError, TypeError, OverflowError):
        raise ValueError("Os dados numéricos da ocorrência são inválidos.")

    if not math.isfinite(latitude) or not -90 <= latitude <= 90:
        raise ValueError("Latitude inválida.")

    if not math.isfinite(longitude) or not -180 <= longitude <= 180:
        raise ValueError("Longitude inválida.")

    if precisao is not None and (not math.isfinite(precisao) or not 0 <= precisao <= 100000):
        raise ValueError("Precisão inválida.")

    if not 1 <= categoria_id <= 32767:
        raise ValueError("Categoria inválida.")

    if not 1 <= nivel_urgencia <= 5:
        raise ValueError("Urgência deve ficar entre 1 e 5.")

    return {
        "p_descricao": descricao,
        "p_latitude": latitude,
        "p_longitude": longitude,
        "p_precisao_metros": precisao,
        "p_categoria_id": categoria_id,
        "p_nivel_urgencia": nivel_urgencia
    }


def apagar_imagens_enviadas(caminhos):
    if not caminhos:
        return
    try:
        supabase_admin.storage.from_(BUCKET_IMAGENS).remove(caminhos)
    except Exception:
        print("[ERRO] Não foi possível limpar imagens órfãs do Storage.")


@app.route("/api/reclamacao", methods=["POST"])
def receber_reclamacao():

    usuario = usuario_atual()

    if not usuario:
        return erro_json("Entre na sua conta para registrar uma ocorrência.", 401)

    # ----- campos de texto/números -----
    try:
        parametros = ler_dados_da_ocorrencia(request.form)
    except ValueError as erro:
        return erro_json(str(erro), 400)

    # ----- imagens (opcionais) -----
    arquivos = [
        f for f in request.files.getlist("imagens")
        if f and f.filename
    ]

    if len(arquivos) > MAX_IMAGENS:
        return erro_json(f"Envie no máximo {MAX_IMAGENS} imagens.", 400)

    try:
        imagens_prontas = [processar_imagem(f) for f in arquivos]
    except ImagemInvalida as erro:
        return erro_json(str(erro), 400)

    # ----- sobe as imagens ANTES, para ter os caminhos -----
    caminhos = []

    try:
        for conteudo in imagens_prontas:
            caminho = f"{usuario['id']}/{uuid.uuid4().hex}.jpg"

            supabase_admin.storage.from_(BUCKET_IMAGENS).upload(
                caminho,
                conteudo,
                {"content-type": "image/jpeg", "cache-control": "31536000"}
            )
            caminhos.append(caminho)

    except Exception as erro:
        print(f"[ERRO SUPABASE - UPLOAD] {type(erro).__name__}")
        apagar_imagens_enviadas(caminhos)
        return erro_json("Não foi possível enviar as imagens. Tente novamente.", 500)

    # ----- grava a ocorrência COMO o usuário (a função SQL usa auth.uid()) -----
    try:
        resposta = cliente_do_usuario(usuario["token"]).rpc(
            "registrar_ocorrencia_v2",
            {**parametros, "p_imagens": caminhos}
        ).execute()

        return jsonify({
            "status": "sucesso",
            "mensagem": "Ocorrência registrada com sucesso!",
            "dados": resposta.data
        }), 201

    except Exception as erro:
        print(f"[ERRO SUPABASE - CADASTRO] {type(erro).__name__}")
        apagar_imagens_enviadas(caminhos)

        mensagem_banco = str(getattr(erro, "message", "") or "")

        if mensagem_banco.startswith("[usr]"):
            return erro_json(mensagem_banco[5:].strip(), 400)

        return erro_json(
            "Não foi possível registrar a ocorrência no banco de dados.", 500
        )


# ==================================================
# 6. CONSULTAR OCORRÊNCIAS PÚBLICAS
# ==================================================

def url_publica_da_imagem(caminho):
    return f"{SUPABASE_URL}/storage/v1/object/public/{BUCKET_IMAGENS}/{caminho}"


@app.route("/api/reclamacoes", methods=["GET"])
def listar_reclamacoes():

    try:
        resposta = (
            supabase.table("ocorrencias_mapa")
            .select(
                "id, descricao, latitude, longitude, "
                "precisao_metros, nivel_urgencia, "
                "status, created_at, categoria, imagens"
            )
            .order("created_at", desc=True)
            .execute()
        )

        ocorrencias = resposta.data or []

        for item in ocorrencias:
            item["imagens"] = [
                url_publica_da_imagem(c) for c in (item.get("imagens") or [])
            ]

        return jsonify(ocorrencias), 200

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
# 7. INICIALIZAÇÃO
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
