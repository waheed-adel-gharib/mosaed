import io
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
            client.chat([{"role": "user", "content": "اهلا"}])

    def test_request_shape_and_reply(self):
        payload = {"choices": [{"message": {"content": "اهلا بيك!"}}]}
        opener = fake_opener(payload)
        client = AIClient(api_key="k", base_url="https://x.test/v1",
                          model="m", opener=opener)
        reply = client.chat([{"role": "user", "content": "اهلا"}])
        self.assertEqual(reply, "اهلا بيك!")
        req = opener.calls[0]
        self.assertEqual(req.full_url, "https://x.test/v1/chat/completions")
        self.assertEqual(req.headers["Authorization"], "Bearer k")
        body = json.loads(req.data.decode("utf-8"))
        self.assertEqual(body["model"], "m")
        self.assertEqual(body["messages"][-1]["content"], "اهلا")


class TestAssistant(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.assistant = Assistant(ai=AIClient(api_key=""),
                                   home=self.tmp.name,
                                   notes_dir=self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_time_and_date(self):
        self.assertIn("الساعه", self.assistant.handle("الساعة كام"))
        self.assertIn("النهارده", self.assistant.handle("النهارده ايه"))

    def test_notes_flow(self):
        self.assertIn("سجلت", self.assistant.handle("سجل ملاحظة اكلم احمد بكره"))
        listed = self.assistant.handle("اعرض ملاحظاتي")
        self.assertIn("اكلم احمد بكره", listed)
        self.assertIn("مسحت", self.assistant.handle("امسح الملاحظات"))

    def test_reminder_is_honest_about_no_alarm(self):
        reply = self.assistant.handle("فكرني بمعاد الدكتور")
        self.assertIn("مفيش منبه", reply)

    def test_ai_fallback_without_key(self):
        reply = self.assistant.handle("ايه عاصمة اليابان؟")
        self.assertIn("MOSAED_API_KEY", reply)

    def test_organize_missing_folder(self):
        reply = self.assistant.handle("رتب فولدر مش_موجود_خالص")
        self.assertIn("مش لاقي فولدر", reply)

    def test_exit(self):
        self.assertEqual(self.assistant.handle("خروج"), "__EXIT__")


class TestSysInfo(unittest.TestCase):
    def test_formats(self):
        now = datetime(2026, 11, 30, 15, 5)
        self.assertEqual(now_text(now), "الساعه دلوقتي 3:05 مساءً")
        self.assertEqual(today_text(now), "النهارده الاثنين 30 نوفمبر 2026")


class TestNotesStore(unittest.TestCase):
    def test_add_list_clear(self):
        with tempfile.TemporaryDirectory() as d:
            store = NotesStore(d)
            store.add("ملاحظه", kind="note")
            store.add("تذكير", kind="reminder")
            self.assertEqual(len(store.list("note")), 1)
            self.assertEqual(len(store.list("reminder")), 1)
            self.assertEqual(store.clear("note"), 1)
            self.assertEqual(len(store.list()), 1)


if __name__ == "__main__":
    unittest.main()
