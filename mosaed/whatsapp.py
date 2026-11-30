"""بوت واتساب رسمي عبر Meta WhatsApp Business Cloud API.

- استقبال الرسايل: Webhook على HTTP (تحقق GET + رسايل POST).
- إرسال الردود: Graph API (POST /{phone_number_id}/messages).
- المفاتيح من متغيرات البيئة فقط: WHATSAPP_VERIFY_TOKEN,
  WHATSAPP_ACCESS_TOKEN, WHATSAPP_PHONE_NUMBER_ID.
- ممنوع استخدام مكتبات واتساب غير رسمية (خطر حظر الرقم).
"""
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

NON_TEXT_REPLY = "وصلتني رساله مش مكتوبه، لسه بفهم الكلام المكتوب بس."


class WhatsAppSender:
    """بيبعت رسايل نصية عبر Cloud API."""

    def __init__(self, token=None, phone_number_id=None, api_version=None, opener=None):
        self.token = token if token is not None else os.environ.get("WHATSAPP_ACCESS_TOKEN", "")
        self.phone_number_id = (phone_number_id
                                or os.environ.get("WHATSAPP_PHONE_NUMBER_ID", ""))
        self.api_version = api_version or os.environ.get("WHATSAPP_API_VERSION", "v21.0")
        self._opener = opener or urllib.request.urlopen

    @property
    def configured(self):
        return bool(self.token and self.phone_number_id)

    def send(self, to, text, timeout=30):
        if not self.configured:
            raise RuntimeError(
                "إعدادات واتساب ناقصه: WHATSAPP_ACCESS_TOKEN / WHATSAPP_PHONE_NUMBER_ID")
        url = (f"https://graph.facebook.com/{self.api_version}/"
               f"{self.phone_number_id}/messages")
        body = json.dumps({
            "messaging_product": "whatsapp",
            "to": to,
            "type": "text",
            "text": {"body": text},
        }).encode("utf-8")
        req = urllib.request.Request(url, data=body, headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.token}",
        })
        try:
            with self._opener(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", "replace")[:300]
            raise RuntimeError(f"فشل إرسال الرساله ({e.code}): {detail}") from e


def extract_messages(payload):
    """يطلّع الرسايل النصية من webhook payload بتاع ميتا."""
    out = []
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            for msg in value.get("messages", []):
                out.append({
                    "from": msg.get("from", ""),
                    "type": msg.get("type", ""),
                    "text": (msg.get("text") or {}).get("body", ""),
                })
    return out


def make_handler(assistant, sender, verify_token):
    class Handler(BaseHTTPRequestHandler):
        def _send(self, code, body=b""):
            if isinstance(body, str):
                body = body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            query = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            mode = query.get("hub.mode", [""])[0]
            token = query.get("hub.verify_token", [""])[0]
            challenge = query.get("hub.challenge", [""])[0]
            if mode == "subscribe" and token == verify_token:
                self._send(200, challenge)
            else:
                self._send(403, "forbidden")

        def do_POST(self):
            try:
                length = int(self.headers.get("Content-Length") or 0)
                payload = json.loads(self.rfile.read(length) or b"{}")
            except (ValueError, json.JSONDecodeError):
                self._send(400, "bad request")
                return
            for msg in extract_messages(payload):
                text = msg["text"] if msg["type"] == "text" else NON_TEXT_REPLY
                reply = assistant.handle(text) if msg["type"] == "text" else text
                if reply == "__EXIT__":
                    reply = "مع السلامه!"
                try:
                    sender.send(msg["from"], reply)
                except RuntimeError as e:
                    print(f"[whatsapp] {e}")
            self._send(200, "ok")

        def log_message(self, fmt, *args):
            pass

    return Handler


def run(host="0.0.0.0", port=None, assistant=None, sender=None):
    from .assistant import Assistant

    port = int(port or os.environ.get("WHATSAPP_PORT") or 8000)
    verify_token = os.environ.get("WHATSAPP_VERIFY_TOKEN", "")
    if not verify_token:
        raise SystemExit("ظبط WHATSAPP_VERIFY_TOKEN الأول (شوف .env.example).")
    assistant = assistant or Assistant()
    sender = sender or WhatsAppSender()
    if not sender.configured:
        print("[whatsapp] تحذير: WHATSAPP_ACCESS_TOKEN / WHATSAPP_PHONE_NUMBER_ID "
              "مش متظبطين، الردود مش هتتبعت.")
    server = HTTPServer((host, port), make_handler(assistant, sender, verify_token))
    print(f"بوت واتساب شغال على http://{host}:{port}/webhook")
    print("للتجربه المحليه استخدم ngrok: ngrok http", port)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
