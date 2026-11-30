"""Telegram bot via the official Bot API (webhook mode).

- Receiving: HTTP webhook (POST updates from Telegram).
- Sending: Bot API (POST https://api.telegram.org/bot<token>/sendMessage).
- Secrets come from environment variables only: TELEGRAM_BOT_TOKEN.
- Safety: same guard as WhatsApp (guard.Guard): only owner IDs in
  MOSAED_OWNER_IDS (Telegram numeric user IDs) can trigger anything, and
  risky commands need a YES confirmation first.
- Voice messages: downloaded via getFile + the file endpoint, transcribed
  with the configured speech API (MOSAED_API_KEY), then handled like text.
"""
import json
import os
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

from . import voice
from .guard import Guard

NON_TEXT_REPLY = "I can only handle text and voice messages for now."


class TelegramSender:
    """Sends messages and downloads files through the Telegram Bot API."""

    def __init__(self, token=None, opener=None):
        self.token = token if token is not None else os.environ.get("TELEGRAM_BOT_TOKEN", "")
        self._opener = opener or urllib.request.urlopen

    @property
    def configured(self):
        return bool(self.token)

    def _api(self, method, body=None, timeout=30, raw=False):
        if not self.configured:
            raise RuntimeError("Missing Telegram setting: TELEGRAM_BOT_TOKEN")
        url = f"https://api.telegram.org/bot{self.token}/{method}"
        data = json.dumps(body).encode("utf-8") if body is not None else None
        headers = {"Content-Type": "application/json"} if data else {}
        req = urllib.request.Request(url, data=data, headers=headers)
        try:
            with self._opener(req, timeout=timeout) as resp:
                payload = resp.read()
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", "replace")[:300]
            raise RuntimeError(f"Telegram API call failed ({e.code}): {detail}") from e
        return payload if raw else json.loads(payload.decode("utf-8"))

    def send(self, chat_id, text, timeout=30):
        return self._api("sendMessage", {"chat_id": chat_id, "text": text}, timeout=timeout)

    def download_voice(self, file_id, dest_dir=None, timeout=60):
        """Download a voice message file. Returns the file path."""
        info = self._api("getFile", {"file_id": file_id}, timeout=timeout)
        file_path = (info.get("result") or {}).get("file_path", "")
        if not file_path:
            raise RuntimeError("Telegram API returned no file path.")
        url = f"https://api.telegram.org/file/bot{self.token}/{file_path}"
        req = urllib.request.Request(url)
        dest_dir = dest_dir or tempfile.mkdtemp(prefix="mosaed-tg-")
        dest = os.path.join(dest_dir, os.path.basename(file_path) or "voice.oga")
        try:
            with self._opener(req, timeout=timeout) as resp, open(dest, "wb") as f:
                f.write(resp.read())
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"Voice download failed ({e.code}).") from e
        return dest


def extract_messages(payload):
    """Pull text/voice messages out of a Telegram webhook update."""
    out = []
    message = payload.get("message") or payload.get("edited_message") or {}
    if not message:
        return out
    chat_id = (message.get("chat") or {}).get("id")
    sender = message.get("from") or {}
    sender_id = str(sender.get("id", ""))
    if chat_id is None:
        return out
    voice_msg = message.get("voice") or message.get("audio") or {}
    out.append({
        "chat_id": chat_id,
        "from": sender_id,
        "type": "audio" if voice_msg else ("text" if message.get("text") else ""),
        "text": message.get("text", ""),
        "audio_id": voice_msg.get("file_id", ""),
    })
    return out


def make_handler(assistant, sender, guard=None, transcriber=None):
    guard = guard or Guard()
    transcriber = transcriber or voice.transcribe_file

    def resolve_text(msg):
        if msg["type"] == "text":
            return msg["text"]
        if msg["type"] == "audio" and msg["audio_id"]:
            try:
                path = sender.download_voice(msg["audio_id"])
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
                    reply = ("I got your voice message but could not transcribe it: "
                             f"{text[len('__ERROR__:'):]}")
                else:
                    reply = guard.handle(msg["from"], text, assistant)
                try:
                    sender.send(msg["chat_id"], reply)
                except RuntimeError as e:
                    print(f"[telegram] {e}")
            self._send(200, "ok")

        def log_message(self, fmt, *args):
            pass

    return Handler


def run(host="0.0.0.0", port=None, assistant=None, sender=None):
    from .assistant import Assistant

    port = int(port or os.environ.get("TELEGRAM_PORT") or 8001)
    if not os.environ.get("TELEGRAM_BOT_TOKEN") and not (sender and sender.configured):
        raise SystemExit("Set TELEGRAM_BOT_TOKEN first (from @BotFather, see README).")
    assistant = assistant or Assistant()
    sender = sender or TelegramSender()
    print(f"Telegram bot listening on http://{host}:{port}/webhook")
    print("Expose it (e.g. 'ngrok http', then): "
          "curl -F url=https://YOUR-URL/webhook "
          "https://api.telegram.org/bot$TELEGRAM_BOT_TOKEN/setWebhook")
    try:
        HTTPServer((host, port), make_handler(assistant, sender)).serve_forever()
    except KeyboardInterrupt:
        pass
