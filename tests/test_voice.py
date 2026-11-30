"""Voice transcription tests (mocked HTTP, no real API calls)."""
import io
import json
import struct
import tempfile
import unittest
import wave
from pathlib import Path

from mosaed import voice


def make_wav(path):
    """Write a tiny valid WAV file (silence) for testing."""
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(8000)
        w.writeframes(b"\x00\x00" * 800)


class Resp:
    def __init__(self, payload):
        self.payload = payload

    def read(self):
        return self.payload

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class TestTranscribe(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.wav = Path(self.tmp.name) / "note.wav"
        make_wav(self.wav)

    def tearDown(self):
        self.tmp.cleanup()

    def test_missing_key_raises(self):
        with self.assertRaises(voice.VoiceError):
            voice.transcribe_file(self.wav, api_key="")

    def test_missing_file_raises(self):
        with self.assertRaises(voice.VoiceError):
            voice.transcribe_file(self.tmp.name + "/nope.wav", api_key="k")

    def test_request_shape_and_transcript(self):
        calls = []

        def opener(req, timeout=60):
            calls.append(req)
            return Resp(b'{"text": "open calculator"}')

        text = voice.transcribe_file(self.wav, api_key="tok",
                                     base_url="https://api.example.com/v1",
                                     model="whisper-1", opener=opener)
        self.assertEqual(text, "open calculator")
        req = calls[0]
        self.assertEqual(req.full_url, "https://api.example.com/v1/audio/transcriptions")
        self.assertEqual(req.headers["Authorization"], "Bearer tok")
        body = req.data
        self.assertIn(b"multipart/form-data", req.headers["Content-type"].encode())
        self.assertIn(b'name="model"', body)
        self.assertIn(b"whisper-1", body)
        self.assertIn(b'name="file"; filename="note.wav"', body)
        self.assertIn(b"RIFF", body)  # the WAV bytes made it into the request


if __name__ == "__main__":
    unittest.main()
