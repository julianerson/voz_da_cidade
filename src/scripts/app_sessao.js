// ==========================================
// app_sessao.js
// Consulta a sessão do Flask e monta o menu do topo.
// O botão de relatórios aparece somente para administradores.
// A autorização real é sempre validada pelo backend.
// ==========================================

function criarElemento(tag, classe, texto) {
  const elemento = document.createElement(tag);

  if (classe) {
    elemento.className = classe;
  }

  if (texto !== undefined) {
    elemento.textContent = texto;
  }

  return elemento;
}

async function gerarRelatorio(botao, status, linkDownload) {
  botao.disabled = true;
  botao.textContent = "Gerando relatório...";
  status.textContent = "Solicitando a geração do relatório mensal...";
  status.dataset.tipo = "aguardando";

  linkDownload.hidden = true;
  linkDownload.removeAttribute("href");

  try {
    const resposta = await fetch("/api/relatorios/gerar", {
      method: "POST",
      headers: {
        Accept: "application/json"
      },
      cache: "no-store"
    });

    const dados = await resposta.json().catch(() => ({}));

    if (!resposta.ok) {
      throw new Error(
        dados.mensagem || "Não foi possível gerar o relatório."
      );
    }

    status.textContent = dados.mensagem || "Relatório pronto.";
    status.dataset.tipo = "sucesso";

    if (dados.download_url) {
      linkDownload.href = dados.download_url;
      linkDownload.hidden = false;
    }

  } catch (erro) {
    console.error("Erro ao gerar relatório:", erro);

    status.textContent =
      erro.message || "Ocorreu um erro ao gerar o relatório.";

    status.dataset.tipo = "erro";

  } finally {
    botao.disabled = false;
    botao.textContent = "Gerar relatório mensal";
  }
}

function criarAreaRelatorios() {
  const area = criarElemento("span", "nav-relatorios");

  const botao = criarElemento(
    "button",
    "btn btn-secundario btn-relatorio",
    "Gerar relatório mensal"
  );

  botao.type = "button";

  const linkDownload = criarElemento(
    "a",
    "btn btn-secundario link-relatorio",
    "Baixar relatório"
  );

  linkDownload.hidden = true;

  const status = criarElemento("span", "status-relatorio");

  status.setAttribute("role", "status");
  status.setAttribute("aria-live", "polite");

  botao.addEventListener("click", () => {
    gerarRelatorio(botao, status, linkDownload);
  });

  area.append(botao, linkDownload, status);

  return area;
}

async function carregarSessao() {
  const nav = document.getElementById("navUsuario");

  let usuario = null;

  try {
    const resposta = await fetch("/api/me", {
      headers: {
        Accept: "application/json"
      },
      cache: "no-store"
    });

    if (resposta.ok) {
      usuario = await resposta.json();
    }

  } catch (erro) {
    console.warn(
      "Não foi possível consultar a sessão:",
      erro.message
    );
  }

  if (!nav) {
    return usuario;
  }

  nav.replaceChildren();

  if (usuario) {
    const nome = criarElemento(
      "span",
      "nav-usuario-nome",
      usuario.nome || usuario.email
    );

    // O botão só aparece quando o Flask informa que o usuário é admin.
    if (usuario.administrador === true) {
      nav.append(criarAreaRelatorios());
    }

    const botaoSair = criarElemento(
      "button",
      "btn btn-secundario",
      "Sair"
    );

    botaoSair.type = "button";

    botaoSair.addEventListener("click", async () => {
      botaoSair.disabled = true;

      try {
        await fetch("/api/logout", {
          method: "POST",
          headers: {
            Accept: "application/json"
          }
        });

      } finally {
        window.location.href = "/";
      }
    });

    nav.prepend(nome);
    nav.append(botaoSair);

  } else {
    const entrar = criarElemento(
      "a",
      "btn btn-secundario",
      "Entrar"
    );

    entrar.href = "/login.html";

    const cadastrar = criarElemento(
      "a",
      "btn btn-secundario",
      "Cadastrar"
    );

    cadastrar.href = "/cadastro.html";

    nav.append(entrar, cadastrar);
  }

  return usuario;
}

// Outros módulos podem aguardar o resultado desta consulta.
export const sessaoPronta = carregarSessao();