
import { obterLocalizacao } from "./app.js";
import { sessaoPronta } from "./app_sessao.js";

const MAX_IMAGENS = 3;
const MAX_BYTES = 5 * 1024 * 1024;
const TIPOS_ACEITOS = ["image/jpeg", "image/png", "image/webp"];

let imagensSelecionadas = [];
let enviando = false;


// ==========================================
// 1. ENVIO DOS DADOS AO FLASK
// ==========================================

async function enviarDados(formData) {
  const resposta = await fetch("/api/reclamacao", {
    method: "POST",
    body: formData
  });

  const resultado = await resposta.json().catch(() => ({}));

  if (resposta.status === 401) {
    const voltar = encodeURIComponent("/reclame_aqui.html");
    window.location.href = `/login.html?next=${voltar}`;

    throw new Error(
      "Sua sessão expirou. Entre novamente para continuar."
    );
  }

  if (resposta.status === 403) {
    throw new Error(
      resultado.mensagem ||
      "Seu e-mail precisa estar confirmado para registrar ocorrências."
    );
  }

  if (!resposta.ok) {
    throw new Error(
      resultado.mensagem ||
      resultado.erro ||
      `Erro no servidor: ${resposta.status}`
    );
  }

  return resultado;
}


// ==========================================
// 2. MENSAGENS DO FORMULÁRIO
// ==========================================

function mostrarMensagem(mensagem, tipo = "erro") {
  const elemento = document.getElementById("mensagemFormulario");

  if (elemento) {
    elemento.textContent = mensagem;
    elemento.dataset.tipo = tipo;
  } else {
    alert(mensagem);
  }
}


// ==========================================
// 3. PRÉVIA DAS IMAGENS
// ==========================================

function desenharPrevias() {
  const area = document.getElementById("previasImagens");

  if (!area) return;

  area.querySelectorAll("img").forEach((img) => {
    if (img.src.startsWith("blob:")) {
      URL.revokeObjectURL(img.src);
    }
  });

  area.replaceChildren();

  imagensSelecionadas.forEach((arquivo, indice) => {
    const figura = document.createElement("figure");
    figura.className = "previa";

    const img = document.createElement("img");
    img.src = URL.createObjectURL(arquivo);
    img.alt = `Prévia da imagem ${indice + 1}`;

    const remover = document.createElement("button");
    remover.type = "button";
    remover.className = "previa-remover";
    remover.textContent = "Remover";

    remover.addEventListener("click", () => {
      imagensSelecionadas.splice(indice, 1);
      desenharPrevias();
    });

    figura.append(img, remover);
    area.append(figura);
  });
}


function aoEscolherImagens(evento) {
  const entrada = evento.currentTarget;

  for (const arquivo of Array.from(entrada.files)) {
    if (imagensSelecionadas.length >= MAX_IMAGENS) {
      mostrarMensagem(
        `Você pode enviar no máximo ${MAX_IMAGENS} imagens.`,
        "erro"
      );
      break;
    }

    if (!TIPOS_ACEITOS.includes(arquivo.type)) {
      mostrarMensagem(
        `"${arquivo.name}" não é JPG, PNG ou WebP.`,
        "erro"
      );
      continue;
    }

    if (arquivo.size > MAX_BYTES) {
      mostrarMensagem(
        `"${arquivo.name}" passa de 5 MB.`,
        "erro"
      );
      continue;
    }

    imagensSelecionadas.push(arquivo);
  }

  entrada.value = "";
  desenharPrevias();
}


// ==========================================
// 4. LIMPEZA DO FORMULÁRIO
// ==========================================

function limparFormulario(formulario) {
  formulario.reset();

  imagensSelecionadas = [];
  desenharPrevias();

  const entradaImagens = document.getElementById("imagens");

  if (entradaImagens) {
    entradaImagens.value = "";
  }
}


// ==========================================
// 5. PROCESSAMENTO DO FORMULÁRIO
// ==========================================

async function receberDados(evento) {
  evento.preventDefault();

  if (enviando) return;

  const formulario = evento.currentTarget;

  const botaoEnviar = formulario.querySelector(
    'button[type="submit"]'
  );

  try {
    const descricao = document.getElementById("reclamacao");
    const categoria = document.getElementById("categoria_id");
    const urgencia = document.getElementById("nivel_urgencia");

    if (!descricao || !categoria || !urgencia) {
      throw new Error(
        "Não foi possível localizar todos os campos do formulário."
      );
    }

    const textoDescricao = descricao.value.trim();
    const categoriaId = Number(categoria.value);
    const nivelUrgencia = Number(urgencia.value);

    if (textoDescricao.length < 10 || textoDescricao.length > 5000) {
      throw new Error(
        "A descrição deve ter entre 10 e 5000 caracteres."
      );
    }

    if (!Number.isInteger(categoriaId) || categoriaId < 1) {
      throw new Error("Selecione uma categoria válida.");
    }

    if (
      !Number.isInteger(nivelUrgencia) ||
      nivelUrgencia < 1 ||
      nivelUrgencia > 5
    ) {
      throw new Error(
        "Selecione um nível de urgência entre 1 e 5."
      );
    }

    enviando = true;

    if (botaoEnviar) {
      botaoEnviar.disabled = true;
      botaoEnviar.textContent = "Obtendo localização...";
    }

    mostrarMensagem(
      "Obtendo sua localização...",
      "aviso"
    );

    const localizacao = await obterLocalizacao();

    if (!localizacao) {
      throw new Error(
        "Não foi possível obter sua localização."
      );
    }

    if (botaoEnviar) {
      botaoEnviar.textContent = "Enviando ocorrência...";
    }

    mostrarMensagem(
      "Enviando sua ocorrência. Aguarde...",
      "aviso"
    );

    const dados = new FormData();

    dados.append("descricao", textoDescricao);
    dados.append("latitude", localizacao.latitude);
    dados.append("longitude", localizacao.longitude);
    dados.append("precisao_metros", localizacao.precisao ?? "");
    dados.append("categoria_id", categoriaId);
    dados.append("nivel_urgencia", nivelUrgencia);

    imagensSelecionadas.forEach((arquivo) => {
      dados.append("imagens", arquivo);
    });

    const resultado = await enviarDados(dados);

    const protocolo = resultado?.dados?.protocolo;

    if (!protocolo) {
      throw new Error(
        "A ocorrência foi enviada, mas o servidor não retornou o protocolo. Consulte o mapa antes de tentar enviar novamente."
      );
    }

    console.log("Ocorrência registrada:", resultado);

    limparFormulario(formulario);

    mostrarMensagem(
      `Ocorrência publicada com sucesso! Seu protocolo é ${protocolo}. Ela já está disponível no mapa. Redirecionando...`,
      "sucesso"
    );

    if (botaoEnviar) {
      botaoEnviar.textContent = "Ocorrência publicada!";
    }

    setTimeout(() => {
      window.location.href = "/";
    }, 4000);

  } catch (erro) {
    console.error(
      "Erro ao registrar ocorrência:",
      erro
    );

    mostrarMensagem(
      erro.message || "Não foi possível registrar sua ocorrência.",
      "erro"
    );

  } finally {
    enviando = false;

    if (botaoEnviar) {
      botaoEnviar.disabled = false;
      botaoEnviar.textContent = "Enviar reclamação";
    }
  }
}


// ==========================================
// 6. INICIALIZAÇÃO
// ==========================================

const formulario = document.getElementById("meuFormulario");

if (formulario) {
  formulario.addEventListener("submit", receberDados);

  const entradaImagens = document.getElementById("imagens");

  if (entradaImagens) {
    entradaImagens.addEventListener(
      "change",
      aoEscolherImagens
    );
  }

  sessaoPronta
    .then((usuario) => {
      const campos = document.getElementById("camposFormulario");
      const aviso = document.getElementById("avisoLogin");

      if (usuario && usuario.verificado) {
        return;
      }

      if (campos) {
        campos.disabled = true;
      }

      if (aviso) {
        aviso.hidden = false;

        const voltar = encodeURIComponent(
          "/reclame_aqui.html"
        );

        const linkEntrar = document.getElementById("linkEntrar");
        const linkCadastrar = document.getElementById("linkCadastrar");

        if (linkEntrar) {
          linkEntrar.href = `/login.html?next=${voltar}`;
        }

        if (linkCadastrar) {
          linkCadastrar.href = `/cadastro.html?next=${voltar}`;
        }
      }
    })
    .catch((erro) => {
      console.error("Erro ao verificar sessão:", erro);
    });
}
