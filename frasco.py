import math
import os
import threading
import uuid
from calendar import monthrange
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote
from zoneinfo import ZoneInfo

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from docx import Document
from dotenv import load_dotenv
from flask import (
    Flask,
    jsonify,
    render_template,
    request,
    send_file,
    session,
)
from flask_session import Session
from supabase import create_client

from src.backend.imagens_service import (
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
SUPABASE_SECRET = os.getenv("SUPABASE_SECRET_KEY")
SECRET_KEY = os.getenv("FLASK_SECRET_KEY")

EMAIL_REDIRECT_URL = os.getenv("SUPABASE_EMAIL_REDIRECT_URL")

EM_PRODUCAO = os.getenv(
    "APP_ENV", "desenvolvimento"
).lower() == "producao"

BUCKET_IMAGENS = "ocorrencias-imagens"
FUSO_HORARIO = ZoneInfo("America/Sao_Paulo")

PASTA_STORAGE = BASE_DIR / "storage"
PASTA_SESSOES = PASTA_STORAGE / "flask_sessions"
PASTA_RELATORIOS = PASTA_STORAGE / "relatorios"

PASTA_SESSOES.mkdir(parents=True, exist_ok=True)
PASTA_RELATORIOS.mkdir(parents=True, exist_ok=True)

# Evita que o agendador e o botão manual gerem o mesmo arquivo ao mesmo tempo.
TRAVA_RELATORIOS = threading.Lock()

if not SUPABASE_URL or not SUPABASE_KEY:
    raise RuntimeError(
        "Confira SUPABASE_URL e SUPABASE_PUBLISHABLE_KEY no .env."
    )

if not SUPABASE_KEY.startswith("sb_publishable_"):
    raise RuntimeError(
        "SUPABASE_PUBLISHABLE_KEY deve começar com sb_publishable_."
    )

if not SUPABASE_SECRET or not SUPABASE_SECRET.startswith("sb_secret_"):
    raise RuntimeError(
        "Defina SUPABASE_SECRET_KEY com sua chave secreta do servidor."
    )

if not SECRET_KEY or len(SECRET_KEY) < 32:
    raise RuntimeError(
        "FLASK_SECRET_KEY deve ter pelo menos 32 caracteres aleatórios."
    )


def cliente_anonimo():
    """Cria um cliente independente para operações sem sessão de usuário."""
    return create_client(SUPABASE_URL, SUPABASE_KEY)


def cliente_do_usuario(token):
    """Cria um cliente que executa operações com a identidade do usuário."""
    cliente = create_client(SUPABASE_URL, SUPABASE_KEY)
    cliente.postgrest.auth(token)
    return cliente


# Cliente público para consultas permitidas pelas políticas RLS.
supabase = cliente_anonimo()

# Cliente administrativo: usar somente para operações privilegiadas no servidor.
supabase_admin = create_client(SUPABASE_URL, SUPABASE_SECRET)


app = Flask(
    __name__,
    template_folder=str(BASE_DIR / "pages"),
    static_folder=str(BASE_DIR / "src"),
    static_url_path="/src"
)

app.config.update(
    SECRET_KEY=SECRET_KEY,

    SESSION_TYPE="filesystem",
    SESSION_FILE_DIR=str(PASTA_SESSOES),
    SESSION_PERMANENT=True,
    SESSION_USE_SIGNER=True,
    SESSION_ID_LENGTH=32,

    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=EM_PRODUCAO,
    PERMANENT_SESSION_LIFETIME=timedelta(days=7),

    MAX_CONTENT_LENGTH=MAX_IMAGENS * MAX_BYTES + 512 * 1024,
)

Session(app)


# ==================================================
# 2. TRATAMENTO DE ERROS
# ==================================================

def erro_json(mensagem, codigo):
    return jsonify({
        "status": "erro",
        "mensagem": mensagem
    }), codigo


@app.errorhandler(413)
def corpo_grande_demais(_erro):
    return erro_json(
        "O envio é grande demais. Use até 3 imagens de 5 MB cada.",
        413
    )


# ==================================================
# 3. RELATÓRIOS MENSAIS
# ==================================================

def mes_anterior(agora=None):
    """Retorna ano e mês do último mês-calendário completo."""
    agora = agora or datetime.now(FUSO_HORARIO)

    primeiro_dia = agora.replace(
        day=1,
        hour=0,
        minute=0,
        second=0,
        microsecond=0
    )

    ultimo_dia_mes_anterior = primeiro_dia - timedelta(days=1)

    return (
        ultimo_dia_mes_anterior.year,
        ultimo_dia_mes_anterior.month
    )


def caminho_relatorio(ano, mes):
    """Monta o caminho privado do relatório de um mês."""
    return (
        PASTA_RELATORIOS
        / str(ano)
        / f"relatorio_ocorrencias_{mes:02d}_{ano}.docx"
    )


def limites_do_mes_em_utc(ano, mes):
    """Converte o início e o fim do mês de São Paulo para UTC."""
    inicio_local = datetime(
        ano,
        mes,
        1,
        tzinfo=FUSO_HORARIO
    )

    if mes == 12:
        fim_local = datetime(
            ano + 1,
            1,
            1,
            tzinfo=FUSO_HORARIO
        )
    else:
        fim_local = datetime(
            ano,
            mes + 1,
            1,
            tzinfo=FUSO_HORARIO
        )

    return (
        inicio_local.astimezone(timezone.utc).isoformat(),
        fim_local.astimezone(timezone.utc).isoformat(),
    )


def buscar_ocorrencias_do_mes(ano, mes, fim_utc=None):
    """
    Consulta somente a visualização pública.

    Se fim_utc for informado, considera somente ocorrências
    registradas antes daquele instante.
    """
    inicio_utc, fim_mes_utc = limites_do_mes_em_utc(ano, mes)

    limite_consulta = fim_utc or fim_mes_utc

    ocorrencias = []
    inicio_pagina = 0
    tamanho_pagina = 500

    while True:
        resposta = (
            supabase.table("ocorrencias_mapa")
            .select(
                "id, protocolo, descricao, latitude, longitude, "
                "precisao_metros, nivel_urgencia, status, "
                "created_at, categoria"
            )
            .gte("created_at", inicio_utc)
            .lt("created_at", limite_consulta)
            .order("created_at", desc=False)
            .range(
                inicio_pagina,
                inicio_pagina + tamanho_pagina - 1
            )
            .execute()
        )

        pagina = resposta.data or []
        ocorrencias.extend(pagina)

        if len(pagina) < tamanho_pagina:
            break

        inicio_pagina += tamanho_pagina

    return ocorrencias


def gerar_relatorio_mensal(
    ano,
    mes,
    ate_agora=False,
    substituir=False
):
    """
    Gera um DOCX para o mês indicado.

    ate_agora=True:
        Gera um relatório parcial até o momento da execução.

    substituir=True:
        Permite atualizar um relatório que já existe.
        Utilizado pela geração manual do administrador.
    """
    if not isinstance(ano, int) or not 2000 <= ano <= 2100:
        raise ValueError("Ano inválido para geração do relatório.")

    if not isinstance(mes, int) or not 1 <= mes <= 12:
        raise ValueError("Mês inválido para geração do relatório.")

    destino = caminho_relatorio(ano, mes)

    with TRAVA_RELATORIOS:
        arquivo_existia = destino.exists()

        if arquivo_existia and not substituir:
            return {
                "caminho": destino,
                "ja_existia": True,
                "ano": ano,
                "mes": mes,
            }

        agora = datetime.now(FUSO_HORARIO)

        fim_utc = None

        if ate_agora:
            fim_utc = agora.astimezone(
                timezone.utc
            ).isoformat()

        destino.parent.mkdir(parents=True, exist_ok=True)

        ocorrencias = buscar_ocorrencias_do_mes(
            ano,
            mes,
            fim_utc=fim_utc
        )

        documento = Document()

        ultimo_dia = monthrange(ano, mes)[1]

        documento.add_heading(
            f"Relatório mensal de ocorrências públicas — {mes:02d}/{ano}",
            level=1
        )

        if ate_agora:
            documento.add_paragraph(
                f"Período: 01/{mes:02d}/{ano} até "
                f"{agora.strftime('%d/%m/%Y às %H:%M:%S')}."
            )

            documento.add_paragraph(
                "Relatório parcial do mês atual. "
                "Novas ocorrências poderão ser incluídas "
                "em uma próxima geração."
            )
        else:
            documento.add_paragraph(
                f"Período: 01/{mes:02d}/{ano} a "
                f"{ultimo_dia:02d}/{mes:02d}/{ano}."
            )

        documento.add_paragraph(
            "Gerado em "
            f"{agora.strftime('%d/%m/%Y às %H:%M:%S')} "
            "(horário de Brasília)."
        )

        documento.add_paragraph(
            "Este documento utiliza exclusivamente informações "
            "disponíveis na visualização pública do sistema. "
            "Dados pessoais de contato dos cidadãos não são incluídos."
        )

        documento.add_heading("Resumo", level=2)

        documento.add_paragraph(
            f"Total de ocorrências públicas no período: {len(ocorrencias)}"
        )

        documento.add_heading("Ocorrências", level=2)

        if not ocorrencias:
            documento.add_paragraph(
                "Nenhuma ocorrência pública encontrada neste período."
            )
        else:
            for indice, item in enumerate(ocorrencias, start=1):
                protocolo = item.get("protocolo") or "Não informado"

                documento.add_heading(
                    f"{indice}. Protocolo: {protocolo}",
                    level=3
                )

                documento.add_paragraph(
                    f"Categoria: {item.get('categoria') or 'Não informada'}"
                )

                documento.add_paragraph(
                    f"Descrição: {item.get('descricao') or 'Não informada'}"
                )

                documento.add_paragraph(
                    "Urgência: "
                    f"{item.get('nivel_urgencia') or 'Não informada'}"
                )

                documento.add_paragraph(
                    f"Status: {item.get('status') or 'Não informado'}"
                )

                documento.add_paragraph(
                    "Localização: "
                    f"{item.get('latitude')}, {item.get('longitude')}"
                )

                documento.add_paragraph(
                    "Precisão GPS: "
                    f"{item.get('precisao_metros') or 'Não informada'}"
                )

                documento.add_paragraph(
                    "Data de registro: "
                    f"{item.get('created_at') or 'Não informada'}"
                )

        temporario = destino.with_name(
            f".{destino.stem}.temporario.docx"
        )

        try:
            documento.save(temporario)
            temporario.replace(destino)
        finally:
            if temporario.exists():
                temporario.unlink()

        acao = "atualizado" if arquivo_existia else "gerado"

        print(
            f"[INFO] Relatório mensal {acao}: {destino}"
        )

        return {
            "caminho": destino,
            "ja_existia": arquivo_existia,
            "ano": ano,
            "mes": mes,
        }


def verificar_relatorio_pendente():
    """
    Ao iniciar o Flask, gera o relatório do mês anterior
    caso ainda não exista.
    """
    ano, mes = mes_anterior()

    try:
        resultado = gerar_relatorio_mensal(ano, mes)

        if resultado["ja_existia"]:
            print(
                f"[INFO] Relatório de {mes:02d}/{ano} já existe. "
                "Nenhuma duplicata foi criada."
            )
        else:
            print(
                f"[INFO] Relatório pendente de {mes:02d}/{ano} "
                "gerado na inicialização."
            )

    except Exception as erro:
        print(
            f"[ERRO RELATÓRIO PENDENTE] "
            f"{type(erro).__name__}: {erro}"
        )


def gerar_relatorio_automatico():
    """Executado pelo agendador às 00h do primeiro dia de cada mês."""
    ano, mes = mes_anterior()

    try:
        resultado = gerar_relatorio_mensal(ano, mes)

        if resultado["ja_existia"]:
            print(
                f"[INFO] Relatório automático {mes:02d}/{ano} "
                "já existia."
            )
        else:
            print(
                f"[INFO] Relatório automático {mes:02d}/{ano} "
                "gerado com sucesso."
            )

    except Exception as erro:
        print(
            f"[ERRO RELATÓRIO AUTOMÁTICO] "
            f"{type(erro).__name__}: {erro}"
        )


def criar_agendador_relatorios():
    """Cria o agendamento mensal no horário de Brasília."""
    agendador = BackgroundScheduler(timezone=FUSO_HORARIO)

    agendador.add_job(
        gerar_relatorio_automatico,
        trigger=CronTrigger(
            day=1,
            hour=0,
            minute=0,
            second=0,
            timezone=FUSO_HORARIO
        ),
        id="relatorio_mensal_ocorrencias",
        name="Relatório mensal de ocorrências",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )

    agendador.start()

    print(
        "[INFO] Agendador ativo: relatórios no dia 1º de cada mês, "
        "às 00:00 (America/Sao_Paulo)."
    )

    return agendador


# ==================================================
# 4. PÁGINAS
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
# 5. AUTENTICAÇÃO
# ==================================================

def email_confirmado(usuario):
    """Verifica a confirmação real do e-mail no Supabase Auth."""
    if not usuario:
        return False

    confirmado_em = (
        getattr(usuario, "email_confirmed_at", None)
        or getattr(usuario, "confirmed_at", None)
    )

    return bool(confirmado_em)


def usuario_atual():
    """
    Valida o token da sessão.
    Se estiver expirado, tenta renová-lo usando o refresh token.
    Retorna os dados do usuário somente se o e-mail estiver confirmado.
    """
    token = session.get("access_token")

    if not token:
        return None

    cliente = cliente_anonimo()

    try:
        resposta = cliente.auth.get_user(token)
        usuario = resposta.user

        if usuario and email_confirmado(usuario):
            return {
                "id": usuario.id,
                "email": usuario.email,
                "token": token,
            }

        session.clear()
        return None

    except Exception:
        pass

    refresh_token = session.get("refresh_token")

    if refresh_token:
        try:
            resposta = cliente.auth.refresh_session(refresh_token)

            nova_sessao = resposta.session
            usuario = resposta.user

            if (
                nova_sessao
                and usuario
                and email_confirmado(usuario)
            ):
                session["access_token"] = nova_sessao.access_token
                session["refresh_token"] = nova_sessao.refresh_token

                return {
                    "id": usuario.id,
                    "email": usuario.email,
                    "token": nova_sessao.access_token,
                }

        except Exception as erro:
            print(
                f"[AVISO] Não foi possível renovar a sessão: "
                f"{type(erro).__name__}"
            )

    session.clear()
    return None


def papel_do_usuario(usuario_id):
    """
    Consulta o papel no banco pelo cliente administrativo.
    O papel nunca é aceito do navegador ou de dados enviados pelo usuário.
    """
    try:
        resposta = (
            supabase_admin.table("perfis")
            .select("papel")
            .eq("id", usuario_id)
            .limit(1)
            .execute()
        )

        if not resposta.data:
            return None

        return resposta.data[0].get("papel")

    except Exception as erro:
        print(
            f"[ERRO CONSULTA PAPEL] {type(erro).__name__}: {erro}"
        )
        return None


def usuario_e_administrador(usuario):
    if not usuario:
        return False

    return papel_do_usuario(usuario["id"]) == "admin"


def exigir_administrador():
    """Retorna (usuário, resposta_de_erro); a resposta é None se autorizado."""
    usuario = usuario_atual()

    if not usuario:
        return None, erro_json(
            "Entre em uma conta confirmada para continuar.",
            401
        )

    if not usuario_e_administrador(usuario):
        return None, erro_json(
            "Acesso permitido somente para administradores.",
            403
        )

    return usuario, None


@app.route("/api/cadastro", methods=["POST"])
def cadastrar_usuario():
    """Cria uma conta sem CPF e solicita confirmação por e-mail."""
    dados = request.get_json(silent=True)

    if not isinstance(dados, dict):
        return erro_json("Envie os dados em formato JSON.", 400)

    nome = str(dados.get("nome") or "").strip()
    email = str(dados.get("email") or "").strip().lower()
    senha = str(dados.get("senha") or "")

    if not nome or len(nome) > 120:
        return erro_json(
            "Informe seu nome completo (até 120 caracteres).",
            400
        )

    if (
        len(email) < 5
        or len(email) > 254
        or "@" not in email
        or " " in email
    ):
        return erro_json("Informe um e-mail válido.", 400)

    if len(senha) < 8 or len(senha) > 72:
        return erro_json(
            "A senha deve ter entre 8 e 72 caracteres.",
            400
        )

    opcoes = {
        "data": {
            "nome": nome
        }
    }

    if EMAIL_REDIRECT_URL:
        opcoes["email_redirect_to"] = EMAIL_REDIRECT_URL

    try:
        resposta = cliente_anonimo().auth.sign_up({
            "email": email,
            "password": senha,
            "options": opcoes
        })

        if not resposta.user:
            return erro_json(
                "Não foi possível criar a conta. Tente novamente.",
                400
            )

        return jsonify({
            "status": "sucesso",
            "mensagem": (
                "Cadastro iniciado. Confira seu e-mail e confirme "
                "sua conta antes de entrar."
            ),
            "usuario_criado": True
        }), 201

    except Exception as erro:
        print(
            f"[ERRO CADASTRO] {type(erro).__name__}: {erro}"
        )

        return erro_json(
            "Não foi possível iniciar o cadastro. "
            "Verifique os dados e tente novamente.",
            400
        )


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

        usuario = resposta.user
        sessao_supabase = resposta.session

        if not usuario or not email_confirmado(usuario):
            return erro_json(
                "Confirme seu e-mail antes de entrar. "
                "Confira a caixa de entrada e o spam.",
                403
            )

        if not sessao_supabase:
            return erro_json(
                "Não foi possível iniciar sua sessão. Tente novamente.",
                401
            )

        session.clear()
        session.permanent = True
        session["access_token"] = sessao_supabase.access_token
        session["refresh_token"] = sessao_supabase.refresh_token

        return jsonify({
            "status": "sucesso",
            "mensagem": "Login realizado."
        }), 200

    except Exception as erro:
        detalhe = str(erro).lower()

        if "email_not_confirmed" in detalhe:
            return erro_json(
                "Confirme seu e-mail antes de entrar.",
                403
            )

        print(f"[AVISO LOGIN] {type(erro).__name__}")

        return erro_json(
            "E-mail ou senha incorretos.",
            401
        )


@app.route("/api/logout", methods=["POST"])
def sair():
    session.clear()

    return jsonify({
        "status": "sucesso",
        "mensagem": "Sessão encerrada."
    }), 200


@app.route("/api/me", methods=["GET"])
def quem_sou_eu():
    usuario = usuario_atual()

    if not usuario:
        return erro_json("Você não está logado.", 401)

    nome = None
    papel = None

    try:
        perfil = (
            supabase_admin.table("perfis")
            .select("nome, papel")
            .eq("id", usuario["id"])
            .limit(1)
            .execute()
        )

        if perfil.data:
            nome = perfil.data[0].get("nome")
            papel = perfil.data[0].get("papel")

    except Exception as erro:
        print(
            f"[ERRO CONSULTA PERFIL] {type(erro).__name__}: {erro}"
        )

    return jsonify({
        "status": "sucesso",
        "nome": nome,
        "email": usuario["email"],
        "verificado": True,
        "administrador": papel == "admin"
    }), 200


# ==================================================
# 6. ROTAS DE RELATÓRIOS (SOMENTE ADMIN)
# ==================================================

@app.route("/api/relatorios/gerar", methods=["POST"])
def api_gerar_relatorio():
    _usuario, resposta_erro = exigir_administrador()

    if resposta_erro:
        return resposta_erro

    # A geração manual utiliza sempre o mês atual.
    agora = datetime.now(FUSO_HORARIO)
    ano = agora.year
    mes = agora.month

    try:
        resultado = gerar_relatorio_mensal(
            ano,
            mes,
            ate_agora=True,
            substituir=True
        )

        if resultado["ja_existia"]:
            mensagem = (
                f"Relatório de {mes:02d}/{ano} atualizado "
                "com as ocorrências registradas até o momento."
            )
        else:
            mensagem = (
                f"Relatório de {mes:02d}/{ano} gerado "
                "com sucesso."
            )

        return jsonify({
            "status": "sucesso",
            "mensagem": mensagem,
            "ja_existia": resultado["ja_existia"],
            "download_url": (
                f"/api/relatorios/{ano}/{mes}/download"
            )
        }), 200

    except Exception as erro:
        print(
            f"[ERRO GERAÇÃO MANUAL RELATÓRIO] "
            f"{type(erro).__name__}: {erro}"
        )

        return erro_json(
            "Não foi possível gerar o relatório. "
            "Confira o terminal para ver o erro.",
            500
        )


@app.route(
    "/api/relatorios/<int:ano>/<int:mes>/download",
    methods=["GET"]
)
def api_baixar_relatorio(ano, mes):
    _usuario, resposta_erro = exigir_administrador()

    if resposta_erro:
        return resposta_erro

    if not 2000 <= ano <= 2100 or not 1 <= mes <= 12:
        return erro_json("Período de relatório inválido.", 400)

    arquivo = caminho_relatorio(ano, mes)

    if not arquivo.is_file():
        return erro_json("Esse relatório ainda não foi gerado.", 404)

    return send_file(
        arquivo,
        as_attachment=True,
        download_name=f"relatorio_ocorrencias_{mes:02d}_{ano}.docx",
        mimetype=(
            "application/vnd.openxmlformats-officedocument."
            "wordprocessingml.document"
        ),
        max_age=0,
    )


# ==================================================
# 7. VALIDAÇÃO DOS DADOS DA OCORRÊNCIA
# ==================================================

def ler_dados_da_ocorrencia(form):
    descricao = str(
        form.get("descricao") or form.get("reclamacao") or ""
    ).strip()

    if len(descricao) < 10 or len(descricao) > 5000:
        raise ValueError(
            "A descrição deve ter entre 10 e 5000 caracteres."
        )

    try:
        latitude = float(form.get("latitude"))
        longitude = float(form.get("longitude"))

        precisao_original = form.get("precisao_metros")

        precisao = (
            float(precisao_original)
            if precisao_original not in ("", None, "null", "undefined")
            else None
        )

        categoria_id = int(form.get("categoria_id"))
        nivel_urgencia = int(form.get("nivel_urgencia"))

    except (ValueError, TypeError, OverflowError):
        raise ValueError(
            "Os dados numéricos da ocorrência são inválidos."
        )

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

    return {
        "p_descricao": descricao,
        "p_latitude": latitude,
        "p_longitude": longitude,
        "p_precisao_metros": precisao,
        "p_categoria_id": categoria_id,
        "p_nivel_urgencia": nivel_urgencia,
    }


def apagar_imagens_enviadas(caminhos):
    """Remove imagens enviadas caso o registro da ocorrência falhe."""
    if not caminhos:
        return

    try:
        supabase_admin.storage.from_(BUCKET_IMAGENS).remove(caminhos)

    except Exception as erro:
        print(
            f"[ERRO LIMPEZA STORAGE] {type(erro).__name__}: {erro}"
        )


# ==================================================
# 8. REGISTRO DE OCORRÊNCIA
# ==================================================

@app.route("/api/reclamacao", methods=["POST"])
def receber_reclamacao():
    usuario = usuario_atual()

    if not usuario:
        return erro_json(
            "Entre em uma conta com e-mail confirmado para registrar uma ocorrência.",
            401
        )

    try:
        parametros = ler_dados_da_ocorrencia(request.form)

    except ValueError as erro:
        return erro_json(str(erro), 400)

    arquivos = [
        arquivo
        for arquivo in request.files.getlist("imagens")
        if arquivo and arquivo.filename
    ]

    if len(arquivos) > MAX_IMAGENS:
        return erro_json(
            f"Envie no máximo {MAX_IMAGENS} imagens.",
            400
        )

    try:
        imagens_prontas = [
            processar_imagem(arquivo)
            for arquivo in arquivos
        ]

    except ImagemInvalida as erro:
        return erro_json(str(erro), 400)

    caminhos = []

    try:
        for conteudo in imagens_prontas:
            caminho = f"{usuario['id']}/{uuid.uuid4().hex}.jpg"

            supabase_admin.storage.from_(BUCKET_IMAGENS).upload(
                caminho,
                conteudo,
                {
                    "content-type": "image/jpeg",
                    "cache-control": "31536000"
                }
            )

            caminhos.append(caminho)

    except Exception as erro:
        print(
            f"[ERRO UPLOAD IMAGEM] {type(erro).__name__}: {erro}"
        )

        apagar_imagens_enviadas(caminhos)

        return erro_json(
            "Não foi possível enviar as imagens. Tente novamente.",
            500
        )

    parametros_rpc = {
        **parametros,
        "p_imagens": caminhos
    }

    try:
        resposta = (
            cliente_do_usuario(usuario["token"])
            .rpc("registrar_ocorrencia", parametros_rpc)
            .execute()
        )

        dados = resposta.data or []

        if isinstance(dados, list):
            dados = dados[0] if dados else None

        if not dados or not dados.get("protocolo"):
            raise RuntimeError(
                "A função não retornou o protocolo da ocorrência."
            )

        return jsonify({
            "status": "sucesso",
            "mensagem": "Ocorrência registrada e publicada no mapa.",
            "dados": {
                "id": dados.get("id"),
                "protocolo": dados.get("protocolo"),
                "status": "publicada"
            }
        }), 201

    except Exception as erro:
        print(
            f"[ERRO REGISTRO OCORRÊNCIA] "
            f"{type(erro).__name__}: {erro}"
        )

        apagar_imagens_enviadas(caminhos)

        mensagem_banco = str(
            getattr(erro, "message", "") or erro
        )

        if "[usr]" in mensagem_banco:
            mensagem_usuario = (
                mensagem_banco.split("[usr]", 1)[1].strip()
            )

            return erro_json(mensagem_usuario, 400)

        return erro_json(
            "Não foi possível registrar a ocorrência no banco de dados.",
            500
        )


# ==================================================
# 9. CONSULTA DE OCORRÊNCIAS PÚBLICAS
# ==================================================

def url_publica_da_imagem(caminho):
    caminho_seguro = quote(str(caminho), safe="/")

    return (
        f"{SUPABASE_URL.rstrip('/')}"
        f"/storage/v1/object/public/{BUCKET_IMAGENS}/"
        f"{caminho_seguro}"
    )


@app.route("/api/reclamacoes", methods=["GET"])
def listar_reclamacoes():
    try:
        resposta = (
            supabase.table("ocorrencias_mapa")
            .select(
                "id, protocolo, descricao, latitude, longitude, "
                "precisao_metros, nivel_urgencia, status, "
                "created_at, categoria, imagens"
            )
            .order("created_at", desc=True)
            .execute()
        )

        ocorrencias = resposta.data or []

        for item in ocorrencias:
            item["imagens"] = [
                url_publica_da_imagem(caminho)
                for caminho in (item.get("imagens") or [])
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
# 10. INICIALIZAÇÃO
# ==================================================

if __name__ == "__main__":
    print("[INFO] Verificando relatório mensal pendente...")
    verificar_relatorio_pendente()

    agendador_relatorios = criar_agendador_relatorios()

    print("[INFO] Iniciando Vozeirão da Cidade...")

    try:
        app.run(
            host="127.0.0.1",
            port=5000,
            debug=False,
            use_reloader=False
        )
    finally:
        if agendador_relatorios.running:
            agendador_relatorios.shutdown(wait=False)
