(function () {
  const endpoint = "/api/v1/sessions";
  let rows = [];
  let loading = false;
  let error = "";

  function escapeHtml(value) {
    return String(value == null ? "" : value).replace(/[&<>"']/g, function (char) {
      return ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[char];
    });
  }

  function formatDate(value) {
    if (!value) return "—";
    const date = new Date(value);
    return Number.isNaN(date.getTime()) ? "Data indisponível" : date.toLocaleString("pt-BR");
  }

  function tokenUsageMarkup(session) {
    const usage = session.usage || {};
    const fields = [
      ["Entrada", usage.input_tokens],
      ["Saída", usage.output_tokens],
      ["Raciocínio", usage.reasoning_tokens],
      ["Cache leitura", usage.cache_read_tokens],
      ["Cache escrita", usage.cache_write_tokens]
    ];
    const reported = fields.filter(function (field) {
      return field[1] != null && Number.isFinite(Number(field[1])) && Number(field[1]) >= 0;
    });
    if (!reported.length) return "—";

    const total = reported.reduce(function (sum, field) { return sum + Number(field[1]); }, 0);
    const partial = reported.length !== fields.length;
    return '<div class="text-3" style="font-size:9px;">Soma dos campos</div>' +
      '<div class="mono">' + total.toLocaleString("pt-BR") +
      (partial ? '<span class="text-3" style="font-size:9px;"> · parcial</span>' : '') +
      '</div><div class="text-3" style="font-size:9px;line-height:1.5;margin-top:3px;">' +
      fields.map(function (field) {
        const shortLabel = {
          "Entrada": "E",
          "Saída": "S",
          "Raciocínio": "R",
          "Cache leitura": "CL",
          "Cache escrita": "CE"
        }[field[0]];
        return shortLabel + " " + (field[1] == null ? "—" : Number(field[1]).toLocaleString("pt-BR"));
      }).join(" · ") + '</div>';
  }

  function statusTag(status) {
    const map = {
      active: ["tag-ok", "ATIVA"],
      idle: ["tag-warn", "OCIOSA"],
      completed: ["", "ENCERRADA"],
      unknown: ["", "DESCONHECIDA"]
    };
    const item = map[status] || ["", String(status || "unknown").toUpperCase()];
    return '<span class="tag ' + item[0] + '">' + item[1] + "</span>";
  }

  function addNavigationItem() {
    const nav = document.getElementById("sidebarNav");
    if (!nav || nav.querySelector("[data-acc-sessions-nav]")) return;
    const label = document.createElement("div");
    label.className = "nav-section-label";
    label.textContent = "Observabilidade";
    const button = document.createElement("button");
    button.className = "nav-item" + (typeof STATE !== "undefined" && STATE.route === "sessoes" ? " active" : "");
    button.type = "button";
    button.setAttribute("data-acc-sessions-nav", "");
    button.innerHTML = '<svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><rect x="3" y="4" width="18" height="16" rx="1"/><path d="M7 8h10M7 12h6M7 16h4"/></svg><span>Sessões</span>';
    button.addEventListener("click", function () { window.navigate("sessoes"); });
    nav.appendChild(label);
    nav.appendChild(button);
  }

  function renderRows() {
    const target = document.getElementById("acc-session-list");
    if (!target) return;
    if (loading) {
      target.innerHTML = '<div class="text-3 mono" style="padding:18px;">CARREGANDO SESSÕES...</div>';
      return;
    }
    if (error) {
      target.innerHTML = '<div class="tag tag-err" style="padding:12px;">' + escapeHtml(error) + "</div>";
      return;
    }
    if (!rows.length) {
      target.innerHTML = '<div class="text-3" style="padding:24px;text-align:center;">Nenhuma sessão recebida ainda.<br><span style="display:block;margin-top:6px;">Quando um conector compatível enviar sessões, elas aparecerão aqui.</span></div>';
      return;
    }
    target.innerHTML =
      '<div class="table-wrap"><table class="tech-table"><thead><tr><th>Sessão</th><th>Provedor</th><th>Projeto</th><th>Modelo</th><th>Estado</th><th>Última atividade</th><th>Uso de tokens</th><th>Ações</th></tr></thead><tbody>' +
      rows.map(function (session) {
        return '<tr><td><strong>' + escapeHtml(session.display_name || session.agent_name) +
          '</strong><div class="mono text-3" style="font-size:10px;margin-top:3px;">ID: ' + escapeHtml(session.external_session_id) +
          '</div></td><td>' + escapeHtml(session.provider) +
          '</td><td>' + escapeHtml(session.project_name || "—") +
          '</td><td>' + escapeHtml(session.model || "—") +
          '</td><td>' + statusTag(session.status) +
          '</td><td class="text-2">' + escapeHtml(formatDate(session.last_activity_at)) +
          '</td><td>' + tokenUsageMarkup(session) +
          '</td><td><button class="btn btn-xs" type="button" data-acc-session-events="' + escapeHtml(session.id) + '">Ver eventos</button></td></tr>';
      }).join("") +
      "</tbody></table></div>";
  }

  async function loadSessionEvents(sessionId) {
    const target = document.getElementById("acc-session-events");
    if (!target) return;
    target.style.display = "block";
    target.innerHTML = '<div class="text-3 mono">CARREGANDO LINHA DO TEMPO...</div>';
    try {
      const response = await fetch(endpoint + "/" + encodeURIComponent(sessionId) + "/events", {
        credentials: "same-origin",
        cache: "no-store"
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Não foi possível consultar os eventos.");
      if (!Array.isArray(data)) throw new Error("A API retornou um formato de eventos inesperado.");
      const session = rows.find(function (item) { return item.id === sessionId; });
      target.innerHTML =
        '<div class="toolbar"><div><div class="mono text-accent" style="font-size:10px;letter-spacing:.08em;">LINHA DO TEMPO REPORTADA</div><strong>' +
        escapeHtml(session ? (session.display_name || session.agent_name) : "Sessão") +
        '</strong></div><span class="text-3 mono">' + data.length + ' evento(s)</span></div>' +
        (data.length ? '<div style="display:grid;gap:8px;margin-top:12px;">' + data.map(function (item) {
          return '<div style="display:flex;gap:12px;align-items:flex-start;padding:10px;border-left:2px solid var(--border);background:var(--surface-2);">' +
            '<div style="min-width:125px;" class="mono text-3">' + escapeHtml(formatDate(item.timestamp)) + '</div>' +
            '<div><strong>' + escapeHtml(item.title) + '</strong><div class="mono text-3" style="margin-top:4px;">' +
            escapeHtml(item.event_type) + ' · ' + escapeHtml(item.severity) + '</div></div></div>';
        }).join("") + '</div>' : '<div class="text-3" style="padding:18px 0;">Nenhum evento foi associado a esta sessão.</div>');
    } catch (err) {
      target.innerHTML = '<div class="tag tag-err" style="padding:12px;">' + escapeHtml(err.message || "Falha ao carregar eventos.") + '</div>';
    }
  }

  async function loadSessions() {
    if (loading || !document.getElementById("acc-session-list")) return;
    loading = true;
    error = "";
    renderRows();
    const params = new URLSearchParams();
    const provider = document.querySelector("[data-acc-session-provider]");
    const status = document.querySelector("[data-acc-session-status]");
    if (provider && provider.value) params.set("provider", provider.value);
    if (status && status.value) params.set("status", status.value);
    try {
      const response = await fetch(endpoint + (params.size ? "?" + params.toString() : ""), {
        credentials: "same-origin",
        cache: "no-store"
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Não foi possível consultar as sessões.");
      if (!Array.isArray(data)) throw new Error("A API de sessões retornou um formato inesperado.");
      rows = data;
    } catch (err) {
      error = err.message || "Falha ao carregar sessões.";
    } finally {
      loading = false;
      renderRows();
    }
  }

  function renderSessionsView() {
    return '<section style="padding:0 0 18px;">' +
      '<div class="sim-notice"><span class="status-dot ok"></span><span>SESSÕES REPORTADAS · Dados enviados pelos conectores. A lista não representa telemetria completa nem prova de que todas as ações foram observadas.</span></div>' +
      '<div class="toolbar" style="gap:10px;flex-wrap:wrap;">' +
        '<div><div class="mono text-accent" style="font-size:10px;letter-spacing:.08em;">OBSERVABILIDADE MULTIPROVEDOR</div><div style="font-weight:700;margin-top:4px;">Sessões de agentes</div></div>' +
        '<button class="btn btn-xs" data-acc-session-refresh>Atualizar</button>' +
      '</div>' +
      '<div style="display:flex;gap:8px;flex-wrap:wrap;margin:12px 0;">' +
        '<input data-acc-session-provider type="text" placeholder="Filtrar provedor" aria-label="Filtrar provedor" style="min-width:180px;padding:9px;background:var(--surface-2);color:var(--text);border:1px solid var(--border);">' +
        '<select data-acc-session-status aria-label="Filtrar estado" style="padding:9px;background:var(--surface-2);color:var(--text);border:1px solid var(--border);"><option value="">Todos os estados</option><option value="active">Ativas</option><option value="idle">Ociosas</option><option value="completed">Encerradas</option><option value="unknown">Desconhecidas</option></select>' +
      '</div>' +
      '<div id="acc-session-list" class="surface-card" style="padding:14px;border:1px solid var(--border);background:var(--surface-1);">CARREGANDO SESSÕES...</div>' +
      '<div id="acc-session-events" class="surface-card" style="display:none;margin-top:12px;padding:14px;border:1px solid var(--border);background:var(--surface-1);"></div>' +
    '</section>';
  }

  const originalRenderSidebar = window.renderSidebar;
  const originalRenderAll = window.renderAll;
  const originalNavigate = window.navigate;
  if (!originalRenderSidebar || !originalRenderAll || !originalNavigate) return;

  window.renderSidebar = function () {
    originalRenderSidebar.apply(this, arguments);
    addNavigationItem();
  };

  window.renderAll = function () {
    if (typeof STATE !== "undefined" && STATE.route === "sessoes") {
      window.renderSidebar();
      if (window.updateNotifBadge) window.updateNotifBadge();
      const view = document.getElementById("viewContainer");
      if (view) {
        view.innerHTML = renderSessionsView();
        loadSessions();
      }
      return;
    }
    return originalRenderAll.apply(this, arguments);
  };

  window.navigate = function (route) {
    if (route === "sessoes") {
      STATE.route = "sessoes";
      if (window.closeDrawer) window.closeDrawer();
      const title = document.getElementById("topbarTitle");
      if (title) title.textContent = "SESSÕES";
      return window.renderAll();
    }
    return originalNavigate.apply(this, arguments);
  };

  document.addEventListener("click", function (event) {
    if (event.target.closest("[data-acc-session-refresh]")) loadSessions();
    const sessionButton = event.target.closest("[data-acc-session-events]");
    if (sessionButton) loadSessionEvents(sessionButton.getAttribute("data-acc-session-events"));
  });
  document.addEventListener("change", function (event) {
    if (event.target.matches("[data-acc-session-provider], [data-acc-session-status]")) loadSessions();
  });

  window.renderSidebar();
  if (typeof STATE !== "undefined" && STATE.route === "sessoes") window.renderAll();
})();
