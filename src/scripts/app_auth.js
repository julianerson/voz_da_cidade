// ==========================================
// app_auth.js
// Cadastro (com CPF) e login. As regras de verdade
// ficam no servidor; aqui é só conforto para o usuário.
// ==========================================

function mostrarMensagem(texto, tipo = "erro") {
  const el = document.getElementById("mensagemFormulario");
  if (!el) return;
  el.textContent = texto;
  el.dataset.tipo = tipo;
}

async function enviarJSON(url, corpo) {
  const resposta = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(corpo)
  });

  const resultado = await resposta.json().catch(() => ({}));

  if (!resposta.ok) {
    throw new Error(resultado.mensagem || `Erro no servidor: ${resposta.status}`);
  }

  return resultado;
}

// ------------------------------------------
// CPF: máscara e conferência dos dígitos
// ------------------------------------------

function mascararCPF(valor) {
  return valor
    .replace(/\D/g, "")
    .slice(0, 11)
    .replace(/(\d{3})(\d)/, "$1.$2")
    .replace(/(\d{3})(\d)/, "$1.$2")
    .replace(/(\d{3})(\d{1,2})$/, "$1-$2");
}

function cpfTemDigitosValidos(cpf) {
  const d = cpf.replace(/\D/g, "");

  if (d.length !== 11 || /^(\d)\1{10}$/.test(d)) return false;

  for (const posicao of [9, 10]) {
    let soma = 0;
    for (let i = 0; i < posicao; i++) {
      soma += Number(d[i]) * (posicao + 1 - i);
    }
    const digito = ((soma * 10) % 11) % 10;
    if (digito !== Number(d[posicao])) return false;
  }

  return true;
}

// Só aceita voltar para um caminho DO PRÓPRIO SITE (evita "open redirect").
function destinoSeguro() {
  const next = new URLSearchParams(window.location.search).get("next");
  return next && next.startsWith("/") && !next.startsWith("//") ? next : "/";
}

// ------------------------------------------
// Cadastro
// ------------------------------------------

const formCadastro = document.getElementById("formCadastro");

if (formCadastro) {
  const campoCPF = document.getElementById("cpf");

  campoCPF.addEventListener("input", () => {
    campoCPF.value = mascararCPF(campoCPF.value);
  });

  formCadastro.addEventListener("submit", async (evento) => {
    evento.preventDefault();

    const botao = formCadastro.querySelector('button[type="submit"]');

    const dados = {
      nome: document.getElementById("nome").value.trim(),
      email: document.getElementById("email").value.trim(),
      cpf: campoCPF.value,
      data_nascimento: document.getElementById("data_nascimento").value,
      senha: document.getElementById("senha").value,
      consentimento: document.getElementById("consentimento").checked
    };

    try {
      if (!dados.nome) throw new Error("Informe seu nome completo.");
      if (!dados.email) throw new Error("Informe seu e-mail.");
      if (!cpfTemDigitosValidos(dados.cpf)) throw new Error("CPF inválido.");
      if (!dados.data_nascimento) throw new Error("Informe sua data de nascimento.");
      if (dados.senha.length < 8) throw new Error("A senha deve ter pelo menos 8 caracteres.");
      if (dados.senha !== document.getElementById("senha2").value) {
        throw new Error("As senhas não conferem.");
      }
      if (!dados.consentimento) {
        throw new Error("Autorize o uso do CPF para continuar.");
      }

      botao.disabled = true;
      botao.textContent = "Verificando CPF...";
      mostrarMensagem("Verificando seus dados, aguarde...", "aviso");

      await enviarJSON("/api/cadastro", dados);

      // Já faz o login em seguida, para o usuário não precisar digitar tudo de novo.
      await enviarJSON("/api/login", { email: dados.email, senha: dados.senha });

      mostrarMensagem("Conta criada! Redirecionando...", "sucesso");
      setTimeout(() => { window.location.href = destinoSeguro(); }, 900);

    } catch (erro) {
      mostrarMensagem(erro.message || "Não foi possível criar a conta.", "erro");
      botao.disabled = false;
      botao.textContent = "Criar conta";
    }
  });
}

// ------------------------------------------
// Login
// ------------------------------------------

const formLogin = document.getElementById("formLogin");

if (formLogin) {
  formLogin.addEventListener("submit", async (evento) => {
    evento.preventDefault();

    const botao = formLogin.querySelector('button[type="submit"]');

    try {
      botao.disabled = true;
      botao.textContent = "Entrando...";

      await enviarJSON("/api/login", {
        email: document.getElementById("email").value.trim(),
        senha: document.getElementById("senha").value
      });

      window.location.href = destinoSeguro();

    } catch (erro) {
      mostrarMensagem(erro.message || "Não foi possível entrar.", "erro");
      botao.disabled = false;
      botao.textContent = "Entrar";
    }
  });
}
