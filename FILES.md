# Output files

## Files that play

| File | What it is |
|---|---|
| `lesson.wav` | **The deliverable.** Output of the fixed code (`gen_lesson.py`, `FORMAT="wav"`). Valid RIFF/WAVE, 24 kHz/16-bit/mono, Spanish voice `aai-antonioluis`. Verified: plays in Windows SoundPlayer; STT transcribes it as Spanish (es, 0.9977). Attach this to the email. |
| `lesson.mp3` | Same fixed request via the OpenAI-compatible route (`response_format="mp3"`). Valid MPEG audio, plays everywhere. |
| `lesson_oai.mp3` | Duplicate mp3 from format testing — same content, redundant. |
| `lesson_from_pcm.wav` | Proof the raw PCM output contains good audio (PCM wrapped in a WAV header). Plays fine. |

## Removed (demonstrated the bugs, didn't play)

- `lesson_orig.wav` — Marco's original code output: headerless raw PCM saved as `.wav`. No player opens it (Windows SoundPlayer: "not a valid wave file").
- `lesson_wav.wav`, `lesson_oai.wav` — streamed WAVs with placeholder header lengths; strict players reject them.
- `lesson_oai.pcm` — raw PCM by design (correct API output, but no file header → no standard player).

## Code / docs

- `gen_lesson.py` — the fixed script. `FORMAT` constant selects `wav` / `mp3` / `pcm` / `mulaw` / `alaw`; doc link in the header.
- `test_tts.py` — 13 live-API tests proving every claim in the reply (run: `ASSEMBLYAI_API_KEY=<key> pytest test_tts.py -v`; all passing).
- `reply.md` — the customer reply to send.
- `notes.md` — troubleshooting notes (what I checked, what the draft got wrong, verification).
