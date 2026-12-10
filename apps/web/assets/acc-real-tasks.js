(function () {
  const endpoint = "/api/v1/tasks";
  let loading = false;
  let actionsLoading = false;
  let lastLoadedAt = 0;

  function escapeHtml(value) {
    return String(value == null ? "" : value).replace(/[&<>"']/g, function (char) {
      return ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[char];
    });
  }

  function isTasksView() {
    const title = document.getElementById("topbarTitle");
    return title && title.textContent.trim().toUpperCase() === "TAREFAS";
  }

  function ensurePanel() {
    const view = document.getElementById("viewContainer");
    if (!view || !isTasksView() || document.getElementById("acc-real-task-panel")) return;
    const panel = document.createElement("section");
    panel.id = "acc-real-task-panel";
    panel.style.cssText = "margin:0 0 18px;padding:14px;background:var(--surface-1);border:1px solid var(--border);";
    panel.innerHTML =
      '<div style="display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:8px;">' +
        '<div><div class="mono text-accent" style="font-size:10px;letter-spacing:.08em;">EXECUÇÃO REAL · WINDOWS</div>' +
        '<div style="font-weight:700;margin-top:3px;">Catálogo e fila do ACC Windows Executor</div></div>' +
        '<button class="btn btn-xs" data-acc-refresh>Atualizar</button>' +
      '</div>' +
      '<div class="text-2" style="font-size:12px;margin-bottom:10px;">Selecione uma ação cadastrada. Nesta versão, todas as ações disponíveis exigem aprovação humana.</div>' +
      '<div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-bottom:14px;">' +
        '<select data-acc-action aria-label="Ação do Executor" style="min-width:220px;max-width:100%;padding:9px;background:var(--surface-2);color:var(--text);border:1px solid var(--border);">' +
          '<option value="">Carregando catálogo...</option>' +
        '</select>' +
        '<button class="btn btn-primary btn-sm" data-acc-create disabled>Solicitar ação</button>' +
      '</div>' +
      '<div data-acc-action-description class="text-3" style="font-size:11px;margin-bottom:12px;">Consultando ações disponíveis...</div>' +
      '<div data-acc-task-list><div class="text-3 mono" style="padding:12px;">CARREGANDO TAREFAS...</div></div>';
    view.insertBefore(panel, view.firstChild);
    loadActions();
    loadTasks();
  }

  function statusTag(status) {
    const map = {
      pending_approval: ["tag-warn", "AGUARDANDO APROVAÇÃO"],
      queued: ["tag-accent", "NA FILA"],
      running: ["tag-accent", "EXECUTANDO"],
      completed: ["tag-ok", "CONCLUÍDA"],
      failed: ["tag-err", "FALHOU"],
      rejected: ["tag-err", "REJEITADA"],
      cancelled: ["tag-err", "CANCELADA"]
    };
    const item = map[status] || ["", String(status || "DESCONHECIDO").toUpperCase()];
    return '<span class="tag ' + item[0] + '">' + item[1] + "</span>";
  }

  async function loadActions() {
    if (actionsLoading) return;
    actionsLoading = true;
    const select = document.querySelector("#acc-real-task-panel [data-acc-action]");
    const create = document.querySelector("#acc-real-task-panel [data-acc-create]");
    const description = document.querySelector("#acc-real-task-panel [data-acc-action-description]");
    try {
      const response = await fetch(endpoint + "/actions", { credentials: "same-origin", cache: "no-store" });
      const actions = await response.json();
      if (!response.ok) throw new Error(actions.detail || "Falha ao consultar o catálogo.");
      if (!select) return;
      if (!actions.length) {
        select.innerHTML = '<option value="">Nenhuma ação disponível</option>';
        if (create) create.disabled = true;
        if (description) description.textContent = "O catálogo ainda não possui ações habilitadas.";
        return;
      }
      select.innerHTML = actions.map(function (action) {
        return '<option value="' + escapeHtml(action.id) + '">' +
          escapeHtml(action.category + " · " + action.title) + '</option>';
      }).join("");
      if (create) create.disabled = false;
      if (description) description.textContent = actions[0].description +
        " · Risco: " + actions[0].risk + " · Aprovação humana obrigatória.";
      select.addEventListener("change", function () {
        const selected = actions.find(function (action) { return action.id === select.value; });
        if (description && selected) {
          description.textContent = selected.description +
            " · Risco: " + selected.risk +
            (selected.requires_approval ? " · Aprovação humana obrigatória." : "");
        }
      });
    } catch (error) {
      if (select) select.innerHTML = '<option value="">Catálogo indisponível</option>';
      if (create) create.disabled = true;
      if (description) description.textContent = error.message;
    } finally {
      actionsLoading = false;
    }
  }

  async function loadTasks() {
    if (loading || !isTasksView()) return;
    loading = true;
    const target = document.querySelector("#acc-real-task-panel [data-acc-task-list]");
    try {
      const response = await fetch(endpoint, { credentials: "same-origin", cache: "no-store" });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Falha ao consultar a fila.");
      if (!target) return;
      if (!data.length) {
        target.innerHTML = '<div class="text-3" style="padding:14px;text-align:center;">Nenhuma tarefa real criada ainda.</div>';
      } else {
        target.innerHTML =
          '<div class="table-wrap"><table class="tech-table"><thead><tr><th>Tarefa</th><th>Estado</th><th>Resultado</th><th style="text-align:right;">Aprovação</th></tr></thead><tbody>' +
          data.map(function (task) {
            const controls = task.status === "pending_approval"
              ? '<button class="btn btn-ok btn-xs" data-acc-decision="approve" data-task-id="' + escapeHtml(task.id) + '">Aprovar</button> ' +
                '<button class="btn btn-danger btn-xs" data-acc-decision="reject" data-task-id="' + escapeHtml(task.id) + '">Rejeitar</button> ' +
                '<button class="btn btn-xs" data-acc-cancel data-task-id="' + escapeHtml(task.id) + '">Cancelar</button>'
              : task.status === "queued"
                ? '<button class="btn btn-xs" data-acc-cancel data-task-id="' + escapeHtml(task.id) + '">Cancelar</button>'
                : "—";
            return '<tr><td><strong>' + escapeHtml(task.title) + '</strong><div class="mono text-3" style="font-size:10px;">' +
              escapeHtml(task.action) + " · " + escapeHtml(task.id) + '</div></td>' +
              '<td>' + statusTag(task.status) + '</td><td class="text-2" style="max-width:260px;white-space:normal;">' +
              escapeHtml(task.output || task.error || "—") + '</td><td style="text-align:right;white-space:nowrap;">' + controls + '</td></tr>';
          }).join("") +
          "</tbody></table></div>";
      }
      lastLoadedAt = Date.now();
    } catch (error) {
      if (target) target.innerHTML = '<div class="tag tag-err">' + escapeHtml(error.message) + "</div>";
    } finally {
      loading = false;
    }
  }

  async function createTask() {
    const select = document.querySelector("#acc-real-task-panel [data-acc-action]");
    const action = select && select.value;
    if (!action) return;
    try {
      const response = await fetch(endpoint, {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action: action, requested_by: "Operador ACC" })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Não foi possível criar a tarefa.");
      await loadTasks();
      if (window.showToast) showToast("Tarefa criada", "Revise e aprove antes da execução.", "ok");
    } catch (error) {
      if (window.showToast) showToast("Falha ao criar tarefa", error.message, "err");
    }
  }

  async function cancelTask(taskId) {
    try {
      const response = await fetch(endpoint + "/" + encodeURIComponent(taskId) + "/cancel", {
        method: "POST", credentials: "same-origin"
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Não foi possível cancelar a tarefa.");
      await loadTasks();
      if (window.showToast) showToast("Tarefa cancelada", "Ela não será executada pelo Executor.", "warn");
    } catch (error) {
      if (window.showToast) showToast("Falha ao cancelar", error.message, "err");
    }
  }

  async function decideTask(taskId, decision) {
    try {
      const response = await fetch(endpoint + "/" + encodeURIComponent(taskId) + "/" + decision, {
        method: "POST",
        credentials: "same-origin"
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Não foi possível registrar a decisão.");
      await loadTasks();
      if (window.showToast) showToast(decision === "approve" ? "Tarefa aprovada" : "Tarefa rejeitada",
        decision === "approve" ? "O Executor poderá recebê-la." : "A tarefa não será executada.",
        decision === "approve" ? "ok" : "warn");
    } catch (error) {
      if (window.showToast) showToast("Falha na decisão", error.message, "err");
    }
  }

  document.addEventListener("click", function (event) {
    const create = event.target.closest("[data-acc-create]");
    if (create) return createTask();
    const refresh = event.target.closest("[data-acc-refresh]");
    if (refresh) {
      loadActions();
      return loadTasks();
    }
    const cancel = event.target.closest("[data-acc-cancel]");
    if (cancel) return cancelTask(cancel.dataset.taskId);
    const decision = event.target.closest("[data-acc-decision]");
    if (decision) return decideTask(decision.dataset.taskId, decision.dataset.accDecision);
  });

  const view = document.getElementById("viewContainer");
  if (view) new MutationObserver(ensurePanel).observe(view, { childList: true });
  const title = document.getElementById("topbarTitle");
  if (title) new MutationObserver(ensurePanel).observe(title, { childList: true, characterData: true, subtree: true });
  window.setInterval(function () {
    if (isTasksView()) {
      ensurePanel();
      if (Date.now() - lastLoadedAt > 5000) loadTasks();
    }
  }, 2000);
  ensurePanel();
})();
