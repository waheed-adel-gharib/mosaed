"""اختبارات بوت واتساب بحمولات محاكاه محلية (مفيش اتصال حقيقي بميتا)."""
import json
import threading
import unittest
import urllib.error
import urllib.request
from http.server import HTTPServer

from mosaed.whatsapp import WhatsAppSender, extract_messages, make_handler

VERIFY_TOKEN = "test-verify-token"


class FakeAssistant:
    def handle(self, text):
        return f"رد: {text}"


class FakeSender:
    def __init__(self):
        self.sent = []

    def send(self, to, text):
        self.sent.append((to, text))
        return {"messages": [{"id": "wamid.test"}]}


SAMPLE_PAYLOAD = {
    "entry": [{
        "changes": [{
            "value": {
                "messages": [{
                    "from": "201006159084",
                    "id": "wamid.x",
                    "type": "text",
                    "text": {"body": "السلام عليكم"},
                }],
            },
        }],
    }],
}


class TestWebhook(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sender = FakeSender()
        handler = make_handler(FakeAssistant(), cls.sender, VERIFY_TOKEN)
        cls.server = HTTPServer(("127.0.0.1", 0), handler)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def url(self, path):
        return f"http://127.0.0.1:{self.port}{path}"

    def test_verify_ok(self):
        q = f"hub.mode=subscribe&hub.verify_token={VERIFY_TOKEN}&hub.challenge=abc123"
        with urllib.request.urlopen(self.url(f"/webhook?{q}")) as resp:
            self.assertEqual(resp.status, 200)
            self.assertEqual(resp.read(), b"abc123")

    def test_verify_wrong_token_forbidden(self):
        q = "hub.mode=subscribe&hub.verify_token=wrong&hub.challenge=abc123"
        with self.assertRaises(urllib.error.HTTPError) as cm:
            urllib.request.urlopen(self.url(f"/webhook?{q}"))
        self.assertEqual(cm.exception.code, 403)

    def test_post_text_message_replies(self):
        data = json.dumps(SAMPLE_PAYLOAD).encode("utf-8")
        req = urllib.request.Request(self.url("/webhook"), data=data,
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req) as resp:
            self.assertEqual(resp.status, 200)
        self.assertEqual(self.sender.sent[-1],
                         ("201006159084", "رد: السلام عليكم"))

    def test_post_status_update_no_reply(self):
        before = len(self.sender.sent)
        data = json.dumps({"entry": [{"changes": [{"value": {"statuses": []}}]}]}).encode()
        req = urllib.request.Request(self.url("/webhook"), data=data,
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req) as resp:
            self.assertEqual(resp.status, 200)
        self.assertEqual(len(self.sender.sent), before)

    def test_extract_messages(self):
        msgs = extract_messages(SAMPLE_PAYLOAD)
        self.assertEqual(msgs[0]["from"], "201006159084")
        self.assertEqual(msgs[0]["text"], "السلام عليكم")


class TestSenderConfig(unittest.TestCase):
    def test_unconfigured_raises(self):
        sender = WhatsAppSender(token="", phone_number_id="")
        with self.assertRaises(RuntimeError):
            sender.send("2010", "اهلا")

    def test_request_shape(self):
        calls = []

        class Resp:
            def read(self):
                return b'{"messages":[{"id":"wamid.y"}]}'

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        def opener(req, timeout=30):
            calls.append(req)
            return Resp()

        sender = WhatsAppSender(token="tok", phone_number_id="123", opener=opener)
        sender.send("201006159084", "اهلا")
        req = calls[0]
        self.assertIn("graph.facebook.com", req.full_url)
        self.assertIn("/123/messages", req.full_url)
        self.assertEqual(req.headers["Authorization"], "Bearer tok")
        body = json.loads(req.data.decode("utf-8"))
        self.assertEqual(body["to"], "201006159084")
        self.assertEqual(body["text"]["body"], "اهلا")


if __name__ == "__main__":
    unittest.main()
