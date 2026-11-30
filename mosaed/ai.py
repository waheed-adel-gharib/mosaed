"""عميل ذكاء اصطناعي متوافق مع OpenAI API (مكتبة بايثون القياسية بس).

المفتاح بيتقرأ من متغير البيئة MOSAED_API_KEY أو ملف الإعدادات، وممنوع
يكون مكتوب في الكود. من غير مفتاح المساعد شغال عادي بالأوامر المحلية.
"""
import json
import urllib.error
import urllib.request

from .config import get

SYSTEM_PROMPT = (
    "انت «مساعد»: مساعد ذكي للكمبيوتر بيتكلم بالعربي المصري البسيط. "
    "جاوب باختصار ووضوح. لو السؤال عن تشغيل برنامج أو ملفات، وضّح للمستخدم "
    "إن الأوامر المباشرة زي «افتح الحاسبة» أسرع."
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
            raise AIError("مفيش مفتاح ذكاء اصطناعي متظبط (MOSAED_API_KEY).")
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
            raise AIError(f"خدمه الذكاء الاصطناعي ردت بخطأ {e.code}.") from e
        except urllib.error.URLError as e:
            raise AIError("مش قادر أوصل لخدمه الذكاء الاصطناعي. اتأكد من النت.") from e
        try:
            return data["choices"][0]["message"]["content"].strip()
        except (KeyError, IndexError) as e:
            raise AIError("رد غريب من خدمه الذكاء الاصطناعي.") from e
