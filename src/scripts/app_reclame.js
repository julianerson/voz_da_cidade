
import { obterLocalizacao } from "./app.js";

// ==========================================
// 1. ENVIO DOS DADOS AO FLASK
// ==========================================

async function enviarDados(dadosParaEnviar) {
  const resposta = await fetch("/api/reclamacao", {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify(dadosParaEnviar)
  });

  const resultado = await resposta.json().catch(() => ({}));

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
// 3. PROCESSAMENTO DO FORMULÁRIO
// ==========================================

async function receberDados(evento) {
  evento.preventDefault();

  const formulario = evento.currentTarget;
  const botaoEnviar = formulario.querySelector(
    'button[type="submit"]'
  );

  try {
    // Captura os campos.
    const nome = document.getElementById("nome");
    const email = document.getElementById("email");
    const descricao = document.getElementById("reclamacao");
    const categoria = document.getElementById("categoria_id");
    const urgencia = document.getElementById("nivel_urgencia");

    // Verifica se os campos necessários existem.
    if (!nome || !email || !descricao || !categoria || !urgencia) {
      throw new Error(
        "Não foi possível localizar todos os campos do formulário."
      );
    }

    // Converte os valores numéricos.
    const categoriaId = Number(categoria.value);
    const nivelUrgencia = Number(urgencia.value);

    // Validações básicas.
    if (!nome.value.trim()) {
      throw new Error("Informe seu nome.");
    }

    if (!email.value.trim()) {
      throw new Error("Informe seu e-mail.");
    }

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

    // Impede múltiplos envios.
    if (botaoEnviar) {
      botaoEnviar.disabled = true;
      botaoEnviar.textContent = "Obtendo localização...";
    }

    mostrarMensagem("Obtendo sua localização...", "aviso");

    // Obtém as coordenadas do GPS.
    const localizacao = await obterLocalizacao();

    if (botaoEnviar) {
      botaoEnviar.textContent = "Enviando ocorrência...";
    }

    // Monta os dados para o Flask.
    const dados = {
      nome: nome.value.trim(),
      email: email.value.trim(),
      descricao: descricao.value.trim(),

      latitude: localizacao.latitude,
      longitude: localizacao.longitude,
      precisao_metros: localizacao.precisao,

      categoria_id: categoriaId,
      nivel_urgencia: nivelUrgencia
    };

    // Envia ao Flask.
    const resultado = await enviarDados(dados);

    console.log("Ocorrência registrada:", resultado);

    mostrarMensagem(
      "Ocorrência registrada com sucesso! Redirecionando...",
      "sucesso"
    );

    // Volta ao mapa após a confirmação.
    window.location.href = "/";

  } catch (erro) {
    console.error("Erro ao registrar ocorrência:", erro);

    mostrarMensagem(
      erro.message || "Não foi possível registrar sua ocorrência.",
      "erro"
    );

    // Libera o botão para uma nova tentativa.
    if (botaoEnviar) {
      botaoEnviar.disabled = false;
      botaoEnviar.textContent = "Enviar reclamação";
    }
  }
}


// ==========================================
// 4. INICIALIZAÇÃO
// ==========================================

const formulario = document.getElementById("meuFormulario");

if (formulario) {
  formulario.addEventListener("submit", receberDados);
}
