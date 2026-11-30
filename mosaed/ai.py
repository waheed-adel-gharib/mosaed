"""OpenAI-compatible AI client using only the standard library.

The API key is read from the MOSAED_API_KEY environment variable or the
config file - never hardcoded. Without a key the assistant still works
fully offline with its local commands.
"""
import json
import urllib.error
import urllib.request

from .config import get

SYSTEM_PROMPT = (
    "You are Mosaed, a smart desktop assistant. Reply in clear, simple "
    "English, briefly. If the user asks about opening apps or files, "
    "mention that direct commands like 'open calculator' are faster."
)

DEFAULT_BASE_URL = "https://api.openai.com/v1"
DEFAULT_MODEL = "gpt-4o-mini"


class AIError(Exception):
    pass


class AIClient:
    def __init__(self, api_key=None, base_url=None, model=None, opener=None):
        self.api_key = api_key if api_key is not None else get("MOSAED_API_KEY")
        self.base_url = (base_url or get("MOSAED_BASE_URL", DEFAULT_BASE_URL)).rstrip("/")
        self.model = model or get("MOSAED_MODEL", DEFAULT_MODEL)
        self._opener = opener or urllib.request.urlopen

    @property
    def configured(self):
        return bool(self.api_key)

    def chat(self, messages, timeout=30):
        """messages: [{"role": "user"/"assistant", "content": ...}]"""
        if not self.configured:
            raise AIError("No AI key configured (MOSAED_API_KEY).")
        body = json.dumps({
            "model": self.model,
            "messages": [{"role": "system", "content": SYSTEM_PROMPT}] + list(messages),
        }).encode("utf-8")
        req = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=body,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
        )
        try:
            with self._opener(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            raise AIError(f"The AI service returned an error ({e.code}).") from e
        except urllib.error.URLError as e:
            raise AIError("Can't reach the AI service. Check your connection.") from e
        try:
            return data["choices"][0]["message"]["content"].strip()
        except (KeyError, IndexError) as e:
            raise AIError("Unexpected reply from the AI service.") from e
