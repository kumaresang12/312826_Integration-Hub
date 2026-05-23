---
name: video_reader
description: Transcribe video plus extract key moments and visual context — scene changes, on-screen text (OCR of frames), slides, faces (anonymized), and chapters. Use when the user provides .mp4/.mov/.mkv/.webm/.avi or a video URL and wants a navigable transcript with visual highlights.
---

# read-video

Turn video into a multi-modal record: spoken-word transcript (via [[read-audio]]), scene-segmented visual summary, on-screen text via frame OCR, and chapter markers tied to timestamps. Useful for meetings with screen-share, tutorials, lectures, demos, and surveillance/observation footage.

## When to use

Invoke this skill when:
- The user supplies a video file (`.mp4`, `.mov`, `.mkv`, `.webm`, `.avi`, `.wmv`, `.flv`) or a streaming URL
- The user asks to "transcribe", "summarize", "find the moment when X", "extract slides from a recording", or "make chapters"
- A workflow needs aligned audio + visual events (e.g. "what did they show when they said …")
- [[read-pptx]] or [[read-email]] delegates here for embedded video

## Inputs

- **file_path** (required): absolute path or URL
- **mode** (optional): `transcript` (default), `scenes`, `frame_ocr`, `slides`, `chapters`, `all`
- **frame_sample_rate** (optional): fps for visual analysis (default `1` = one frame per second)
- **language** (optional): for ASR
- **output_format** (optional): `markdown` (default), `srt`, `vtt`, `json`

## Extraction targets

1. **Audio transcript** — delegated to [[read-audio]] with speaker diarization + timestamps
2. **Scene boundaries** — visual cuts and content shifts
3. **Key frames** — one representative thumbnail per scene
4. **On-screen text (OCR)** — slides, captions, code on screen, error messages, terminal output
5. **Slide tracking** — for screencasts, detect when the slide changes and OCR each
6. **Faces** — count and rough positions (never named identities unless user provides)
7. **Activity / motion** — bursts of motion vs static periods (useful for surveillance)
8. **Chapters** — title + timestamp range based on topic + scene shifts
9. **Logos / brands** — only if user asks; flag confidence
10. **Quality signals** — resolution, bitrate, dropped frames, audio peak/RMS
11. **Embedded subtitles** — extract any `srt`/`ass`/`webvtt` tracks already present
12. **Aligned events** — for each transcript segment, the dominant on-screen content

## Workflow

1. **Probe**
   - `ffprobe -v error -show_streams -show_format input.mp4` → codec, resolution, fps, duration, audio tracks, subtitle tracks
   - If subtitle track present, extract it; may obviate ASR

2. **Extract audio**
   - `ffmpeg -i input.mp4 -vn -ac 1 -ar 16000 -c:a pcm_s16le audio.wav`
   - Hand off to [[read-audio]] for transcript + diarization

3. **Sample frames**
   - At `frame_sample_rate` fps: `ffmpeg -i input.mp4 -vf fps=1 frames/%06d.jpg`
   - For long videos, also extract IDR (keyframes only) for scene boundary candidates: `ffmpeg -i input.mp4 -vf "select=eq(pict_type\,I)" -vsync vfr keys/%06d.jpg`

4. **Scene detection**
   - `ffmpeg -i input.mp4 -filter:v "select='gt(scene,0.3)',showinfo" -f null -` → emits scene-change timestamps
   - Or use PySceneDetect (`detect-content` or `detect-adaptive`) for finer control
   - Cluster very-close cuts (<1s apart) into one scene

5. **Frame OCR (slides, screencasts, captions)**
   - For each scene, OCR the keyframe via [[read-image]] mode=`ocr`
   - For screencasts: detect slide changes by perceptual hash (`imagehash.phash`); OCR only when hash changes significantly
   - Dedupe identical OCR text across adjacent frames

6. **Slides path (mode=`slides`)**
   - Optimized for screencasts/lecture recordings: assume static slides between transitions
   - Output: ordered list of `{slide_index, start, end, ocr_text, image_path}`
   - Optionally export as PDF (one slide per page)

7. **Faces & people (when requested)**
   - Use `mediapipe` or `face_recognition` for detection only (count + bbox)
   - Do NOT identify named individuals unless the user provides labeled references
   - Surface privacy warning when faces detected and footage looks personal

8. **Chapters**
   - Combine: scene boundaries + topic-shift signals from transcript (semantic similarity drop between consecutive ~30s windows) + slide transitions
   - LLM-summarize each chapter into a 3–6 word title

9. **Align audio + video events**
   - For each transcript segment, attach the on-screen OCR + scene id
   - Output as `{start, end, speaker, text, scene_id, on_screen_text, frame_path}`

10. **Long videos**
    - Stream-process by 5–10 minute chunks; persist intermediate state to a sidecar JSON
    - Resume if interrupted

## Example commands

```bash
# Probe
ffprobe -v error -show_streams -show_format input.mp4

# Extract audio
ffmpeg -i input.mp4 -vn -ac 1 -ar 16000 -c:a pcm_s16le audio.wav

# Extract 1fps frames
mkdir -p frames && ffmpeg -i input.mp4 -vf fps=1 frames/%06d.jpg

# Scene detection (PySceneDetect)
scenedetect -i input.mp4 detect-adaptive list-scenes save-images

# Extract embedded subtitles
ffmpeg -i input.mp4 -map 0:s:0 subs.srt
```

## Output contract

```json
{
  "metadata": {"duration_s": 3600, "width": 1920, "height": 1080, "fps": 30},
  "scenes": [
    {"id": 1, "start": 0.0, "end": 45.2, "keyframe": "frames/000001.jpg", "on_screen_text": "..."}
  ],
  "slides": [
    {"index": 1, "start": 0, "end": 120, "ocr": "Title slide...", "image": "slides/01.png"}
  ],
  "transcript": [
    {"start": 1.2, "end": 4.8, "speaker": "Speaker A", "text": "...", "scene_id": 1, "on_screen_text": "..."}
  ],
  "chapters": [{"title": "Setup & intro", "start": 0, "end": 300}],
  "summary": "...",
  "warnings": ["faces detected in footage; treat as sensitive"]
}
```

## Edge cases & failure modes

- **No audio track / silent video** — skip ASR; rely on OCR + scenes
- **Variable frame rate (VFR)** — pass `-vsync vfr` to ffmpeg; use timestamps not frame indices
- **HDR / 10-bit color** — convert to 8-bit for OCR: `ffmpeg ... -pix_fmt yuv420p`
- **Very high resolution (4K/8K)** — downscale to 1080p for visual analysis (faster, accuracy comparable for OCR)
- **DRM-protected (m3u8 with keys)** — surface as unsupported; do not bypass
- **Live streams** — record fixed window via `ffmpeg -t DURATION`; warn that result is partial
- **Heavily compressed / low bitrate** — OCR accuracy will degrade; flag low-confidence frames
- **Privacy** — when faces, license plates, or PII appear, default to anonymized descriptions; surface to user before producing identity claims
- **Surveillance footage with long static periods** — collapse static segments; only emit frames when motion exceeds a threshold

## Related skills

- [[read-audio]] — audio track transcription + diarization
- [[read-image]] — frame OCR + scene description
- [[read-pptx]] — when the deck used in a recording is also available
- [[read-webpage]] — embedded videos on web pages
