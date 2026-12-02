// ==========================================
// app_auth.js
// Cadastro sem CPF e login. As regras de verdade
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
  formCadastro.addEventListener("submit", async (evento) => {
    evento.preventDefault();

    const botao = formCadastro.querySelector('button[type="submit"]');

    const dados = {
      nome: document.getElementById("nome").value.trim(),
      email: document.getElementById("email").value.trim(),
      senha: document.getElementById("senha").value
    };

    try {
      if (!dados.nome) throw new Error("Informe seu nome completo.");
      if (!dados.email) throw new Error("Informe seu e-mail.");
      if (dados.senha.length < 8) throw new Error("A senha deve ter pelo menos 8 caracteres.");
      if (dados.senha !== document.getElementById("senha2").value) {
        throw new Error("As senhas não conferem.");
      }
      botao.disabled = true;
      botao.textContent = "Enviando confirmação...";
      mostrarMensagem("Criando sua conta e enviando o e-mail de confirmação...", "aviso");

      const resultado = await enviarJSON("/api/cadastro", dados);

      mostrarMensagem(resultado.mensagem || "Confira seu e-mail para confirmar a conta.", "sucesso");
      botao.disabled = false;
      botao.textContent = "Criar conta";
      formCadastro.reset();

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
