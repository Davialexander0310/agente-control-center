import io
import json
import tempfile
import unittest
import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from acc_cursor_hook import handle, read_state


class CursorHookTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.state_patch = patch("acc_cursor_hook.STATE_DIR", __import__("pathlib").Path(self.temp.name))
        self.file_patch = patch("acc_cursor_hook.STATE_FILE", __import__("pathlib").Path(self.temp.name) / "state.json")
        self.key_patch = patch("acc_cursor_hook.API_KEY", "test-key")
        self.state_patch.start()
        self.file_patch.start()
        self.key_patch.start()
        self.addCleanup(self.temp.cleanup)
        self.addCleanup(self.state_patch.stop)
        self.addCleanup(self.file_patch.stop)
        self.addCleanup(self.key_patch.stop)

    def test_post_tool_event_sends_only_safe_metadata(self):
        calls = []

        def fake_request(method, path, body=None):
            calls.append((method, path, body))
            if path == "/api/v1/sessions":
                return {"id": "internal-session-id"}
            return {}

        payload = {
            "hook_event_name": "postToolUse",
            "conversation_id": "cursor-conversation-123",
            "model": "model-test",
            "workspace_roots": ["C:/work/demo-project"],
            "tool_name": "Shell",
            "tool_input": {"command": "do-not-send-this"},
            "tool_output": "do-not-send-this-either",
            "duration": 1234,
        }
        with patch("acc_cursor_hook.request", side_effect=fake_request):
            handle(payload)

        event = next(body for _, path, body in calls if path == "/api/v1/events")
        self.assertEqual(event["event_type"], "tool.completed")
        self.assertEqual(event["session_id"], "internal-session-id")
        self.assertEqual(event["payload"]["tool_name"], "Shell")
        self.assertNotIn("do-not-send-this", json.dumps(event))
        self.assertEqual(read_state()["sessions"]["cursor-conversation-123"], "internal-session-id")

    def test_failure_event_excludes_error_details(self):
        calls = []

        def fake_request(method, path, body=None):
            calls.append((method, path, body))
            if path == "/api/v1/sessions":
                return {"id": "internal-session-id"}
            return {}

        payload = {
            "hook_event_name": "postToolUseFailure",
            "conversation_id": "cursor-conversation-failure",
            "tool_name": "Shell",
            "failure_type": "timeout",
            "error_message": "private command output",
        }
        with patch("acc_cursor_hook.request", side_effect=fake_request):
            handle(payload)

        event = next(body for _, path, body in calls if path == "/api/v1/events")
        self.assertEqual(event["event_type"], "tool.failed")
        self.assertEqual(event["payload"]["failure_type"], "timeout")
        self.assertNotIn("private command output", json.dumps(event))

    def test_hook_always_returns_valid_json_on_invalid_input(self):
        from acc_cursor_hook import main
        output = io.StringIO()
        with patch("acc_cursor_hook.sys.stdin", io.StringIO("{invalid")):
            with patch("acc_cursor_hook.sys.stdout", output):
                self.assertEqual(main(), 0)
        self.assertEqual(output.getvalue(), "{}\\n")

    def test_session_start_reports_lifecycle_event(self):
        calls = []

        def fake_request(method, path, body=None):
            calls.append((method, path, body))
            if path == "/api/v1/sessions":
                return {"id": "internal-session-id"}
            return {}

        payload = {
            "hook_event_name": "sessionStart",
            "session_id": "cursor-session-start",
            "composer_mode": "agent",
            "is_background_agent": False,
        }
        with patch("acc_cursor_hook.request", side_effect=fake_request):
            handle(payload)

        event = next(body for _, path, body in calls if path == "/api/v1/events")
        self.assertEqual(event["event_type"], "session.started")
        self.assertEqual(event["session_id"], "internal-session-id")
        self.assertEqual(event["payload"]["composer_mode"], "agent")

    def test_stop_marks_session_idle_not_completed(self):
        calls = []

        def fake_request(method, path, body=None):
            calls.append((method, path, body))
            if path == "/api/v1/sessions":
                return {"id": "internal-session-id"}
            return {}

        payload = {
            "hook_event_name": "stop",
            "conversation_id": "cursor-conversation-stop",
            "status": "completed",
        }
        with patch("acc_cursor_hook.request", side_effect=fake_request):
            handle(payload)

        session_update = [body for _, path, body in calls if path == "/api/v1/sessions"][-1]
        self.assertEqual(session_update["status"], "idle")
        self.assertNotIn("ended_at", session_update)

    def test_session_end_marks_session_completed(self):
        calls = []

        def fake_request(method, path, body=None):
            calls.append((method, path, body))
            if path == "/api/v1/sessions":
                return {"id": "internal-session-id"}
            return {}

        payload = {
            "hook_event_name": "sessionEnd",
            "session_id": "cursor-session-456",
            "reason": "completed",
            "duration_ms": 12000,
        }
        with patch("acc_cursor_hook.request", side_effect=fake_request):
            handle(payload)

        session_update = [body for _, path, body in calls if path == "/api/v1/sessions"][-1]
        self.assertEqual(session_update["status"], "completed")
        self.assertIn("ended_at", session_update)
        ended_event = next(body for _, path, body in calls if path == "/api/v1/events")
        self.assertEqual(ended_event["event_type"], "session.ended")
        self.assertEqual(ended_event["payload"]["duration_ms"], 12000)


if __name__ == "__main__":
    unittest.main()
