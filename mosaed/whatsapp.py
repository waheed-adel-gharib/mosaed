"""Official WhatsApp bot via the Meta WhatsApp Business Cloud API.

- Receiving: HTTP webhook (GET verification + POST messages).
- Sending: Graph API (POST /{phone_number_id}/messages).
- Secrets come from environment variables only: WHATSAPP_VERIFY_TOKEN,
  WHATSAPP_ACCESS_TOKEN, WHATSAPP_PHONE_NUMBER_ID.
- No unofficial WhatsApp libraries (account ban risk).
- Safety: every message passes through guard.Guard: only owner IDs in
  MOSAED_OWNER_IDS can trigger anything, and risky commands need a YES
  confirmation first.
- Voice notes: audio messages are downloaded from the Graph API and
  transcribed with the configured speech API (MOSAED_API_KEY), then the
  transcript is handled like a typed command.
"""
import json
import mimetypes
import os
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

from . import voice
from .guard import Guard

NON_TEXT_REPLY = "I can only handle text and voice messages for now."


class WhatsAppSender:
    """Sends text messages through the Cloud API."""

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
                "Missing WhatsApp settings: WHATSAPP_ACCESS_TOKEN / WHATSAPP_PHONE_NUMBER_ID")
        return self._post(f"{self.phone_number_id}/messages", {
            "messaging_product": "whatsapp",
            "to": to,
            "type": "text",
            "text": {"body": text},
        }, timeout=timeout)

    def _post(self, path, body, timeout=30):
        url = f"https://graph.facebook.com/{self.api_version}/{path}"
        req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.token}",
        })
        try:
            with self._opener(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", "replace")[:300]
            raise RuntimeError(f"WhatsApp API call failed ({e.code}): {detail}") from e

    def download_media(self, media_id, dest_dir=None, timeout=60):
        """Download a media file (e.g. a voice note). Returns the file path."""
        if not self.configured:
            raise RuntimeError(
                "Missing WhatsApp settings: WHATSAPP_ACCESS_TOKEN / WHATSAPP_PHONE_NUMBER_ID")
        info = self._get(media_id, timeout=timeout)
        media_url = info.get("url", "")
        if not media_url:
            raise RuntimeError("WhatsApp API returned no media URL.")
        req = urllib.request.Request(
            media_url, headers={"Authorization": f"Bearer {self.token}"})
        suffix = mimetypes.guess_extension(info.get("mime_type", "")) or ".bin"
        dest_dir = dest_dir or tempfile.mkdtemp(prefix="mosaed-wa-")
        dest = os.path.join(dest_dir, f"voice{suffix}")
        try:
            with self._opener(req, timeout=timeout) as resp, open(dest, "wb") as f:
                f.write(resp.read())
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"Media download failed ({e.code}).") from e
        return dest

    def _get(self, path, timeout=30):
        url = f"https://graph.facebook.com/{self.api_version}/{path}"
        req = urllib.request.Request(
            url, headers={"Authorization": f"Bearer {self.token}"})
        try:
            with self._opener(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", "replace")[:300]
            raise RuntimeError(f"WhatsApp API call failed ({e.code}): {detail}") from e


def extract_messages(payload):
    """Pull text messages out of a Meta webhook payload."""
    out = []
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            for msg in value.get("messages", []):
                out.append({
                    "from": msg.get("from", ""),
                    "type": msg.get("type", ""),
                    "text": (msg.get("text") or {}).get("body", ""),
                    "audio_id": (msg.get("audio") or {}).get("id", ""),
                })
    return out


def make_handler(assistant, sender, verify_token, guard=None, transcriber=None):
    guard = guard or Guard()
    transcriber = transcriber or voice.transcribe_file

    def resolve_text(msg):
        """Turn an incoming message into command text, transcribing audio."""
        if msg["type"] == "text":
            return msg["text"]
        if msg["type"] == "audio" and msg["audio_id"]:
            try:
                path = sender.download_media(msg["audio_id"])
                return transcriber(path)
            except (RuntimeError, voice.VoiceError) as e:
                return f"__ERROR__:{e}"
        return None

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
                text = resolve_text(msg)
                if text is None:
                    reply = NON_TEXT_REPLY
                elif text.startswith("__ERROR__:"):
                    reply = ("I got your voice note but could not transcribe it: "
                             f"{text[len('__ERROR__:'):]}")
                else:
                    reply = guard.handle(msg["from"], text, assistant)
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
        raise SystemExit("Set WHATSAPP_VERIFY_TOKEN first (see .env.example).")
    assistant = assistant or Assistant()
    sender = sender or WhatsAppSender()
    print(f"WhatsApp bot listening on http://{host}:{port}/webhook")
    print("For local testing expose it with: ngrok http", port)
    try:
        HTTPServer((host, port), make_handler(assistant, sender, verify_token)).serve_forever()
    except KeyboardInterrupt:
        pass
