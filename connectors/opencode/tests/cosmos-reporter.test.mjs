import test from "node:test";
import assert from "node:assert/strict";
import { createCosmosReporter } from "../cosmos-reporter.mjs";

function setup(fetchImpl, overrides = {}) {
  const warnings = [];
  const calls = [];
  const report = createCosmosReporter({
    apiUrl: "http://127.0.0.1:8000/",
    apiKey: "test-only-secret",
    directory: "C:/workspace/projeto-demo",
    fetchImpl: async (url, options) => {
      calls.push({ url, options, body: JSON.parse(options.body) });
      return fetchImpl(url, options);
    },
    clock: () => new Date("2026-12-12T12:00:00.000Z"),
    logger: { warn: (...args) => warnings.push(args) },
    ...overrides,
  });
  return { report, warnings, calls };
}

function response(body, ok = true, status = 200) {
  return {
    ok,
    status,
    json: async () => body,
  };
}

test("V2 session.created uses sessionID and emits session.started", async () => {
  const { report, calls } = setup(async (url) =>
    url.endsWith("/api/v1/sessions")
      ? response({ id: "cosmos-session-1" })
      : response({ accepted: true }),
  );

  await report({
    id: "evt_created_1",
    type: "session.created",
    created: 1797076800000,
    data: {
      sessionID: "ses_abc123",
      projectID: "project-1",
      title: "Revisar API",
      location: { directory: "C:/workspace/projeto-demo" },
    },
  });

  assert.equal(calls.length, 2);
  assert.equal(calls[0].body.provider, "opencode");
  assert.equal(calls[0].body.external_session_id, "ses_abc123");
  assert.equal(calls[0].body.agent_id, "opencode");
  assert.equal(calls[0].body.project_name, "projeto-demo");
  assert.equal(calls[0].body.status, "idle");
  assert.equal(calls[0].body.started_at, "2026-12-12T12:00:00.000Z");
  assert.equal(calls[1].body.event_type, "session.started");
  assert.equal(calls[1].body.session_id, "cosmos-session-1");
  assert.equal(calls[0].options.headers["X-API-Key"], "test-only-secret");
});

test("V2 execution.started marks the session active and emits task.started", async () => {
  const { report, calls } = setup(async (url) =>
    url.endsWith("/api/v1/sessions")
      ? response({ id: "cosmos-session-2" })
      : response({ accepted: true }),
  );

  await report({
    id: "evt_started_1",
    type: "session.execution.started",
    created: 1797076801000,
    data: { sessionID: "ses_run" },
  });

  assert.equal(calls[0].body.status, "active");
  assert.equal(calls[0].body.started_at, undefined);
  assert.equal(calls[0].body.ended_at, undefined);
  assert.equal(calls[1].body.event_type, "task.started");
});

test("V2 execution.succeeded returns session to idle and emits task.completed", async () => {
  const { report, calls } = setup(async (url) =>
    url.endsWith("/api/v1/sessions")
      ? response({ id: "cosmos-session-3" })
      : response({ accepted: true }),
  );

  await report({
    id: "evt_success_1",
    type: "session.execution.succeeded",
    created: 1797076802000,
    data: { sessionID: "ses_success" },
  });

  assert.equal(calls[0].body.status, "idle");
  assert.equal(calls[0].body.started_at, undefined);
  assert.equal(calls[0].body.ended_at, undefined);
  assert.equal(calls[1].body.event_type, "task.completed");
});

test("V2 execution.failed and interrupted become COSMOS error events", async (t) => {
  for (const [type, sessionId] of [
    ["session.execution.failed", "ses_failed"],
    ["session.execution.interrupted", "ses_interrupted"],
  ]) {
    await t.test(type, async () => {
      const { report, calls } = setup(async (url) =>
        url.endsWith("/api/v1/sessions")
          ? response({ id: "cosmos-session-error" })
          : response({ accepted: true }),
      );

      await report({
        id: "evt_" + sessionId,
        type,
        created: 1797076803000,
        data: { sessionID: sessionId },
      });

      assert.equal(calls[0].body.status, "idle");
      assert.equal(calls[1].body.event_type, "error.raised");
      assert.equal(calls[1].body.severity, "warning");
    });
  }
});

test("session.idle updates status without inventing an event", async () => {
  const { report, calls } = setup(async () => response({ id: "cosmos-session-4" }));

  await report({
    id: "evt_idle_1",
    type: "session.idle",
    created: 1797076804000,
    data: { sessionID: "ses_idle" },
  });

  assert.equal(calls.length, 1);
  assert.equal(calls[0].body.status, "idle");
});

test("session.deleted marks the session completed and records ended_at", async () => {
  const { report, calls } = setup(async (url) =>
    url.endsWith("/api/v1/sessions")
      ? response({ id: "cosmos-session-5" })
      : response({ accepted: true }),
  );

  await report({
    id: "evt_deleted_1",
    type: "session.deleted",
    created: 1797076805000,
    data: { sessionID: "ses_deleted" },
  });

  assert.equal(calls[0].body.status, "completed");
  assert.equal(calls[0].body.ended_at, "2026-12-12T12:00:05.000Z");
  assert.equal(calls[1].body.event_type, "session.ended");
});

test("duplicate event IDs are ignored", async () => {
  const { report, calls } = setup(async (url) =>
    url.endsWith("/api/v1/sessions")
      ? response({ id: "cosmos-session-6" })
      : response({ accepted: true }),
  );
  const event = {
    id: "evt_duplicate",
    type: "session.created",
    created: 1797076800000,
    data: { sessionID: "ses_duplicate" },
  };

  await report(event);
  await report(event);

  assert.equal(calls.length, 2);
});

test("unknown events and events without sessionID are ignored", async () => {
  const { report, calls } = setup(async () => response({ id: "unused" }));

  await report({ id: "evt_text", type: "session.text.delta", data: { text: "private text" } });
  await report({ id: "evt_missing", type: "session.created", data: {} });

  assert.equal(calls.length, 0);
});

test("does not send an event if the session upsert fails", async () => {
  const { report, calls } = setup(async () => response({}, false, 422));

  await report({
    id: "evt_invalid",
    type: "session.created",
    created: 1797076800000,
    data: { sessionID: "ses_invalid" },
  });

  assert.equal(calls.length, 1);
  assert.ok(calls[0].url.endsWith("/api/v1/sessions"));
});

test("retries a lifecycle event when COSMOS event delivery fails", async () => {
  let eventAttempts = 0;
  const { report, calls } = setup(async (url) => {
    if (url.endsWith("/api/v1/sessions")) return response({ id: "cosmos-session-retry" });
    eventAttempts += 1;
    return eventAttempts === 1
      ? response({}, false, 503)
      : response({ accepted: true });
  });
  const event = {
    id: "evt_retry",
    type: "session.created",
    created: 1797076800000,
    data: { sessionID: "ses_retry" },
  };

  await report(event);
  await report(event);

  assert.equal(eventAttempts, 2);
  assert.equal(calls.length, 4);
});

test("missing API key prevents network requests", async () => {
  let calls = 0;
  const warnings = [];
  const report = createCosmosReporter({
    apiKey: "",
    fetchImpl: async () => { calls += 1; return response({}); },
    logger: { warn: (...args) => warnings.push(args) },
  });

  await report({
    id: "evt_no_key",
    type: "session.created",
    created: 1797076800000,
    data: { sessionID: "ses_no_key" },
  });

  assert.equal(calls, 0);
  assert.equal(warnings.length, 1);
});

test("execution lifecycle labels are precise and do not overwrite the session title", async () => {
  const { report, calls } = setup(async (url) =>
    url.endsWith("/api/v1/sessions")
      ? response({ id: "cosmos-session-stable-title" })
      : response({ accepted: true }),
  );

  await report({
    id: "evt_title_created",
    type: "session.created",
    created: 1797076800000,
    data: { sessionID: "ses_stable_title", title: "Revisar API" },
  });
  await report({
    id: "evt_title_started",
    type: "session.execution.started",
    created: 1797076801000,
    data: { sessionID: "ses_stable_title" },
  });
  await report({
    id: "evt_title_succeeded",
    type: "session.execution.succeeded",
    created: 1797076802000,
    data: { sessionID: "ses_stable_title" },
  });

  assert.equal(calls[0].body.display_name, "Revisar API");
  assert.equal(calls[1].body.display_name, undefined);
  assert.equal(calls[2].body.display_name, undefined);
  assert.equal(calls[1].body.title, "Sess\u00e3o OpenCode criada");
  assert.equal(calls[3].body.title, "Ciclo de execu\u00e7\u00e3o OpenCode iniciado");
  assert.equal(calls[5].body.title, "Ciclo de execu\u00e7\u00e3o OpenCode conclu\u00eddo");
});

test("execution payload titles never replace the session title and source event IDs are preserved", async () => {
  const { report, calls } = setup(async (url) =>
    url.endsWith("/api/v1/sessions")
      ? response({ id: "cosmos-session-stable-title" })
      : response({ accepted: true }),
  );

  await report({
    id: "evt_created_utf8",
    type: "session.created",
    created: 1797076800000,
    data: { sessionID: "ses_utf8", title: "Revisão da sessão" },
  });
  await report({
    id: "evt_completed_utf8",
    type: "session.execution.succeeded",
    created: 1797076801000,
    data: { sessionID: "ses_utf8", title: "OpenCode concluiu uma execução" },
  });

  assert.equal(calls[0].body.display_name, "Revisão da sessão");
  assert.equal(calls[2].body.display_name, undefined);
  assert.equal(calls[1].body.title, "Sessão OpenCode criada");
  assert.equal(calls[3].body.title, "Ciclo de execução OpenCode concluído");
  assert.equal(calls[1].body.event_id, "opencode:evt_created_utf8");
  assert.equal(calls[3].body.event_id, "opencode:evt_completed_utf8");
});

test("generic lifecycle text is not accepted as a session title", async () => {
  const { report, calls } = setup(async (url) =>
    url.endsWith("/api/v1/sessions")
      ? response({ id: "cosmos-session-generic-title" })
      : response({ accepted: true }),
  );

  await report({
    id: "evt_generic_title",
    type: "session.created",
    created: 1797076800000,
    data: { sessionID: "ses_generic_title", title: "OpenCode concluiu uma execução" },
  });

  assert.equal(calls[0].body.display_name, "Sessão OpenCode");
});

test("separate execution cycles in one session are all preserved", async () => {
  const { report, calls } = setup(async (url) =>
    url.endsWith("/api/v1/sessions")
      ? response({ id: "cosmos-session-multiple-cycles" })
      : response({ accepted: true }),
  );

  for (const [suffix, type, created] of [
    ["1", "session.execution.started", 1797076801000],
    ["2", "session.execution.succeeded", 1797076802000],
    ["3", "session.execution.started", 1797076803000],
    ["4", "session.execution.succeeded", 1797076804000],
  ]) {
    await report({
      id: "evt_cycle_" + suffix,
      type,
      created,
      data: { sessionID: "ses_multiple_cycles" },
    });
  }

  assert.equal(calls.filter((call) => call.url.endsWith("/api/v1/events")).length, 4);
  assert.deepEqual(
    calls.filter((call) => call.url.endsWith("/api/v1/events")).map((call) => call.body.event_type),
    ["task.started", "task.completed", "task.started", "task.completed"],
  );
});

test("session usage updates read model and token totals without reading message content", async () => {
  const snapshot = {
    id: "ses_usage",
    model: { providerID: "ollama", id: "qwen2.5-coder:3b" },
    tokens: {
      input: 1200,
      output: 300,
      reasoning: 40,
      cache: { read: 500, write: 100 },
    },
  };
  const { report, calls } = setup(
    async () => response({ id: "cosmos-session-usage" }),
    { getSession: async (sessionID) => {
      assert.equal(sessionID, "ses_usage");
      return snapshot;
    } },
  );

  await report({
    id: "evt_usage_updated",
    type: "session.usage.updated",
    created: 1797076806000,
    data: { sessionID: "ses_usage" },
  });

  assert.equal(calls.length, 1);
  assert.equal(calls[0].body.model, "ollama/qwen2.5-coder:3b");
  assert.deepEqual(calls[0].body.usage, {
    input_tokens: 1200,
    output_tokens: 300,
    reasoning_tokens: 40,
    cache_read_tokens: 500,
    cache_write_tokens: 100,
  });
  assert.equal(JSON.stringify(calls[0].body).includes("private"), false);
});

test("model selection refreshes model metadata without changing the current session status", async () => {
  const { report, calls } = setup(
    async () => response({ id: "cosmos-session-model" }),
    { getSession: async () => ({
      id: "ses_model",
      model: { providerID: "anthropic", id: "claude-sonnet" },
    }) },
  );

  await report({
    id: "evt_model_selected",
    type: "session.model.selected",
    created: 1797076807000,
    data: { sessionID: "ses_model" },
  });

  assert.equal(calls.length, 1);
  assert.equal(calls[0].body.model, "anthropic/claude-sonnet");
  assert.equal(Object.hasOwn(calls[0].body, "status"), false);
});

test("metadata-only updates preserve unavailable usage fields", async () => {
  const { report, calls } = setup(
    async () => response({ id: "cosmos-session-partial" }),
    { getSession: async () => ({
      id: "ses_partial",
      tokens: { input: 25, output: 10, cache: {} },
    }) },
  );

  await report({
    id: "evt_usage_partial",
    type: "session.usage.updated",
    created: 1797076808000,
    data: { sessionID: "ses_partial" },
  });

  assert.deepEqual(calls[0].body.usage, {
    input_tokens: 25,
    output_tokens: 10,
  });
});

test("session metadata lookup failure does not prevent lifecycle reporting", async () => {
  const { report, calls } = setup(
    async (url) => url.endsWith("/api/v1/sessions")
      ? response({ id: "cosmos-session-fallback" })
      : response({ accepted: true }),
    { getSession: async () => { throw new Error("metadata unavailable"); } },
  );

  await report({
    id: "evt_created_without_metadata",
    type: "session.created",
    created: 1797076809000,
    data: { sessionID: "ses_no_metadata", title: "Sessão sem metadados" },
  });

  assert.equal(calls.length, 2);
  assert.equal(calls[0].body.display_name, "Sessão sem metadados");
  assert.equal(calls[0].body.model, undefined);
  assert.equal(calls[0].body.usage, undefined);
});
