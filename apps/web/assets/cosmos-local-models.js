(function () {
  const endpoint = "/api/v1/integrations/local-models";
  let loading = false;
  let snapshot = null;
  let error = "";

  function escapeHtml(value) {
    return String(value == null ? "" : value).replace(/[&<>"']/g, function (char) {
      return ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[char];
    });
  }

  function formatBytes(value) {
    if (!Number.isFinite(Number(value)) || Number(value) <= 0) return "Tamanho não informado";
    const units = ["B", "KB", "MB", "GB", "TB"];
    let size = Number(value), index = 0;
    while (size >= 1024 && index < units.length - 1) { size /= 1024; index += 1; }
    return size.toLocaleString("pt-BR", { maximumFractionDigits: 1 }) + " " + units[index];
  }

  function render() {
    const target = document.getElementById("cosmos-local-models");
    if (!target) return;
    if (loading && !snapshot) {
      target.innerHTML = '<div class="text-3 mono" style="padding:20px;">CONSULTANDO SERVIDORES LOCAIS...</div>';
      return;
    }
    if (error && !snapshot) {
      target.innerHTML = '<div class="tag tag-err" style="padding:12px;">' + escapeHtml(error) + '</div>';
      return;
    }
    const providers = snapshot && Array.isArray(snapshot.providers) ? snapshot.providers : [];
    target.innerHTML =
      '<div class="cosmos-local-toolbar"><div><div class="mono text-accent" style="font-size:10px;letter-spacing:.1em;">EXECUÇÃO LOCAL · SEM API PAGA</div><div style="font-weight:700;margin-top:5px;">Servidores de modelos</div><div class="text-3" style="font-size:12px;margin-top:4px;">Última consulta: ' + escapeHtml(snapshot ? new Date(snapshot.checked_at).toLocaleString("pt-BR") : "—") + '</div></div><button class="btn btn-xs" type="button" data-cosmos-local-refresh ' + (loading ? "disabled" : "") + '>Atualizar</button></div>' +
      (error ? '<div class="tag tag-warn" style="padding:10px;margin:10px 0;">' + escapeHtml(error) + '</div>' : '') +
      '<div class="cosmos-local-grid">' + providers.map(function (provider) {
        const online = provider.status === "online";
        const models = Array.isArray(provider.models) ? provider.models : [];
        const running = Array.isArray(provider.running_models) ? provider.running_models : [];
        return '<article class="cosmos-local-card"><div class="cosmos-local-card-head"><div><strong>' + escapeHtml(provider.name) + '</strong><div class="mono text-3" style="font-size:10px;margin-top:4px;">' + escapeHtml(provider.base_url) + '</div></div><span class="tag ' + (online ? "tag-ok" : "") + '">' + (online ? "CONECTADO" : "NÃO ENCONTRADO") + '</span></div><p class="text-2" style="font-size:12px;line-height:1.5;">' + escapeHtml(provider.message) + '</p>' +
          (models.length ? '<div class="cosmos-local-model-list"><div class="mono text-3" style="font-size:10px;margin-bottom:7px;">MODELOS DISPONÍVEIS · ' + models.length + '</div>' + models.map(function (model) {
            const metadata = [model.parameter_size, model.quantization, formatBytes(model.size_bytes)].filter(Boolean).join(" · ");
            return '<div class="cosmos-local-model"><strong>' + escapeHtml(model.id) + '</strong><span class="text-3">' + escapeHtml(metadata || "Metadados adicionais indisponíveis") + '</span></div>';
          }).join("") + '</div>' : (online ? '<div class="text-3" style="font-size:12px;padding:10px 0;">Nenhum modelo foi anunciado pelo servidor.</div>' : '')) +
          (running.length ? '<div class="cosmos-local-running"><div class="mono text-3" style="font-size:10px;margin-bottom:7px;">CARREGADOS NA MEMÓRIA</div>' + running.map(function (model) { return '<div class="cosmos-local-model"><strong>' + escapeHtml(model.id) + '</strong><span class="text-3">' + escapeHtml(formatBytes(model.size_vram_bytes || model.size_bytes)) + '</span></div>'; }).join("") + '</div>' : '') +
          '</article>';
      }).join("") + '</div>' +
      '<div class="cosmos-local-note"><strong>Importante:</strong> esta tela detecta servidores e inventário de modelos locais. Ela não detecta automaticamente conversas ou agentes, não envia prompts e não estima tokens/custos. Para sessões reais, use um conector do host ou o gateway MCP.</div>';
  }

  async function load() {
    if (loading) return;
    loading = true;
    error = "";
    render();
    try {
      const response = await fetch(endpoint, { credentials: "same-origin", cache: "no-store" });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Não foi possível consultar os servidores locais.");
      snapshot = data;
    } catch (err) {
      error = err.message || "Falha ao consultar integrações locais.";
    } finally {
      loading = false;
      render();
    }
  }

  function addNavigationItem() {
    const nav = document.getElementById("sidebarNav");
    if (!nav || nav.querySelector("[data-cosmos-local-nav]")) return;
    const label = document.createElement("div");
    label.className = "nav-section-label";
    label.textContent = "Integrações";
    const button = document.createElement("button");
    button.className = "nav-item";
    button.type = "button";
    button.dataset.cosmosLocalNav = "";
    button.innerHTML = '<svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .34 1.88l.06.06-1.7 2.94-.08-.03a1.7 1.7 0 0 0-1.78.36l-.06.06h-3.4l-.02-.08a1.7 1.7 0 0 0-1.2-1.2l-.08-.02-2.94-1.7.03-.08a1.7 1.7 0 0 0-.36-1.78l-.06-.06v-3.4l.08-.02a1.7 1.7 0 0 0 1.2-1.2l.02-.08 1.7-2.94.08.03a1.7 1.7 0 0 0 1.78-.36l.06-.06h3.4l.02.08a1.7 1.7 0 0 0 1.2 1.2l.08.02 2.94 1.7-.03.08a1.7 1.7 0 0 0 .36 1.78l.06.06z"/></svg><span>Modelos locais</span>';
    button.addEventListener("click", function () { window.navigate("modelos-locais"); });
    nav.appendChild(label);
    nav.appendChild(button);
  }

  function view() {
    return '<section class="cosmos-page"><header class="cosmos-hero"><div class="cosmos-lockup"><img class="cosmos-brand-image" src="/assets/orchestrators/Cosmos.webp" width="48" height="48" alt="COSMOS"><div><small>INTEGRAÇÕES GRATUITAS</small><h1>Modelos locais</h1><p>Descubra runtimes de IA disponíveis neste computador.</p></div></div><span class="cosmos-version">LOCAL-FIRST · READ ONLY</span></header><div class="cosmos-notice"><b>Sem assinatura ou chave de API.</b> O COSMOS consulta somente serviços locais conhecidos. Para usar modelos, instale e inicie um runtime compatível no próprio computador.</div><div id="cosmos-local-models" class="cosmos-local-models"></div></section>';
  }

  const originalSidebar = window.renderSidebar;
  const originalRender = window.renderAll;
  const originalNavigate = window.navigate;
  if (!originalSidebar || !originalRender || !originalNavigate) return;

  window.renderSidebar = function () {
    originalSidebar.apply(this, arguments);
    addNavigationItem();
    const button = document.querySelector("[data-cosmos-local-nav]");
    if (button) button.classList.toggle("active", typeof STATE !== "undefined" && STATE.route === "modelos-locais");
  };

  window.renderAll = function () {
    if (typeof STATE !== "undefined" && STATE.route === "modelos-locais") {
      window.renderSidebar();
      if (window.updateNotifBadge) window.updateNotifBadge();
      const container = document.getElementById("viewContainer");
      if (container) {
        container.innerHTML = view();
        load();
      }
      return;
    }
    return originalRender.apply(this, arguments);
  };

  window.navigate = function (route) {
    if (route === "modelos-locais") {
      STATE.route = route;
      if (window.closeDrawer) window.closeDrawer();
      const title = document.getElementById("topbarTitle");
      if (title) title.textContent = "MODELOS LOCAIS";
      return window.renderAll();
    }
    return originalNavigate.apply(this, arguments);
  };

  document.addEventListener("click", function (event) {
    if (event.target.closest("[data-cosmos-local-refresh]")) load();
  });

  window.renderSidebar();
})();
