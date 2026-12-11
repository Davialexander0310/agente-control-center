/**
 * COSMOS connector for OpenCode (legacy V1 plugin API).
 *
 * Reports session lifecycle metadata only. It never forwards prompts,
 * message bodies, tool arguments, tool outputs, file contents or credentials.
 *
 * Environment:
 *   COSMOS_API_URL  optional, defaults to http://127.0.0.1:8000
 *   COSMOS_API_KEY required, same secret configured as ACC_API_KEY in COSMOS
 */

const API_URL = (process.env.COSMOS_API_URL || "http://127.0.0.1:8000").replace(/\/$/, "");
const API_KEY = process.env.COSMOS_API_KEY || process.env.ACC_API_KEY || "";

function sessionInfo(event) {
  const properties = event && event.properties && typeof event.properties === "object"
    ? event.properties
    : {};
  const candidate = properties.info || properties.session || properties;
  const id = candidate.id || candidate.sessionID || candidate.sessionId ||
    properties.sessionID || properties.sessionId;
  if (typeof id !== "string" || !id.trim()) return null;

  const createdAt = candidate.time && candidate.time.created;
  const createdDate = typeof createdAt === "number"
    ? new Date(createdAt < 1e12 ? createdAt * 1000 : createdAt)
    : null;

  return {
    id: id.slice(0, 255),
    title: typeof candidate.title === "string" ? candidate.title.slice(0, 160) : null,
    directory: typeof candidate.directory === "string" ? candidate.directory : null,
    startedAt: createdDate && !Number.isNaN(createdDate.getTime())
      ? createdDate.toISOString()
      : new Date().toISOString(),
  };
}

function projectLabel(directory) {
  if (typeof directory !== "string" || !directory) return null;
  const parts = directory.replace(/\\/g, "/").split("/").filter(Boolean);
  return parts.length ? parts[parts.length - 1].slice(0, 160) : null;
}

async function send(path, body) {
  if (!API_KEY) {
    console.warn("[COSMOS] COSMOS_API_KEY/ACC_API_KEY ausente; evento não enviado.");
    return null;
  }

  try {
    const response = await fetch(API_URL + path, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-API-Key": API_KEY,
      },
      body: JSON.stringify(body),
      signal: AbortSignal.timeout(2500),
    });

    if (!response.ok) {
      console.warn("[COSMOS] API respondeu", response.status, "ao registrar sessão/evento.");
      return null;
    }

    return await response.json().catch(() => null);
  } catch (error) {
    console.warn("[COSMOS] Não foi possível comunicar com o núcleo:", error.message);
    return null;
  }
}

export const CosmosACCPlugin = async ({ directory }) => ({
  event: async ({ event }) => {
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
      "session.error": {
        status: "idle",
        eventType: "error.raised",
        title: "Erro reportado pelo OpenCode",
      },
    }[event.type];

    if (!lifecycle) return;

    const info = sessionInfo(event);
    if (!info) return;

    const now = new Date().toISOString();
    const agentId = "opencode-" + info.id.replace(/[^a-zA-Z0-9_-]/g, "-").slice(0, 110);

    const session = await send("/api/v1/sessions", {
      provider: "opencode",
      external_session_id: info.id,
      agent_id: agentId,
      agent_name: "OpenCode",
      display_name: info.title || "Sessão OpenCode",
      project_name: projectLabel(directory || info.directory),
      status: lifecycle.status,
      started_at: info.startedAt,
      last_activity_at: now,
      ended_at: lifecycle.status === "completed" ? now : null,
    });

    if (!lifecycle.eventType || !session || typeof session.id !== "string") return;

    await send("/api/v1/events", {
      agent_id: agentId,
      agent_name: "OpenCode",
      event_type: lifecycle.eventType,
      severity: event.type === "session.error" ? "warning" : "info",
      title: lifecycle.title,
      timestamp: now,
      session_id: session.id,
    });
  },
});
