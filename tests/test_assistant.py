import json
import tempfile
import unittest
from datetime import datetime

from mosaed.ai import AIClient, AIError
from mosaed.assistant import Assistant
from mosaed.notes import NotesStore
from mosaed.sysinfo import now_text, today_text


class FakeResponse:
    def __init__(self, payload):
        self._data = json.dumps(payload).encode("utf-8")

    def read(self):
        return self._data

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def fake_opener(payload):
    calls = []

    def _open(req, timeout=30):
        calls.append(req)
        return FakeResponse(payload)

    _open.calls = calls
    return _open


class TestAIClient(unittest.TestCase):
    def test_not_configured_without_key(self):
        client = AIClient(api_key="")
        self.assertFalse(client.configured)
        with self.assertRaises(AIError):
            client.chat([{"role": "user", "content": "hi"}])

    def test_request_shape_and_reply(self):
        payload = {"choices": [{"message": {"content": "Hello there!"}}]}
        opener = fake_opener(payload)
        client = AIClient(api_key="k", base_url="https://x.test/v1",
                          model="m", opener=opener)
        reply = client.chat([{"role": "user", "content": "hi"}])
        self.assertEqual(reply, "Hello there!")
        req = opener.calls[0]
        self.assertEqual(req.full_url, "https://x.test/v1/chat/completions")
        self.assertEqual(req.headers["Authorization"], "Bearer k")
        body = json.loads(req.data.decode("utf-8"))
        self.assertEqual(body["model"], "m")
        self.assertEqual(body["messages"][-1]["content"], "hi")


class TestAssistant(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.assistant = Assistant(ai=AIClient(api_key=""),
                                   home=self.tmp.name,
                                   notes_dir=self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_time_and_date(self):
        self.assertIn("It's", self.assistant.handle("what time is it"))
        self.assertIn("Today is", self.assistant.handle("what's today"))

    def test_notes_flow(self):
        self.assertIn("Noted", self.assistant.handle("add note call Ahmed tomorrow"))
        self.assertIn("call Ahmed tomorrow", self.assistant.handle("show notes"))
        self.assertIn("Cleared", self.assistant.handle("clear notes"))

    def test_reminder_is_honest_about_no_alarm(self):
        reply = self.assistant.handle("remind me about the doctor")
        self.assertIn("no background alarm", reply)

    def test_ai_fallback_without_key(self):
        reply = self.assistant.handle("what is the capital of Japan?")
        self.assertIn("MOSAED_API_KEY", reply)

    def test_organize_missing_folder(self):
        reply = self.assistant.handle("organize no_such_folder")
        self.assertIn("can't find a folder", reply)

    def test_exit(self):
        self.assertEqual(self.assistant.handle("exit"), "__EXIT__")


class TestSysInfo(unittest.TestCase):
    def test_formats(self):
        now = datetime(2026, 11, 30, 15, 5)
        self.assertEqual(now_text(now), "It's 3:05 PM")
        self.assertEqual(today_text(now), "Today is Monday, November 30, 2026")


class TestNotesStore(unittest.TestCase):
    def test_add_list_clear(self):
        with tempfile.TemporaryDirectory() as d:
            store = NotesStore(d)
            store.add("call Ahmed")
            store.add("doctor", kind="reminder")
            self.assertEqual(len(store.list()), 2)
            self.assertEqual(len(store.list("reminder")), 1)
            self.assertEqual(store.clear("note"), 1)
            self.assertEqual(len(store.list()), 1)


if __name__ == "__main__":
    unittest.main()
