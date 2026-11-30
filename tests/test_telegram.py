"""Telegram bot tests with locally simulated payloads (no real Telegram calls)."""
import json
import threading
import unittest
import urllib.request
from http.server import HTTPServer

from mosaed.guard import Guard
from mosaed.telegram import TelegramSender, extract_messages, make_handler

OWNER = "424242"


class FakeAssistant:
    def handle(self, text):
        return f"reply: {text}"


class FakeSender:
    def __init__(self):
        self.sent = []

    def send(self, chat_id, text):
        self.sent.append((chat_id, text))
        return {"ok": True}


def make_update(text="hello", sender_id=OWNER, chat_id=111):
    return {"update_id": 1, "message": {
        "message_id": 5,
        "from": {"id": int(sender_id)},
        "chat": {"id": chat_id},
        "text": text,
    }}


class TestTelegramWebhook(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sender = FakeSender()
        handler = make_handler(FakeAssistant(), cls.sender, guard=Guard([OWNER]))
        cls.server = HTTPServer(("127.0.0.1", 0), handler)
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def post(self, payload):
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}/webhook", data=data,
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req) as resp:
            self.assertEqual(resp.status, 200)

    def test_text_message_replies(self):
        self.post(make_update("hello"))
        self.assertEqual(self.sender.sent[-1], (111, "reply: hello"))

    def test_stranger_is_refused(self):
        self.post(make_update("open calculator", sender_id="999999"))
        self.assertEqual(self.sender.sent[-1][1],
                         "Sorry, I only take commands from my owner.")

    def test_extract_messages(self):
        msgs = extract_messages(make_update("hi there"))
        self.assertEqual(msgs[0]["from"], OWNER)
        self.assertEqual(msgs[0]["text"], "hi there")
        self.assertEqual(msgs[0]["chat_id"], 111)

    def test_voice_update_extracted(self):
        update = make_update()
        del update["message"]["text"]
        update["message"]["voice"] = {"file_id": "file-1"}
        msgs = extract_messages(update)
        self.assertEqual(msgs[0]["type"], "audio")
        self.assertEqual(msgs[0]["audio_id"], "file-1")


class TestTelegramSender(unittest.TestCase):
    def test_unconfigured_raises(self):
        with self.assertRaises(RuntimeError):
            TelegramSender(token="").send(111, "hi")

    def test_request_shape(self):
        calls = []

        class Resp:
            def read(self):
                return b'{"ok": true}'

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        def opener(req, timeout=30):
            calls.append(req)
            return Resp()

        TelegramSender(token="tok", opener=opener).send(111, "hi")
        req = calls[0]
        self.assertEqual(req.full_url, "https://api.telegram.org/bottok/sendMessage")
        self.assertEqual(json.loads(req.data.decode())["text"], "hi")


if __name__ == "__main__":
    unittest.main()
