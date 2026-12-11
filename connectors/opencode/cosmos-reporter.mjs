const DEFAULT_API_URL = "http://127.0.0.1:8000";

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

function sessionInfo(event) {
  const data = event?.data && typeof event.data === "object" ? event.data : {};
  const candidate = data.info || data.session || data;
  const id = candidate.id || candidate.sessionID || candidate.sessionId ||
    data.sessionID || data.sessionId;

  if (typeof id !== "string" || !id.trim()) return null;

  const createdAt = candidate.time?.created;
  return {
    id: id.slice(0, 255),
    title: typeof candidate.title === "string" ? candidate.title.slice(0, 160) : null,
    startedAt: createdAt ? isoFromMilliseconds(createdAt, new Date()) : null,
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

  async function post(path, body) {
    if (!apiKey) {
      logger.warn("[COSMOS] COSMOS_API_KEY/ACC_API_KEY ausente; evento não enviado.");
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
        logger.warn("[COSMOS] API respondeu", response.status, "ao registrar sessão/evento.");
        return null;
      }
      return await response.json().catch(() => null);
    } catch (error) {
      logger.warn("[COSMOS] Falha de comunicação com o núcleo:", error?.message || "erro desconhecido");
      return null;
    }
  }

  return async function handleOpenCodeEvent(event) {
    if (!event || typeof event.type !== "string") return;

    const lifecycle = {
      "session.created": {
        status: "active",
        eventType: "session.started",
        title: "Sessão OpenCode iniciada",
      },
      "session.idle": {
        status: "idle",
        eventType: null,
        title: "Sessão OpenCode ociosa",
      },
      "session.deleted": {
        status: "completed",
        eventType: "session.ended",
        title: "Sessão OpenCode encerrada",
      },
      "session.execution.failed": {
        status: "idle",
        eventType: "error.raised",
        severity: "warning",
        title: "Execução OpenCode falhou",
      },
      "session.execution.interrupted": {
        status: "idle",
        eventType: "error.raised",
        severity: "warning",
        title: "Execução OpenCode interrompida",
      },
    }[event.type];

    if (!lifecycle) return;

    const info = sessionInfo(event);
    if (!info) return;

    const now = clock();
    const timestamp = isoFromMilliseconds(event.created, now);
    const agentId = "opencode-" + info.id.replace(/[^a-zA-Z0-9_-]/g, "-").slice(0, 110);

    const session = await post("/api/v1/sessions", {
      provider: "opencode",
      external_session_id: info.id,
      agent_id: agentId,
      agent_name: "OpenCode",
      display_name: info.title || "Sessão OpenCode",
      project_name: projectLabel(directory),
      status: lifecycle.status,
      started_at: info.startedAt || timestamp,
      last_activity_at: timestamp,
      ended_at: lifecycle.status === "completed" ? timestamp : null,
    });

    if (!lifecycle.eventType || !session || typeof session.id !== "string") return;

    await post("/api/v1/events", {
      agent_id: agentId,
      agent_name: "OpenCode",
      event_type: lifecycle.eventType,
      severity: lifecycle.severity || "info",
      title: lifecycle.title,
      timestamp,
      session_id: session.id,
    });
  };
}
