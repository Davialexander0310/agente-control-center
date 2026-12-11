import test from "node:test";
import assert from "node:assert/strict";
import { createCosmosReporter } from "../cosmos-reporter.mjs";

function setup(fetchImpl) {
  const warnings = [];
  const report = createCosmosReporter({
    apiUrl: "http://127.0.0.1:8000/",
    apiKey: "test-only-secret",
    directory: "C:/workspace/projeto-demo",
    fetchImpl,
    clock: () => new Date("2026-12-11T12:00:00.000Z"),
    logger: { warn: (...args) => warnings.push(args) },
  });
  return { report, warnings };
}

function response(body, ok = true, status = 200) {
  return {
    ok,
    status,
    json: async () => body,
  };
}

test("session.created upserts a session and links a lifecycle event", async () => {
  const calls = [];
  const { report } = setup(async (url, options) => {
    calls.push({ url, options, body: JSON.parse(options.body) });
    if (url.endsWith("/api/v1/sessions")) return response({ id: "cosmos-session-1" });
    return response({ accepted: true });
  });

  await report({
    type: "session.created",
    created: 1797076800000,
    data: {
      id: "ses_abc123",
      title: "Revisar API",
      time: { created: 1797076700000 },
    },
  });

  assert.equal(calls.length, 2);
  assert.equal(calls[0].url, "http://127.0.0.1:8000/api/v1/sessions");
  assert.equal(calls[0].body.provider, "opencode");
  assert.equal(calls[0].body.external_session_id, "ses_abc123");
  assert.equal(calls[0].body.project_name, "projeto-demo");
  assert.equal(calls[0].body.status, "active");
  assert.equal(calls[1].body.event_type, "session.started");
  assert.equal(calls[1].body.session_id, "cosmos-session-1");
  assert.equal(calls[0].options.headers["X-API-Key"], "test-only-secret");

  const serialized = calls.map((call) => call.options.body).join(" ");
  assert.doesNotMatch(serialized, /prompt|messages|tool arguments|C:\\workspace/i);
});

test("session.idle updates status without inventing an event type", async () => {
  const calls = [];
  const { report } = setup(async (url, options) => {
    calls.push({ url, body: JSON.parse(options.body) });
    return response({ id: "cosmos-session-2" });
  });

  await report({
    type: "session.idle",
    created: 1797076800000,
    data: { sessionID: "ses_idle" },
  });

  assert.equal(calls.length, 1);
  assert.equal(calls[0].body.status, "idle");
});

test("failed execution becomes an accepted COSMOS error event", async () => {
  const calls = [];
  const { report } = setup(async (url, options) => {
    calls.push({ url, body: JSON.parse(options.body) });
    return url.endsWith("/api/v1/sessions")
      ? response({ id: "cosmos-session-3" })
      : response({ accepted: true });
  });

  await report({
    type: "session.execution.failed",
    created: 1797076800000,
    data: { info: { id: "ses_failed", title: "Teste" } },
  });

  assert.equal(calls.length, 2);
  assert.equal(calls[1].body.event_type, "error.raised");
  assert.equal(calls[1].body.severity, "warning");
});

test("unknown events and events without a session ID are ignored", async () => {
  let calls = 0;
  const { report } = setup(async () => {
    calls += 1;
    return response({});
  });

  await report({ type: "session.text.delta", data: { text: "private text" } });
  await report({ type: "session.created", data: {} });

  assert.equal(calls, 0);
});

test("does not send an event if the session upsert fails", async () => {
  const calls = [];
  const { report } = setup(async (url, options) => {
    calls.push(url);
    return response({}, false, 422);
  });

  await report({
    type: "session.created",
    created: 1797076800000,
    data: { id: "ses_invalid" },
  });

  assert.equal(calls.length, 1);
  assert.ok(calls[0].endsWith("/api/v1/sessions"));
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
    type: "session.created",
    created: 1797076800000,
    data: { id: "ses_no_key" },
  });

  assert.equal(calls, 0);
  assert.equal(warnings.length, 1);
});
