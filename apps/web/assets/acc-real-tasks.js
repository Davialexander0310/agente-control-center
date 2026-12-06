(function () {
  const endpoint = "/api/v1/tasks";
  let loading = false;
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
        '<div style="font-weight:700;margin-top:3px;">Fila do ACC Windows Executor</div></div>' +
        '<div style="display:flex;gap:8px;flex-wrap:wrap;">' +
          '<button class="btn btn-xs" data-acc-refresh>Atualizar</button>' +
          '<button class="btn btn-primary btn-sm" data-acc-create>+ Solicitar ação segura</button>' +
        '</div>' +
      '</div>' +
      '<div class="text-2" style="font-size:12px;margin-bottom:10px;">Ação disponível nesta versão: abrir o Bloco de Notas. Toda solicitação exige aprovação humana antes de chegar ao Windows.</div>' +
      '<div data-acc-task-list><div class="text-3 mono" style="padding:12px;">CARREGANDO TAREFAS...</div></div>';
    view.insertBefore(panel, view.firstChild);
    loadTasks();
  }

  function statusTag(status) {
    const map = {
      pending_approval: ["tag-warn", "AGUARDANDO APROVAÇÃO"],
      queued: ["tag-accent", "NA FILA"],
      running: ["tag-accent", "EXECUTANDO"],
      completed: ["tag-ok", "CONCLUÍDA"],
      failed: ["tag-err", "FALHOU"],
      rejected: ["tag-err", "REJEITADA"]
    };
    const item = map[status] || ["", String(status || "DESCONHECIDO").toUpperCase()];
    return '<span class="tag ' + item[0] + '">' + item[1] + "</span>";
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
                '<button class="btn btn-danger btn-xs" data-acc-decision="reject" data-task-id="' + escapeHtml(task.id) + '">Rejeitar</button>'
              : "—";
            return '<tr><td><strong>' + escapeHtml(task.title) + '</strong><div class="mono text-3" style="font-size:10px;">' + escapeHtml(task.id) + '</div></td>' +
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
    try {
      const response = await fetch(endpoint, {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action: "open_notepad", requested_by: "Operador ACC" })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Não foi possível criar a tarefa.");
      await loadTasks();
      if (window.showToast) showToast("Tarefa criada", "Revise e aprove antes da execução.", "ok");
    } catch (error) {
      if (window.showToast) showToast("Falha ao criar tarefa", error.message, "err");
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
    if (refresh) return loadTasks();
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