"""
cpf_service.py
Validação de CPF em duas camadas:

1. LOCAL  -> confere o formato e os dígitos verificadores (não prova que o CPF existe).
2. REMOTA -> consulta uma API que lê a base da Receita Federal (CPF + data de
             nascimento) e confere se o nome informado bate com o cadastro.

Nada aqui grava ou imprime o CPF completo em log.
"""

import hashlib
import hmac
import os
import re
import unicodedata
from dataclasses import dataclass
from datetime import date, datetime
from difflib import SequenceMatcher
from typing import Optional

import requests


class ServicoCPFIndisponivel(Exception):
    """A API de consulta caiu, expirou ou recusou nossa chave (erro NOSSO, não do usuário)."""


@dataclass
class ResultadoCPF:
    ok: bool
    motivo: str = ""
    nome_oficial: Optional[str] = None


# --------------------------------------------------
# Utilidades
# --------------------------------------------------

def somente_digitos(valor) -> str:
    return re.sub(r"\D", "", str(valor or ""))


def normalizar_nome(nome: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", str(nome or ""))
    sem_acento = "".join(c for c in sem_acento if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", sem_acento).strip().upper()


def nomes_parecidos(digitado: str, oficial: str, limite: float = 0.92) -> bool:
    a, b = normalizar_nome(digitado), normalizar_nome(oficial)
    if not a or not b:
        return False
    return a == b or SequenceMatcher(None, a, b).ratio() >= limite


def ler_data_nascimento(texto: str) -> Optional[date]:
    """Aceita AAAA-MM-DD (o formato do <input type="date">)."""
    try:
        data = datetime.strptime(str(texto or "").strip(), "%Y-%m-%d").date()
    except ValueError:
        return None
    if data > date.today() or data.year < 1900:
        return None
    return data


# --------------------------------------------------
# Camada 1: dígitos verificadores (local, grátis)
# --------------------------------------------------

def cpf_tem_digitos_validos(cpf) -> bool:
    cpf = somente_digitos(cpf)

    # 11 dígitos e não pode ser 111.111.111-11, 222.222.222-22 etc.
    if len(cpf) != 11 or cpf == cpf[0] * 11:
        return False

    for posicao in (9, 10):
        soma = sum(int(cpf[i]) * (posicao + 1 - i) for i in range(posicao))
        digito = (soma * 10 % 11) % 10
        if digito != int(cpf[posicao]):
            return False

    return True


# --------------------------------------------------
# Hash do CPF (para impedir 2 contas com o mesmo CPF
# sem guardar o CPF em texto puro)
# --------------------------------------------------

def hash_cpf(cpf) -> str:
    pimenta = os.getenv("CPF_PEPPER")
    if not pimenta:
        raise RuntimeError("Defina CPF_PEPPER no .env (um texto longo e aleatório).")

    return hmac.new(
        pimenta.encode("utf-8"),
        somente_digitos(cpf).encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


# --------------------------------------------------
# Camada 2: consulta à base da Receita (via provedor)
# --------------------------------------------------

def _consultar_nfeio(cpf: str, nascimento: date, nome: str) -> ResultadoCPF:
    """
    Provedor: NFE.io (consulta CPF + data de nascimento, base da Receita/Serpro).
    Confirme URL, cabeçalho de autenticação e textos de 'status' na documentação
    do provedor que você contratar — eles podem mudar.
    """
    base = os.getenv("CPF_API_URL", "https://naturalperson.api.nfe.io").rstrip("/")
    chave = os.getenv("CPF_API_KEY")
    cabecalho = os.getenv("CPF_API_HEADER", "Authorization")

    if not chave:
        raise ServicoCPFIndisponivel("CPF_API_KEY não configurada.")

    url = f"{base}/v1/naturalperson/serpro/status/{cpf}/{nascimento.isoformat()}"

    try:
        resposta = requests.get(url, headers={cabecalho: chave}, timeout=10)
    except requests.RequestException as erro:
        raise ServicoCPFIndisponivel(type(erro).__name__) from erro

    if resposta.status_code == 404:
        return ResultadoCPF(False, "CPF não encontrado ou data de nascimento não confere.")

    if resposta.status_code != 200:
        # 401/403 = chave errada; 5xx = provedor fora. Nenhum dos dois é culpa do usuário.
        raise ServicoCPFIndisponivel(f"HTTP {resposta.status_code}")

    dados = resposta.json()

    aceitas = {
        s.strip().lower()
        for s in os.getenv("CPF_SITUACOES_ACEITAS", "regular").split(",")
        if s.strip()
    }
    situacao = str(dados.get("status") or "").strip().lower()

    if situacao not in aceitas:
        return ResultadoCPF(False, "A situação cadastral deste CPF não permite o cadastro.")

    candidatos = [dados.get("name"), dados.get("socialName")]
    if not any(nomes_parecidos(nome, c) for c in candidatos if c):
        return ResultadoCPF(False, "O nome informado não confere com o cadastro do CPF.")

    return ResultadoCPF(True, nome_oficial=dados.get("name"))


def verificar_cpf(cpf, nascimento_iso, nome) -> ResultadoCPF:
    if not cpf_tem_digitos_validos(cpf):
        return ResultadoCPF(False, "CPF inválido.")

    nascimento = ler_data_nascimento(nascimento_iso)
    if nascimento is None:
        return ResultadoCPF(False, "Informe uma data de nascimento válida.")

    provedor = os.getenv("CPF_PROVIDER", "desligado").strip().lower()
    cpf = somente_digitos(cpf)

    if provedor == "desligado":
        # Só para desenvolvimento: NÃO prova que o CPF existe.
        if os.getenv("APP_ENV", "desenvolvimento") == "producao":
            raise ServicoCPFIndisponivel("CPF_PROVIDER=desligado não é permitido em produção.")
        return ResultadoCPF(True, "modo desenvolvimento")

    if provedor == "nfeio":
        return _consultar_nfeio(cpf, nascimento, str(nome or ""))

    raise ServicoCPFIndisponivel(f"CPF_PROVIDER desconhecido: {provedor}")
