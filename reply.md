Hi Marco,

Thanks for flagging this — I reproduced both issues and found the cause of each. Good news: both are small fixes, and I've attached the `lesson.wav` produced by the corrected code.

**1. Why the Spanish lesson sounded English**

Your request doesn't specify a voice or a language, so the API uses its defaults — and the default voice (`aai-kyla`) is English. It reads your Spanish text with an English accent.

The fix is two fields:

- `voice_id` — pick a voice recorded in the language you want. For Mexican Spanish, `aai-antonioluis` works well (there are others in the voice catalog, linked below).
- `language` — set it to `"spanish"`. Note this endpoint wants the language **name**; codes like `"es"` get rejected. (Our OpenAI-compatible endpoint does accept codes — more on that below.)

**2. Why the file won't play**

By default the API returns raw audio samples (PCM) with no file header — not an actual audio file. Saving it as `lesson.wav` gives you a file no player recognizes.

Two settings fix this:

- `container: "wav"` — returns a real WAV file (this endpoint supports `"wav"` or `"raw"` only).
- `stream: false` — returns one complete file. Without it the WAV header is sent with placeholder values that strict players reject.

Also, `speed` currently only accepts `1`, so please remove that setting for now.

**What likely caused the confusion**

We have two TTS endpoints with similar but different request formats. Your code looks like it mixed field names from our OpenAI-compatible route (`model`, `voice`) onto the native `/v1/speech` endpoint, which expects `model_id`, `voice_id`, `language`, and `container`. Fields that don't match are silently ignored or rejected — which is why `"model": "tts-1"` did nothing while `"voice"` now returns an error.

**The corrected code**

```python
import os
import requests

resp = requests.post(
    "https://tts.us.assemblyai.com/v1/speech",
    headers={"Authorization": f"Bearer {os.environ['ASSEMBLYAI_API_KEY']}"},
    json={
        "text": "Hola, ¿cómo estás? Hoy vamos a practicar los saludos: buenos días, buenas tardes y buenas noches.",
        # ADDED: voice_id + language — without them the API defaults to an
        # English voice and reads the text as English.
        "voice_id": "aai-antonioluis",   # Mexican Spanish voice
        "language": "spanish",           # language NAME ("es" is rejected here)
        # ADDED: container + stream — the default output is raw PCM with no
        # file header; these return a complete, valid WAV file.
        "container": "wav",
        "stream": False,
        # REMOVED: "model": "tts-1" is ignored (the field is "model_id", which
        # defaults to the current model) and "speed" only accepts 1 anyway.
    },
)
# Without this, an API error gets saved to lesson.wav as if it were audio —
# likely how the unplayable file happened silently.
resp.raise_for_status()

with open("lesson.wav", "wb") as f:
    f.write(resp.content)
```

**If WAV doesn't fit your pipeline**

Our OpenAI-compatible endpoint supports more formats — `mp3` (its default), `wav`, `pcm`, `mulaw`, `alaw` — plus `sample_rate` from 8–48 kHz. Same voice and language, different URL and field names:

```python
resp = requests.post(
    "https://tts.us.assemblyai.com/v1/openai/audio/speech",
    headers={"Authorization": f"Bearer {os.environ['ASSEMBLYAI_API_KEY']}"},
    json={
        "model": "assemblyai-tts-1-1",
        "input": lesson_text,
        "voice": "aai-antonioluis",      # same voice, slug form
        "language": "spanish",           # this route also accepts "es"
        "response_format": "mp3",        # or "wav", "pcm", "mulaw", "alaw"
        # "sample_rate": 24000,          # optional: 8000–48000
    },
)
resp.raise_for_status()
with open("lesson.mp3", "wb") as f:
    f.write(resp.content)
```

Two caveats on that route: `pcm`/`mulaw`/`alaw` return raw audio with no file header (only use them if your player or pipeline expects raw audio), and it defaults to `mp3` if you leave `response_format` out.

**Useful references**

- API reference for the endpoint you're using: https://www.assemblyai.com/docs/tts/api-reference/http-api/create-speech
- OpenAI-compatible endpoint: https://www.assemblyai.com/docs/tts/openai-compatibility
- Voice catalog (preview and copy `voice_id`s): https://www.assemblyai.com/docs/tts/voices — `aai-malvina` (female, Mexican Spanish) and `aai-joseadrian` (Central American Spanish) are other good options for your learners.

**One debugging tip:** every response includes headers describing what was actually synthesized — `x-tts-voice-id`, `x-tts-language`, `x-tts-container`, `x-tts-audio-duration-ms`. Worth logging them; they'd have shown the English voice and raw PCM immediately.

Good luck with the Friday launch — happy to jump on a call if anything else comes up.

Best,
Daniel
