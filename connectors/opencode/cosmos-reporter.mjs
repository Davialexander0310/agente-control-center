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

function nonNegativeNumber(value) {
  return typeof value === "number" && Number.isFinite(value) && value >= 0
    ? Math.trunc(value)
    : undefined;
}

function sessionMetadata(snapshot) {
  const info = snapshot?.data && typeof snapshot.data === "object"
    ? snapshot.data
    : snapshot;
  if (!info || typeof info !== "object") return {};

  const result = {};
  const model = info.model;
  if (model && typeof model.id === "string" && model.id.trim()) {
    result.model = model.providerID
      ? String(model.providerID) + "/" + model.id
      : model.id;
  }

  const tokens = info.tokens;
  if (tokens && typeof tokens === "object") {
    const usage = {};
    const input = nonNegativeNumber(tokens.input);
    const output = nonNegativeNumber(tokens.output);
    const reasoning = nonNegativeNumber(tokens.reasoning);
    const cacheRead = nonNegativeNumber(tokens.cache?.read);
    const cacheWrite = nonNegativeNumber(tokens.cache?.write);

    if (input !== undefined) usage.input_tokens = input;
    if (output !== undefined) usage.output_tokens = output;
    if (reasoning !== undefined) usage.reasoning_tokens = reasoning;
    if (cacheRead !== undefined) usage.cache_read_tokens = cacheRead;
    if (cacheWrite !== undefined) usage.cache_write_tokens = cacheWrite;
    if (Object.keys(usage).length) result.usage = usage;
  }

  return result;
}

export function createCosmosReporter({
  apiUrl = process.env.COSMOS_API_URL || DEFAULT_API_URL,
  apiKey = process.env.COSMOS_API_KEY || process.env.ACC_API_KEY || "",
  directory = "",
  fetchImpl = fetch,
  getSession = null,
  clock = () => new Date(),
  logger = console,
} = {}) {
  const baseUrl = apiUrl.replace(/\/$/, "");
  const seenEvents = new Set();
  const projectBySession = new Map();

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

  async function readSessionMetadata(sessionID) {
    if (typeof getSession !== "function") return {};
    try {
      return sessionMetadata(await getSession(sessionID));
    } catch (error) {
      logger.warn("[COSMOS] Não foi possível consultar metadados da sessão:", error?.message || "erro desconhecido");
      return {};
    }
  }

  return async function handleOpenCodeEvent(event) {
    if (!event || typeof event.type !== "string") return;
    if (typeof event.id === "string" && seenEvents.has(event.id)) return;

    const lifecycle = {
      "session.created": {
        status: "idle",
        eventType: "session.started",
        title: "Sessão OpenCode criada",
        severity: "info",
      },
      "session.execution.started": {
        status: "active",
        eventType: "task.started",
        title: "Ciclo de execução OpenCode iniciado",
        severity: "info",
      },
      "session.execution.succeeded": {
        status: "idle",
        eventType: "task.completed",
        title: "Ciclo de execução OpenCode concluído",
        severity: "info",
      },
      "session.execution.failed": {
        status: "idle",
        eventType: "error.raised",
        title: "Ciclo de execução do OpenCode falhou",
        severity: "warning",
      },
      "session.execution.interrupted": {
        status: "idle",
        eventType: "error.raised",
        title: "Ciclo de execução do OpenCode foi interrompido",
        severity: "warning",
      },
      "session.idle": {
        status: "idle",
        eventType: null,
      },
      "session.deleted": {
        status: "completed",
        eventType: "session.ended",
        title: "Sessão OpenCode encerrada",
        severity: "info",
      },
    }[event.type];

    const metadataOnly = event.type === "session.usage.updated" ||
      event.type === "session.model.selected";
    if (!lifecycle && !metadataOnly) return;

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
      last_activity_at: timestamp,
    };

    if (lifecycle) sessionBody.status = lifecycle.status;
    if (projectName) sessionBody.project_name = projectName;

    const metadata = await readSessionMetadata(info.id);
    if (metadata.model) sessionBody.model = metadata.model;
    if (metadata.usage) sessionBody.usage = metadata.usage;

    // Only a real OpenCode session title may replace the display name.
    if (event.type === "session.created") {
      const candidate = info.title?.trim();
      const genericLifecycleTitle = candidate && (
        /^OpenCode (iniciou|concluiu) uma execução$/i.test(candidate) ||
        /^Ciclo de execução OpenCode/i.test(candidate)
      );
      sessionBody.display_name = candidate && !genericLifecycleTitle
        ? candidate
        : "Sessão OpenCode";
    }

    if (event.type === "session.created") sessionBody.started_at = timestamp;
    if (lifecycle?.status === "completed") sessionBody.ended_at = timestamp;

    const session = await post("/api/v1/sessions", sessionBody);
    if (!session || typeof session.id !== "string") return;

    if (lifecycle?.eventType) {
      const accepted = await post("/api/v1/events", {
        event_id: typeof event.id === "string" ? "opencode:" + event.id : undefined,
        agent_id: AGENT_ID,
        agent_name: "OpenCode",
        event_type: lifecycle.eventType,
        severity: lifecycle.severity || "info",
        title: lifecycle.title || "Atualização da sessão OpenCode",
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

    if (lifecycle?.status === "completed") projectBySession.delete(info.id);
  };
}
