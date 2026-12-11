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
  assert.equal(calls.length, 3);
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
