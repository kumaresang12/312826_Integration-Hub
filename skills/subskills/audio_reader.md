---
name: audio_reader
description: Transcribe and diarize audio — meetings, calls, voice notes, podcasts, interviews. Produce speaker-labeled transcripts with timestamps, plus summaries, action items, and key quotes. Use when the user provides .mp3/.wav/.m4a/.flac/.ogg/.opus/.aac or links to audio.
---

# read-audio

Convert audio into structured, speaker-attributed, timestamped transcripts and derive summaries, action items, and decisions. Works on meetings, phone calls, voice notes, podcasts, interviews, and voicemails.

## When to use

Invoke this skill when:
- The user supplies an audio file (`.mp3`, `.wav`, `.m4a`, `.flac`, `.ogg`, `.opus`, `.aac`, `.wma`)
- The user asks to "transcribe", "diarize", "summarize a call", "extract action items", or "pull quotes"
- A workflow needs spoken content as text (e.g. voicemail in [[read-email]] attachment)
- [[read-video]] delegates here for the audio track

## Inputs

- **file_path** (required): absolute path to audio file
- **mode** (optional): `transcript` (default), `diarized`, `summary`, `action_items`, `all`
- **language** (optional): ISO 639 code, default = auto-detect
- **speakers** (optional): expected number of speakers (helps diarization)
- **timestamps** (optional): `word`, `segment` (default), `none`
- **output_format** (optional): `markdown` (default), `srt`, `vtt`, `json`, `plaintext`

## Extraction targets

1. **Verbatim transcript** with punctuation and casing
2. **Segment timestamps** (start, end) per utterance
3. **Word-level timestamps** (optional, for captioning)
4. **Speaker labels** via diarization (Speaker A, B, C…) or named speakers when known
5. **Language detection** per segment (handles code-switching)
6. **Confidence per segment**
7. **Non-speech events** — `[laughter]`, `[applause]`, `[music]`, `[silence]`, `[crosstalk]`
8. **Summary** — overall + per-speaker
9. **Action items** — owner, task, due date (when stated)
10. **Decisions** — what was decided, by whom
11. **Key quotes** — verbatim snippets worth highlighting
12. **Topics / chapters** — segment by topic shift (for long recordings)

## Workflow

1. **Probe the file**
   - `ffprobe -v error -show_streams input.mp3` → confirm audio codec, sample rate, channels, duration
   - If video container, extract audio first: `ffmpeg -i input.mp4 -vn -ac 1 -ar 16000 audio.wav`

2. **Normalize for ASR**
   - Convert to mono 16 kHz WAV (most ASR systems prefer this): `ffmpeg -i input.* -ac 1 -ar 16000 -c:a pcm_s16le out.wav`
   - Trim leading silence; loudness-normalize with `ffmpeg -af loudnorm`
   - If very noisy, denoise (`rnnoise`, `noisereduce` Python, or `ffmpeg -af afftdn`)

3. **Choose the ASR engine**
   - **Local**: `whisper.cpp` or `faster-whisper` (CTranslate2) — `large-v3` for accuracy, `medium` for speed
   - **Cloud**: OpenAI Whisper API, Deepgram Nova, AssemblyAI, Google Speech-to-Text
   - For long recordings, use streaming or chunked mode with 30-second windows + 1s overlap
   - Pass language hint when known (skips auto-detect, improves accuracy)

4. **Diarization (who spoke when)**
   - `pyannote.audio` (state-of-the-art, requires HF token)
   - AssemblyAI / Deepgram have built-in diarization
   - Steps: VAD → speaker embeddings → clustering → align with ASR timestamps
   - When the user provides `speakers=N`, pass to clustering

5. **Align ASR + diarization**
   - For each ASR segment, assign the diarization speaker whose timeline overlaps most
   - Merge consecutive same-speaker segments separated by < 0.5s

6. **Punctuation & casing**
   - Whisper handles both natively; if using a non-punctuating engine, post-process with a punctuation model

7. **Derive insights (modes `summary`/`action_items`/`all`)**
   - Feed transcript to a language model with prompts for: TL;DR, decisions, action items (owner/task/deadline), open questions
   - For action items, normalize dates against the recording date

8. **Outputs**
   - Markdown transcript: `**Speaker A** [00:01:23 – 00:01:45]: Hello, …`
   - SRT/VTT for captioning
   - JSON for downstream tooling

## Example commands

```bash
# Probe
ffprobe -v error -show_streams -show_format input.m4a

# Convert to 16kHz mono WAV
ffmpeg -i input.m4a -ac 1 -ar 16000 -c:a pcm_s16le out.wav

# Whisper local (faster-whisper)
python -c "
from faster_whisper import WhisperModel
m = WhisperModel('large-v3', device='auto', compute_type='auto')
segments, info = m.transcribe('out.wav', language='en', vad_filter=True, word_timestamps=True)
for s in segments:
    print(f'[{s.start:.2f} -> {s.end:.2f}] {s.text}')
"

# Diarization with pyannote
python -c "
from pyannote.audio import Pipeline
pipe = Pipeline.from_pretrained('pyannote/speaker-diarization-3.1', use_auth_token='HF_TOKEN')
diary = pipe('out.wav', num_speakers=3)
for turn, _, speaker in diary.itertracks(yield_label=True):
    print(f'{turn.start:.2f}-{turn.end:.2f} {speaker}')
"
```

## Output contract

```json
{
  "metadata": {"duration_s": 3623, "language": "en", "speakers_detected": 3},
  "segments": [
    {"start": 1.2, "end": 4.8, "speaker": "Speaker A", "text": "...", "confidence": 0.92}
  ],
  "summary": "...",
  "action_items": [{"owner": "Alice", "task": "...", "due": "2026-05-30"}],
  "decisions": ["We will ship v2 on the 30th"],
  "key_quotes": [{"speaker": "Speaker B", "text": "...", "start": 412.0}],
  "topics": [{"start": 0, "end": 600, "title": "Q4 review"}]
}
```

## Edge cases & failure modes

- **Heavy accents / code-switching** — pass `language=auto`; consider per-segment language tags
- **Overlapping speech / crosstalk** — diarization will produce overlapping turns; preserve both speakers
- **Background music / TV** — VAD reduces but doesn't eliminate; mark as `[music]`
- **Phone-quality audio (8 kHz)** — upsample to 16 kHz before ASR; expect lower accuracy
- **Very long recordings (>3 hours)** — chunk with overlap; reassemble; checkpoint intermediate output
- **PII (names, account numbers, SSNs)** — never claim certainty; on request, redact via regex/post-process
- **Voicemail beep / IVR menus** — trim using silence detection; transcribe IVR menus with structure noted
- **Encrypted / DRM-protected** — surface as unsupported; do not bypass
- **Speaker identification (vs anonymous diarization)** — only assign real names when the user provides voice samples or names are stated in-recording

## Related skills

- [[read-video]] — delegates here for the audio track
- [[read-email]] — voicemail attachments
- [[read-pptx]] — embedded audio narration
