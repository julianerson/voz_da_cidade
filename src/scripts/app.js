// ==========================================
// 1. CONFIGURAÇÕES
// ==========================================

const API_OCORRENCIAS = "/api/reclamacoes";
const INTERVALO_ATUALIZACAO = 30000;

const CORES_URGENCIA = {
  1: "#22c55e",
  2: "#eab308",
  3: "#f97316",
  4: "#ef4444",
  5: "#991b1b"
};

const NOMES_URGENCIA = {
  1: "Muito baixa",
  2: "Baixa",
  3: "Moderada",
  4: "Alta",
  5: "Crítica"
};


// ==========================================
// 2. OBTENÇÃO DA LOCALIZAÇÃO
// ==========================================

function obterLocalizacao() {
  return new Promise((resolve, reject) => {
    if (!("geolocation" in navigator)) {
      reject(
        new Error("Geolocalização não é suportada por este navegador.")
      );
      return;
    }

    navigator.geolocation.getCurrentPosition(
      (position) => {
        resolve({
          latitude: position.coords.latitude,
          longitude: position.coords.longitude,
          precisao: position.coords.accuracy
        });
      },
      (error) => {
        console.error("Erro ao obter localização:", error.message);
        reject(error);
      },
      {
        enableHighAccuracy: true,
        timeout: 15000,
        maximumAge: 0
      }
    );
  });
}


// ==========================================
// 3. PROTEÇÃO CONTRA HTML INDESEJADO
// ==========================================

function escaparHTML(valor) {
  return String(valor ?? "").replace(/[&<>"']/g, (caractere) => {
    const entidades = {
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#039;"
    };

    return entidades[caractere];
  });
}


// ==========================================
// 4. MARCADOR DE URGÊNCIA
// ==========================================

function obterCorUrgencia(nivel) {
  return CORES_URGENCIA[nivel] || "#64748b";
}

function criarMarcadorOcorrencia(ponto) {
  const urgencia = Number(ponto.nivel_urgencia);

  const cor = obterCorUrgencia(urgencia);

  const categoria = escaparHTML(
    ponto.categoria || "Ocorrência"
  );

  const descricao = escaparHTML(
    ponto.descricao || "Sem descrição."
  );

  const status = escaparHTML(
    ponto.status || "Não informado"
  );

  const nomeUrgencia = escaparHTML(
    NOMES_URGENCIA[urgencia] || "Não informada"
  );

  // Fotos da ocorrência (URLs vindas do servidor; mesmo assim escapamos
  // e só aceitamos http/https).
  const fotos = (Array.isArray(ponto.imagens) ? ponto.imagens : [])
    .filter((url) => /^https?:\/\//i.test(String(url)))
    .map((url) => {
      const segura = escaparHTML(url);
      return `<a href="${segura}" target="_blank" rel="noopener noreferrer">` +
             `<img class="popup-foto" src="${segura}" alt="Foto da ocorrência" loading="lazy"></a>`;
    })
    .join("");

  return L.circleMarker(
    [ponto.latitude, ponto.longitude],
    {
      radius: 9,
      color: "#ffffff",
      weight: 2,
      fillColor: cor,
      fillOpacity: 0.95
    }
  ).bindPopup(`
    <div>
      <strong>${categoria}</strong>

      <p>${descricao}</p>

      ${fotos ? `<div class="popup-fotos">${fotos}</div>` : ""}

      <hr>

      <small>
        <strong>Urgência:</strong> ${nomeUrgencia}<br>
        <strong>Status:</strong> ${status}
      </small>
    </div>
  `);
}


// ==========================================
// 5. INICIALIZAÇÃO DO MAPA
// ==========================================

async function inicializarMapa() {
  const elementoMapa = document.getElementById("mapa");

  if (!elementoMapa) return;

  if (typeof L === "undefined") {
    console.error("Leaflet não foi carregado.");
    return;
  }

  // Evita inicializar o mesmo mapa duas vezes.
  if (elementoMapa.dataset.mapaInicializado === "true") {
    return;
  }

  elementoMapa.dataset.mapaInicializado = "true";

  let mapa;
  let localizacao = null;

  // ------------------------------------------
  // LOCALIZAÇÃO DO USUÁRIO
  // ------------------------------------------

  try {
    localizacao = await obterLocalizacao();

    mapa = L.map(elementoMapa).setView(
      [localizacao.latitude, localizacao.longitude],
      14
    );

    // Marcador da localização atual.
    L.circleMarker(
      [localizacao.latitude, localizacao.longitude],
      {
        radius: 8,
        color: "#ffffff",
        weight: 3,
        fillColor: "#2563eb",
        fillOpacity: 1
      }
    )
      .addTo(mapa)
      .bindPopup("Sua localização atual.");

    // Representação da precisão do GPS.
    if (
      Number.isFinite(localizacao.precisao) &&
      localizacao.precisao > 0
    ) {
      L.circle(
        [localizacao.latitude, localizacao.longitude],
        {
          radius: localizacao.precisao,
          color: "#2563eb",
          weight: 1,
          fillColor: "#3b82f6",
          fillOpacity: 0.08
        }
      ).addTo(mapa);
    }

  } catch (erro) {
    console.warn(
      "GPS indisponível. Utilizando posição padrão.",
      erro.message
    );

    mapa = L.map(elementoMapa).setView(
      [-19.8749, -43.9233],
      13
    );
  }

  // ------------------------------------------
  // OPENSTREETMAP
  // ------------------------------------------

  L.tileLayer(
    "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
    {
      maxZoom: 19,
      attribution: "&copy; OpenStreetMap"
    }
  ).addTo(mapa);


  // ==========================================
  // 6. CAMADA DAS OCORRÊNCIAS
  // ==========================================

  const camadaOcorrencias = L.layerGroup().addTo(mapa);

  let buscandoOcorrencias = false;

  async function carregarOcorrencias() {
    // Impede consultas simultâneas.
    if (buscandoOcorrencias) return;

    buscandoOcorrencias = true;

    try {
      const resposta = await fetch(API_OCORRENCIAS, {
        method: "GET",
        headers: {
          "Accept": "application/json"
        },
        cache: "no-store"
      });

      if (!resposta.ok) {
        throw new Error(
          `Erro na API: HTTP ${resposta.status}`
        );
      }

      const ocorrencias = await resposta.json();

      if (!Array.isArray(ocorrencias)) {
        throw new Error(
          "A API retornou um formato de dados inválido."
        );
      }

      // Remove os marcadores antigos somente
      // depois de receber uma resposta válida.
      camadaOcorrencias.clearLayers();

      let totalMarcadores = 0;

      for (const ponto of ocorrencias) {
        const latitude = Number(ponto.latitude);
        const longitude = Number(ponto.longitude);

        if (
          !Number.isFinite(latitude) ||
          !Number.isFinite(longitude) ||
          latitude < -90 ||
          latitude > 90 ||
          longitude < -180 ||
          longitude > 180
        ) {
          continue;
        }

        criarMarcadorOcorrencia(ponto)
          .addTo(camadaOcorrencias);

        totalMarcadores++;
      }

      console.info(
        `[MAPA] ${totalMarcadores} ocorrência(s) carregada(s).`
      );

    } catch (erro) {
      console.error(
        "Erro ao carregar ocorrências:",
        erro.message
      );

    } finally {
      buscandoOcorrencias = false;
    }
  }


  // ==========================================
  // 7. ATUALIZAÇÃO AUTOMÁTICA
  // ==========================================

  // Primeira consulta.
  await carregarOcorrencias();

  // Atualiza os marcadores a cada 30 segundos.
  setInterval(
    carregarOcorrencias,
    INTERVALO_ATUALIZACAO
  );

  console.info("[MAPA] Inicialização concluída.");
}


// ==========================================
// 8. EXECUÇÃO AUTOMÁTICA
// ==========================================

if (document.getElementById("mapa")) {
  inicializarMapa();
}


// ==========================================
// 9. EXPORTAÇÃO
// ==========================================

export { obterLocalizacao };
