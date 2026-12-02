// ==========================================
// app_sessao.js
// Pergunta ao Flask "quem está logado?" e monta o menu do topo.
// Usa textContent (nunca innerHTML) para o nome do usuário não virar HTML.
// ==========================================

async function carregarSessao() {
  const nav = document.getElementById("navUsuario");

  let usuario = null;

  try {
    const resposta = await fetch("/api/me", {
      headers: { Accept: "application/json" },
      cache: "no-store"
    });

    if (resposta.ok) {
      usuario = await resposta.json();
    }
  } catch (erro) {
    console.warn("Não foi possível consultar a sessão:", erro.message);
  }

  if (!nav) return usuario;

  nav.replaceChildren();

  if (usuario) {
    const nome = document.createElement("span");
    nome.className = "nav-usuario-nome";
    nome.textContent = usuario.nome || usuario.email;

    const botaoSair = document.createElement("button");
    botaoSair.type = "button";
    botaoSair.className = "btn btn-secundario";
    botaoSair.textContent = "Sair";

    botaoSair.addEventListener("click", async () => {
      await fetch("/api/logout", { method: "POST" });
      window.location.href = "/";
    });

    nav.append(nome, botaoSair);
  } else {
    const entrar = document.createElement("a");
    entrar.className = "btn btn-secundario";
    entrar.href = "/login.html";
    entrar.textContent = "Entrar";

    const cadastrar = document.createElement("a");
    cadastrar.className = "btn btn-secundario";
    cadastrar.href = "/cadastro.html";
    cadastrar.textContent = "Cadastrar";

    nav.append(entrar, cadastrar);
  }

  return usuario;
}

// Executa uma única vez por página; outros módulos podem aguardar o resultado.
export const sessaoPronta = carregarSessao();
