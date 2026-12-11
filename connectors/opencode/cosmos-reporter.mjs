const DEFAULT_API_URL = "http://127.0.0.1:8000";
const AGENT_ID = "opencode";
const MAX_SEEN_EVENTS = 1000;

function isoFromMilliseconds(value, fallback) {
  if (typeof value !== "number" || !Number.isFinite(value)) return fallback.toISOString();
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? fallback.toISOString() : date.toISOString();
}

function projectLabel(directory) {
  if (typeof directory !== "string" || !directory.trim()) return null;
  const parts = directory.replace(/\\/g, "/").split("/").filter(Boolean);
  return parts.length ? parts[parts.length - 1].slice(0, 160) : null;
}

function eventSession(event) {
  const data = event?.data && typeof event.data === "object" ? event.data : {};
  const id = data.sessionID || data.sessionId || data.id;
  if (typeof id !== "string" || !id.trim()) return null;

  return {
    id: id.slice(0, 255),
    title: typeof data.title === "string" ? data.title.slice(0, 160) : null,
    directory: data.location?.directory || event.location?.directory || null,
  };
}

export function createCosmosReporter({
  apiUrl = process.env.COSMOS_API_URL || DEFAULT_API_URL,
  apiKey = process.env.COSMOS_API_KEY || process.env.ACC_API_KEY || "",
  directory = "",
  fetchImpl = fetch,
  clock = () => new Date(),
  logger = console,
} = {}) {
  const baseUrl = apiUrl.replace(/\/$/, "");
  const seenEvents = new Set();
  const projectBySession = new Map();

  async function post(path, body) {
    if (!apiKey) {
      logger.warn("[COSMOS] COSMOS_API_KEY/ACC_API_KEY ausente; evento n\u00e3o enviado.");
      return null;
    }

    try {
      const response = await fetchImpl(baseUrl + path, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-API-Key": apiKey,
        },
        body: JSON.stringify(body),
        signal: AbortSignal.timeout(2500),
      });
      if (!response.ok) {
        logger.warn("[COSMOS] API respondeu", response.status, "ao registrar sess\u00e3o/evento.");
        return null;
      }
      return await response.json().catch(() => null);
    } catch (error) {
      logger.warn("[COSMOS] Falha de comunica\u00e7\u00e3o com o n\u00facleo:", error?.message || "erro desconhecido");
      return null;
    }
  }

  return async function handleOpenCodeEvent(event) {
    if (!event || typeof event.type !== "string") return;
    if (typeof event.id === "string" && seenEvents.has(event.id)) return;

    const lifecycle = {
      "session.created": {
        status: "idle",
        eventType: "session.started",
        title: "Sess\u00e3o OpenCode criada",
        severity: "info",
      },
      "session.execution.started": {
        status: "active",
        eventType: "task.started",
        title: "Ciclo de execu\u00e7\u00e3o OpenCode iniciado",
        severity: "info",
      },
      "session.execution.succeeded": {
        status: "idle",
        eventType: "task.completed",
        title: "Ciclo de execu\u00e7\u00e3o OpenCode conclu\u00eddo",
        severity: "info",
      },
      "session.execution.failed": {
        status: "idle",
        eventType: "error.raised",
        title: "Ciclo de execu\u00e7\u00e3o do OpenCode falhou",
        severity: "warning",
      },
      "session.execution.interrupted": {
        status: "idle",
        eventType: "error.raised",
        title: "Ciclo de execu\u00e7\u00e3o do OpenCode foi interrompido",
        severity: "warning",
      },
      "session.idle": {
        status: "idle",
        eventType: null,
      },
      "session.deleted": {
        status: "completed",
        eventType: "session.ended",
        title: "Sess\u00e3o OpenCode encerrada",
        severity: "info",
      },
    }[event.type];

    if (!lifecycle) return;

    const info = eventSession(event);
    if (!info) return;

    const now = clock();
    const timestamp = isoFromMilliseconds(event.created, now);
    const projectName = projectLabel(info.directory) ||
      projectBySession.get(info.id) ||
      projectLabel(directory);

    if (info.directory) projectBySession.set(info.id, projectLabel(info.directory));

    const sessionBody = {
      provider: "opencode",
      external_session_id: info.id,
      agent_id: AGENT_ID,
      agent_name: "OpenCode",
      status: lifecycle.status,
      last_activity_at: timestamp,
    };

    // Only a real OpenCode session title may replace the display name.
    // Lifecycle event labels must never overwrite the session's identity.
    if (event.type === "session.created") {
      const candidate = info.title?.trim();
      const genericLifecycleTitle = candidate && (
        /^OpenCode (iniciou|concluiu) uma execu\u00e7\u00e3o$/i.test(candidate) ||
        /^Ciclo de execu\u00e7\u00e3o OpenCode/i.test(candidate)
      );
      sessionBody.display_name = candidate && !genericLifecycleTitle
        ? candidate
        : "Sess\u00e3o OpenCode";
    }
    if (projectName) sessionBody.project_name = projectName;

    if (event.type === "session.created") sessionBody.started_at = timestamp;
    if (lifecycle.status === "completed") sessionBody.ended_at = timestamp;

    const session = await post("/api/v1/sessions", sessionBody);
    if (!session || typeof session.id !== "string") return;

    if (lifecycle.eventType) {
      const accepted = await post("/api/v1/events", {
        event_id: typeof event.id === "string" ? "opencode:" + event.id : undefined,
        agent_id: AGENT_ID,
        agent_name: "OpenCode",
        event_type: lifecycle.eventType,
        severity: lifecycle.severity || "info",
        title: lifecycle.title || "Atualiza\u00e7\u00e3o da sess\u00e3o OpenCode",
        timestamp,
        session_id: session.id,
      });
      if (!accepted) return;
    }

    if (typeof event.id === "string") {
      seenEvents.add(event.id);
      if (seenEvents.size > MAX_SEEN_EVENTS) {
        const oldest = seenEvents.values().next().value;
        if (oldest) seenEvents.delete(oldest);
      }
    }

    if (lifecycle.status === "completed") projectBySession.delete(info.id);
  };
}
