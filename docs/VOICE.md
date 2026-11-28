# Voice

Narration is split into chunks of about 200 words (`voice_jobs/chunk_NN-<hash>.txt`). The hash changes when the text,
voice or style changes, so only edited chunks need new audio. `studio status` imports any audio dropped into `voice_inbox/`.

## 1. Gemini API (automatic)

If `GEMINI_API_KEY` (or `GEMINI_API_KEYS=key1,key2` to rotate when one runs out of quota) is in `.env` and the extra is
installed (`uv sync --extra api`), `studio status` / `studio build` generate missing chunks themselves with `TTS_MODEL`
(default `gemini-3.8-flash-tts`). Each chunk is transcribed and compared with the script; a chunk that skipped or misread
words is regenerated once automatically.

## 2. Google AI Studio in the browser (no key)

Load the `claude-in-chrome` skill first. Then:

1. Get tab context, open a new tab at https://aistudio.google.com/generate-speech. If not signed in, ask the user to sign in and wait.
2. Inspect the page (`read_page` / `find`) before acting; the UI changes. Pick the best TTS model, the voice from
   `voice_jobs/INSTRUCTIONS.md`, and put the style line in the style/instructions field.
3. For each pending chunk in order: paste the text exactly, run, wait for the audio, download it.
4. Move the download into the inbox with the exact job name:
   `mv ~/Downloads/<newest audio> projects/<slug>/voice_inbox/<chunk id>.wav` (keep the real extension).
   Find it with `ls -t ~/Downloads | head`. Check the duration is plausible (~75-90 s per 200 words) with
   `ffprobe -v error -show_entries format=duration -of csv=p=0 <file>`.
5. Run `studio status <slug>` every few chunks.

When AI Studio reports a quota or limit: stop, tell the user how many chunks are done and left, and ask them to switch
to another Google account. Never retry in a loop against a limit. Keep the same voice and style for every chunk.

## 3. Own voice (`"voice": "own"`)

The user records each chunk (phone voice memo is fine) and drops the files into `voice_inbox/` with the job names.

## 4. Footage (`"voice": "footage"`)

`studio ingest <slug> media/talk.mp4` transcribes the video, cuts fillers and long pauses, and drafts sentence scenes.

## Voice QA and transcript correction

With Whisper installed (`studio doctor`), `studio status` reports `voice_issues`: places where the audio does not match the
script (skipped or misread words). Number formatting ("4" vs "four") and spelling variants are ignored. If a real word
is wrong, delete that chunk's audio from `audio/` and regenerate it.

For `ingest`, the output lists `flagged_words` (low confidence) with context. Review each one using meaning and the
topic: keep it if it is right; otherwise add a fix to `transcript_fixes.json`:

```json
[{"index": 14, "text": "bullied,"}, {"find": "stop bullying dot gov", "replace": "StopBullying.gov"}]
```

Then rerun `studio ingest <slug> <video> --write-script`. Add recurring names to `"vocabulary"` in `project.json` so Whisper
spells them right from the start.
