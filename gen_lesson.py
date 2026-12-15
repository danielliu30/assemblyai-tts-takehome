"""Generate the Spanish lesson audio. Requires: pip install requests,
export ASSEMBLYAI_API_KEY=<key>. Docs: https://www.assemblyai.com/docs/tts"""
import os

import requests

API_KEY = os.environ["ASSEMBLYAI_API_KEY"]
TEXT = ("Hola, ¿cómo estás? Hoy vamos a practicar los saludos: "
        "buenos días, buenas tardes y buenas noches.")

# Pick the format your player/pipeline needs:
#   "wav"   plays in any audio player          -> native endpoint below
#   "mp3"   smallest, universal compatibility  -> OpenAI-compatible endpoint
#   "pcm"   raw 24 kHz audio for streaming/voice agents (no file header)
#   "mulaw"/"alaw" telephony codecs (G.711)
FORMAT = "wav"

# A Spanish voice recorded in Mexican Spanish. Alternatives: aai-malvina
# (F, Mexican), aai-joseadrian (Central American). Language takes a name
# like "spanish" — codes like "es" are rejected on the native endpoint.
VOICE_ID = "aai-antonioluis"
LANGUAGE = "spanish"
MODEL_ID = "assemblyai-tts-1-1"  # default model, all 25 languages


def synthesize() -> bytes:
    if FORMAT == "wav":
        # Native HTTP API. "stream": false returns one complete file with a
        # valid header; streamed WAVs carry placeholder lengths that strict
        # players reject.
        resp = requests.post(
            "https://tts.us.assemblyai.com/v1/speech",
            headers={"Authorization": f"Bearer {API_KEY}"},
            json={"text": TEXT, "model_id": MODEL_ID, "voice_id": VOICE_ID,
                  "language": LANGUAGE, "container": "wav", "stream": False},
        )
    elif FORMAT in ("mp3", "pcm", "mulaw", "alaw"):
        # OpenAI-compatible route — the only place these formats exist.
        resp = requests.post(
            "https://tts.us.assemblyai.com/v1/openai/audio/speech",
            headers={"Authorization": f"Bearer {API_KEY}"},
            json={"model": MODEL_ID, "input": TEXT, "voice": VOICE_ID,
                  "response_format": FORMAT, "language": LANGUAGE},
        )
    else:
        raise SystemExit(f"unsupported FORMAT {FORMAT!r}")
    resp.raise_for_status()  # don't save an error message as audio
    return resp.content


if __name__ == "__main__":
    audio = synthesize()
    out = f"lesson.{FORMAT}"
    with open(out, "wb") as f:
        f.write(audio)
    print(f"wrote {out} ({len(audio)} bytes)")
