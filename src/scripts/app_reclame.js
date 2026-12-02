
import { obterLocalizacao } from "./app.js";
import { sessaoPronta } from "./app_sessao.js";

const MAX_IMAGENS = 3;
const MAX_BYTES = 5 * 1024 * 1024;
const TIPOS_ACEITOS = ["image/jpeg", "image/png", "image/webp"];

// Imagens escolhidas (o <input type="file"> é "zerado" a cada escolha,
// então guardamos a lista aqui para poder remover uma por uma).
let imagensSelecionadas = [];


// ==========================================
// 1. ENVIO DOS DADOS AO FLASK
// ==========================================

async function enviarDados(formData) {
  // IMPORTANTE: com FormData NÃO se define Content-Type.
  // O navegador coloca "multipart/form-data; boundary=..." sozinho.
  const resposta = await fetch("/api/reclamacao", {
    method: "POST",
    body: formData
  });

  const resultado = await resposta.json().catch(() => ({}));

  if (resposta.status === 401) {
    const voltar = encodeURIComponent("/reclame_aqui.html");
    window.location.href = `/login.html?next=${voltar}`;
    throw new Error("Sua sessão expirou. Entre novamente.");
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

  // Libera as URLs temporárias antigas (evita vazamento de memória).
  area.querySelectorAll("img").forEach((img) => URL.revokeObjectURL(img.src));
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
      mostrarMensagem(`Você pode enviar no máximo ${MAX_IMAGENS} imagens.`, "erro");
      break;
    }

    if (!TIPOS_ACEITOS.includes(arquivo.type)) {
      mostrarMensagem(`"${arquivo.name}" não é JPG, PNG ou WebP.`, "erro");
      continue;
    }

    if (arquivo.size > MAX_BYTES) {
      mostrarMensagem(`"${arquivo.name}" passa de 5 MB.`, "erro");
      continue;
    }

    imagensSelecionadas.push(arquivo);
  }

  entrada.value = "";   // permite escolher o mesmo arquivo de novo
  desenharPrevias();
}


// ==========================================
// 4. PROCESSAMENTO DO FORMULÁRIO
// ==========================================

async function receberDados(evento) {
  evento.preventDefault();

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

    const categoriaId = Number(categoria.value);
    const nivelUrgencia = Number(urgencia.value);

    if (descricao.value.trim().length < 10) {
      throw new Error("A descrição deve ter pelo menos 10 caracteres.");
    }

    if (!Number.isInteger(categoriaId) || categoriaId < 1) {
      throw new Error("Selecione uma categoria válida.");
    }

    if (
      !Number.isInteger(nivelUrgencia) ||
      nivelUrgencia < 1 ||
      nivelUrgencia > 5
    ) {
      throw new Error("Selecione um nível de urgência entre 1 e 5.");
    }

    if (botaoEnviar) {
      botaoEnviar.disabled = true;
      botaoEnviar.textContent = "Obtendo localização...";
    }

    mostrarMensagem("Obtendo sua localização...", "aviso");

    const localizacao = await obterLocalizacao();

    if (botaoEnviar) {
      botaoEnviar.textContent = "Enviando ocorrência...";
    }

    // Monta o corpo multipart: textos + arquivos.
    const dados = new FormData();
    dados.append("descricao", descricao.value.trim());
    dados.append("latitude", localizacao.latitude);
    dados.append("longitude", localizacao.longitude);
    dados.append("precisao_metros", localizacao.precisao);
    dados.append("categoria_id", categoriaId);
    dados.append("nivel_urgencia", nivelUrgencia);

    imagensSelecionadas.forEach((arquivo) => dados.append("imagens", arquivo));

    const resultado = await enviarDados(dados);

    console.log("Ocorrência registrada:", resultado);

    mostrarMensagem(
      "Ocorrência registrada com sucesso! Ela aparecerá no mapa depois de analisada. Redirecionando...",
      "sucesso"
    );

    // Dá tempo de ler a mensagem antes de voltar ao mapa.
    setTimeout(() => { window.location.href = "/"; }, 1800);

  } catch (erro) {
    console.error("Erro ao registrar ocorrência:", erro);

    mostrarMensagem(
      erro.message || "Não foi possível registrar sua ocorrência.",
      "erro"
    );

    if (botaoEnviar) {
      botaoEnviar.disabled = false;
      botaoEnviar.textContent = "Enviar reclamação";
    }
  }
}


// ==========================================
// 5. INICIALIZAÇÃO
// ==========================================

const formulario = document.getElementById("meuFormulario");

if (formulario) {
  formulario.addEventListener("submit", receberDados);

  const entradaImagens = document.getElementById("imagens");
  if (entradaImagens) {
    entradaImagens.addEventListener("change", aoEscolherImagens);
  }

  // Só quem está logado e verificado pode preencher.
  sessaoPronta.then((usuario) => {
    const campos = document.getElementById("camposFormulario");
    const aviso = document.getElementById("avisoLogin");

    if (usuario && usuario.verificado) return;

    if (campos) campos.disabled = true;

    if (aviso) {
      aviso.hidden = false;

      const voltar = encodeURIComponent("/reclame_aqui.html");
      document.getElementById("linkEntrar").href = `/login.html?next=${voltar}`;
      document.getElementById("linkCadastrar").href = `/cadastro.html?next=${voltar}`;
    }
  });
}
