# AssemblyAI Triage FDE — Take-Home Submission

Customer ticket: Marco (CTO, Lingora) reported two bugs in AssemblyAI TTS —
Spanish lessons coming out with an English accent, and saved audio files that
won't play in any player. An AI assistant drafted a reply that itself
contained errors.

## What's here

| File | What it is |
|---|---|
| `reply.md` | The customer reply — the version I'd actually send Marco |
| `notes.md` | Troubleshooting notes: what I checked, what I found, how I verified |
| `gen_lesson.py` | Working code that produced the audio file. `FORMAT` constant selects `wav`/`mp3`/`pcm`/`mulaw`/`alaw` |
| `test_tts.py` | 13 live-API tests reproducing every bug and proving the fix |
| `lesson.wav` | Audio produced by the fixed code — Spanish voice, valid WAV |
| `lesson.mp3`, `lesson_oai.mp3`, `lesson_from_pcm.wav` | Alternate-format outputs from testing |

## The two bugs

1. **English accent** — no `voice_id`/`language` set, so the API defaults to
   an English voice (`aai-kyla`). Fix: `voice_id: "aai-antonioluis"` +
   `language: "spanish"`.
2. **Unplayable file** — default output is raw headerless PCM, not a real
   audio file. Fix: `container: "wav"` + `stream: false` for a complete file
   with a valid header.

Root cause of the confusion: the request mixes field names from AssemblyAI's
two TTS endpoints — `model`/`voice` belong to the OpenAI-compatible route,
while `/v1/speech` expects `model_id`/`voice_id`/`language`/`container`.
Unknown fields are silently ignored, so requests "succeed" while doing the
wrong thing.

## Run it

```bash
export ASSEMBLYAI_API_KEY=<key>
python gen_lesson.py            # writes lesson.wav
pytest test_tts.py -v           # 13 tests, all passing
```
