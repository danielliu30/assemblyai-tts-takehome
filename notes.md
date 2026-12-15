# Troubleshooting notes

## Approach

I wrote tests first (`test_tts.py`) to reproduce the bugs, then fixed the code, then used the same tests to prove the fix. All 13 tests pass against the live API.

Run them: `ASSEMBLYAI_API_KEY=<key> pytest test_tts.py -v`

## The two problems

**1. Spanish lesson sounded English**

Marco's request doesn't say which voice or language to use, so the API picks its defaults: an English voice (`aai-kyla`) reading the text as English. Fix: send `voice_id` (a Spanish voice, e.g. `aai-antonioluis`) and `language: "spanish"`.

**2. Saved file won't play**

By default the API returns raw audio samples (PCM) with no file header — not a real audio file. Marco saved it as `.wav`, so no player recognizes it. Fix: `container: "wav"` for a proper WAV file, and `stream: false` so the header is written correctly.

## Likely root cause: two endpoints, mixed parameters

AssemblyAI has two TTS endpoints with similar but different request formats:

- **Native** (`/v1/speech`) — what Marco's code calls. Fields: `text`, `model_id`, `voice_id`, `language` (names only), `container` (`wav`/`raw`).
- **OpenAI-compatible** (`/v1/openai/audio/speech`) — OpenAI-shaped: `model`, `input`, `voice`, `response_format` (`mp3`/`pcm`/`wav`/`mulaw`/`alaw`), `language` (names *and* codes).

Marco's payload uses OpenAI-route names (`model`, and the draft added `voice`) on the native endpoint. Same engine and voices underneath — different contract on top. The dangerous part: unknown fields aren't errors, they're **silently dropped** (the API even reports them in `x-tts-unknown-params`). So `"model": "tts-1"` and `"lang": "es"` looked like they did something while doing nothing — the request "succeeded" while producing English raw PCM.

## What the AI draft got wrong

I ran its suggested code — it fails:

- `voice: "jane"` — this parameter is retired on the native endpoint; the API rejects it (422) and tells you to use `voice_id`.
- `speed: 0.8` — only `1` is supported; rejected (422). The "slowed down for learners" claim was made up.
- `lang: "es"` — not a real field on either endpoint. Worst of all: it's **silently ignored** — the request succeeds but still produces English audio. Easy to ship by mistake.
- `model: "tts-1"` — ignored on the native endpoint; the field is `model_id` (defaults to `assemblyai-tts-1-1`). On the OpenAI route, `tts-1` is also refused (400) — OpenAI's model names aren't ours.
- "Default output is MP3" — false, it's raw PCM. This endpoint only does WAV/raw; MP3 lives on the OpenAI-compatible endpoint.
- Marketing claims (4,000 voices, <100 ms, $15/1M chars, 99 languages) didn't check out against the docs (25 languages). I cut them, along with the haiku offer.

## Other formats

If WAV doesn't fit their pipeline, the OpenAI-compatible endpoint (`/v1/openai/audio/speech`) also does `mp3`, `pcm`, `mulaw`, `alaw`, and sample rates 8–48 kHz. `gen_lesson.py` has a `FORMAT` constant to switch.

## How I verified

- `test_tts.py` — 13 live-API tests covering every bug and the fix, including the streamed-WAV placeholder header that makes `stream: false` necessary (run command above).
- Played the broken output in Windows' audio player: rejected as "not a valid wave file." The fixed `lesson.wav` plays.
- Transcribed `lesson.wav` with AssemblyAI's speech-to-text: detected Spanish (99.8% confidence) and the transcript matches the lesson text.
