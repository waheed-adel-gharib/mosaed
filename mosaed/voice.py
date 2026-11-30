"""Voice input: transcribe audio files via an OpenAI-compatible speech API.

- Secrets come from environment variables only: MOSAED_API_KEY
  (plus optional MOSAED_BASE_URL and MOSAED_VOICE_MODEL, default whisper-1).
- Works with any OpenAI-compatible /audio/transcriptions endpoint.
- Microphone recording is NOT included: the Python standard library cannot
  capture a mic portably. Record a voice note on your phone (or any recorder)
  and pass the file to 'transcribe <path>', or send it on WhatsApp/Telegram.
"""
import json
import mimetypes
import os
import urllib.error
import urllib.request
import uuid
from pathlib import Path


class VoiceError(Exception):
    pass


def transcribe_file(path, api_key=None, base_url=None, model=None, opener=None, timeout=60):
    """Transcribe an audio file. Returns the transcript text."""
    key = api_key or os.environ.get("MOSAED_API_KEY", "")
    if not key:
        raise VoiceError(
            "Voice transcription needs MOSAED_API_KEY "
            "(any OpenAI-compatible speech API, see .env.example).")
    base = (base_url or os.environ.get("MOSAED_BASE_URL")
            or "https://api.openai.com/v1").rstrip("/")
    model = model or os.environ.get("MOSAED_VOICE_MODEL", "whisper-1")
    p = Path(path)
    if not p.is_file():
        raise VoiceError(f"Audio file not found: {path}")

    boundary = "----mosaed" + uuid.uuid4().hex
    parts = []

    def add_field(name, value):
        parts.append(
            f"--{boundary}\r\nContent-Disposition: form-data; "
            f'name="{name}"\r\n\r\n{value}\r\n'.encode("utf-8"))

    def add_file(name, file_path):
        ctype = mimetypes.guess_type(str(file_path))[0] or "application/octet-stream"
        parts.append(
            f"--{boundary}\r\nContent-Disposition: form-data; "
            f'name="{name}"; filename="{file_path.name}"\r\n'
            f"Content-Type: {ctype}\r\n\r\n".encode("utf-8"))
        parts.append(file_path.read_bytes())
        parts.append(b"\r\n")

    add_field("model", model)
    add_file("file", p)
    parts.append(f"--{boundary}--\r\n".encode("utf-8"))
    body = b"".join(parts)

    req = urllib.request.Request(
        f"{base}/audio/transcriptions", data=body, headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        })
    open_fn = opener or urllib.request.urlopen
    try:
        with open_fn(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:300]
        raise VoiceError(f"Transcription failed ({e.code}): {detail}") from e
    except OSError as e:
        raise VoiceError(f"Could not reach the speech service: {e}") from e
    text = (data.get("text") or "").strip()
    if not text:
        raise VoiceError("The speech service returned an empty transcript.")
    return text
