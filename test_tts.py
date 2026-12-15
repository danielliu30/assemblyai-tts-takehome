"""Live API tests verifying each error found in Marco's ticket.

Run:  export ASSEMBLYAI_API_KEY=<key> && pytest test_tts.py -v
These hit the real API (billed per character), so keep TEXT short.
"""
import io
import os
import wave

import pytest
import requests

API_KEY = os.environ.get("ASSEMBLYAI_API_KEY")
pytestmark = pytest.mark.skipif(not API_KEY, reason="ASSEMBLYAI_API_KEY not set")

NATIVE = "https://tts.us.assemblyai.com/v1/speech"
OPENAI = "https://tts.us.assemblyai.com/v1/openai/audio/speech"
HEADERS = {"Authorization": f"Bearer {API_KEY}"}
TEXT = "Hola, ¿cómo estás?"


def post_native(payload):
    return requests.post(NATIVE, headers=HEADERS,
                          json={"text": TEXT, **payload})


def post_openai(payload):
    return requests.post(OPENAI, headers=HEADERS,
                         json={"model": "assemblyai-tts-1-1", "input": TEXT,
                               **payload})


# --- Bug 1: Marco's original request -------------------------------------

def test_original_request_is_raw_pcm_not_wav():
    """Marco's exact payload returns headerless PCM — the unplayable file."""
    r = post_native({"model": "tts-1"})
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("audio/pcm")
    assert r.headers["x-tts-container"] == "raw"
    assert not r.content.startswith(b"RIFF")


def test_original_request_defaults_to_english_voice():
    """No voice_id/language -> English default voice reads Spanish text."""
    r = post_native({"model": "tts-1"})
    assert r.headers["x-tts-voice-id"] == "aai-kyla"
    assert r.headers["x-tts-language"] == "english"
    assert "model" in r.headers["x-tts-unknown-params"]  # ignored field


# --- Parameter validation -------------------------------------------------

def test_retired_voice_param_is_rejected():
    r = post_native({"voice": "jane"})
    assert r.status_code == 422
    assert r.json()["param"] == "voice"


def test_language_code_rejected_on_native_endpoint():
    """Native endpoint wants a language NAME, not a code."""
    for code in ("es", "spa", "ES"):
        r = post_native({"language": code})
        assert r.status_code == 422, code
        assert r.json()["param"] == "language"


def test_language_name_accepted_on_native_endpoint():
    r = post_native({"language": "Spanish"})
    assert r.status_code == 200
    assert r.headers["x-tts-language"] == "spanish"


def test_mp3_container_rejected_on_native_endpoint():
    r = post_native({"container": "mp3"})
    assert r.status_code == 422
    assert "raw or wav" in r.json()["message"]


def test_speed_other_than_1_rejected():
    """The draft's speed=0.8 claim is fabricated — only 1 is supported."""
    r = post_native({"speed": 0.8})
    assert r.status_code == 422
    assert r.json()["param"] == "speed"


# --- The AI draft's suggested code ----------------------------------------
# The draft reply told Marco to use this payload. It fails outright.

def test_draft_reply_payload_is_rejected():
    """Draft's code: voice='jane' (retired) + speed=0.8 -> 422."""
    r = post_native({"model": "tts-1", "voice": "jane", "lang": "es",
                     "speed": 0.8})
    assert r.status_code == 422
    body = r.json()
    assert body["param"] == "voice"
    assert "retired" in body["message"]
    assert "speed" in body["message"]


def test_draft_lang_param_is_silently_ignored():
    """Worst kind of bug: 'lang' isn't a real field, so it's dropped and the
    request still succeeds — in ENGLISH. Customer thinks it's fixed."""
    r = post_native({"lang": "es", "container": "wav", "stream": False})
    assert r.status_code == 200
    assert "lang" in r.headers["x-tts-unknown-params"]
    assert r.headers["x-tts-language"] == "english"  # silently wrong


# --- The fix ---------------------------------------------------------------

def test_fixed_request_produces_valid_spanish_wav():
    r = post_native({
        "voice_id": "aai-antonioluis",
        "language": "spanish",
        "container": "wav",
        "stream": False,
    })
    assert r.status_code == 200
    assert r.headers["content-type"] == "audio/wav"
    assert r.headers["x-tts-voice-id"] == "aai-antonioluis"
    assert r.headers["x-tts-language"] == "spanish"
    # Real WAV header that Python's wave module (and players) accept
    w = wave.open(io.BytesIO(r.content), "rb")
    assert w.getnframes() > 0
    assert w.getframerate() == 24000


def test_streamed_wav_has_placeholder_header():
    """Without stream:false the WAV header carries placeholder lengths —
    strict players reject it. This is why the fix sets stream:false."""
    r = post_native({"container": "wav", "voice_id": "aai-antonioluis",
                     "language": "spanish"})
    assert r.status_code == 200
    # RIFF/data sizes are sent as placeholders; the real lengths are unknown
    # until the stream ends, so strict players reject the file.
    assert r.content[4:8] == b"\xff\xff\xff\xff"
    w = wave.open(io.BytesIO(r.content), "rb")
    assert w.getnframes() > 10_000_000  # absurd duration = bad header


def test_openai_route_supports_mp3():
    """Formats the native endpoint lacks live on the OpenAI-compatible route."""
    r = post_openai({"voice": "aai-antonioluis", "language": "spanish",
                     "response_format": "mp3"})
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("audio/mpeg")


def test_openai_route_accepts_language_code():
    """Unlike the native endpoint, this route accepts ISO codes."""
    r = post_openai({"voice": "aai-antonioluis", "language": "es",
                     "response_format": "mp3"})
    assert r.status_code == 200
    assert r.headers["x-tts-language"] == "spanish"
