import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright


API_DIR = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def acc_server(tmp_path_factory):
    database_path = tmp_path_factory.mktemp("acc-browser") / "browser-test.db"
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]

    env = os.environ.copy()
    env["ACC_API_KEY"] = "browser-test-secret-key"
    env["ACC_DATABASE_URL"] = f"sqlite:///{database_path.as_posix()}"
    env["PYTHONPATH"] = str(API_DIR)

    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
        ],
        cwd=API_DIR,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    base_url = f"http://127.0.0.1:{port}"

    try:
        deadline = time.monotonic() + 25
        while time.monotonic() < deadline:
            if process.poll() is not None:
                output = process.stdout.read() if process.stdout else ""
                raise RuntimeError(f"ACC server exited during startup:\n{output}")
            try:
                with urllib.request.urlopen(f"{base_url}/health", timeout=1) as response:
                    if response.status == 200:
                        break
            except (urllib.error.URLError, TimeoutError):
                time.sleep(0.25)
        else:
            output = process.stdout.read() if process.stdout else ""
            raise RuntimeError(f"ACC server did not become ready:\n{output}")

        yield base_url
    finally:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)


def test_dashboard_login_navigation_and_logout(acc_server):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page()
        page_errors = []
        page.on("pageerror", lambda error: page_errors.append(str(error)))

        try:
            page.goto(acc_server, wait_until="domcontentloaded")
            expect(page.locator("#acc-auth-overlay")).to_be_visible()

            page.locator("#acc-auth-key").fill("wrong-secret-key")
            page.locator("#acc-auth-submit").click()
            expect(page.locator("#acc-auth-status")).to_contain_text("Chave incorreta")

            page.locator("#acc-auth-key").fill("browser-test-secret-key")
            page.locator("#acc-auth-submit").click()
            expect(page.locator("#acc-auth-overlay")).to_be_hidden()
            expect(page.locator("#acc-logout")).to_be_visible()
            expect(page.locator("#appShell")).to_be_visible()
            expect(page.locator("#topbarTitle")).to_have_text("INÍCIO")

            page.locator("#sidebarNav").get_by_role("button", name="Agentes").click()
            expect(page.locator("#topbarTitle")).to_have_text("AGENTES")
            expect(page.locator("#viewContainer")).to_contain_text("DADOS REAIS")
            expect(page.locator("body")).to_contain_text("NÚCLEO LOCAL")

            authenticated_response = page.request.get(f"{acc_server}/api/v1/agents")
            assert authenticated_response.status == 200

            page.locator("#sidebarNav").get_by_role("button", name="Sessões").click()
            expect(page.locator("#topbarTitle")).to_have_text("SESSÕES")
            expect(page.locator("#viewContainer")).to_contain_text("Nenhuma sessão recebida ainda")

            session_payload = {
                "provider": "browser-e2e",
                "external_session_id": "browser-session-001",
                "agent_id": "browser-test-agent",
                "agent_name": "Agente Browser",
                "display_name": "Sessão E2E",
                "project_name": "Projeto E2E",
                "status": "active",
                "started_at": "2026-12-09T10:00:00Z",
                "last_activity_at": "2026-12-09T10:05:00Z",
                "usage": {"input_tokens": 100, "output_tokens": 25}
            }
            created_session = page.evaluate(
                """async (payload) => {
                    const response = await fetch("/api/v1/sessions", {
                        method: "POST",
                        credentials: "same-origin",
                        headers: {"Content-Type": "application/json"},
                        body: JSON.stringify(payload)
                    });
                    return {status: response.status, body: await response.json()};
                }""",
                session_payload,
            )
            assert created_session["status"] == 200
            page.locator("[data-acc-session-refresh]").click()
            expect(page.locator("#viewContainer")).to_contain_text("Sessão E2E")
            expect(page.locator("#viewContainer")).to_contain_text("Projeto E2E")
            expect(page.locator("#viewContainer")).to_contain_text("125")

            event_payload = {
                "agent_id": "browser-test-agent",
                "agent_name": "Agente Browser",
                "session_id": created_session["body"]["id"],
                "event_type": "task.started",
                "title": "Evento vinculado à sessão",
                "timestamp": "2026-12-09T10:06:00Z"
            }
            created_event = page.evaluate(
                """async (payload) => {
                    const response = await fetch("/api/v1/events", {
                        method: "POST",
                        credentials: "same-origin",
                        headers: {"Content-Type": "application/json"},
                        body: JSON.stringify(payload)
                    });
                    return {status: response.status, body: await response.json()};
                }""",
                event_payload,
            )
            assert created_event["status"] == 201
            page.locator("[data-acc-session-events]").click()
            expect(page.locator("#acc-session-events")).to_contain_text("Evento vinculado à sessão")

            page.locator("#sidebarNav").get_by_role("button", name="Tarefas").click()
            expect(page.locator("#topbarTitle")).to_have_text("TAREFAS")
            expect(page.locator("#acc-real-task-panel")).to_be_visible()
            expect(page.locator("[data-acc-create]")).to_be_enabled()
            page.locator("[data-acc-action]").select_option("open_notepad")
            page.locator("[data-acc-create]").click()
            expect(page.locator("#acc-real-task-panel")).to_contain_text("Abrir o Bloco de Notas")
            expect(page.locator("#acc-real-task-panel")).to_contain_text("AGUARDANDO APROVAÇÃO")
            page.locator("[data-acc-decision='approve']").click()
            expect(page.locator("#acc-real-task-panel")).to_contain_text("NA FILA")
            page.locator("[data-acc-cancel]").click()
            expect(page.locator("#acc-real-task-panel")).to_contain_text("CANCELADA")

            page.locator("#acc-logout").click()
            expect(page.locator("#acc-auth-overlay")).to_be_visible()
            unauthenticated_response = page.request.get(f"{acc_server}/api/v1/agents")
            assert unauthenticated_response.status == 401

            assert page_errors == []
        finally:
            browser.close()
