"""Video loader for upstream Cognee (frames + audio -> text -> graph).

This mirrors cognee's built-in ``audio_loader`` / ``image_loader`` pattern:
a loader takes a media file, turns it into plain text, persists that text as
``text_<content_hash>.txt``, and returns the path. The normal cognify pipeline
(chunk -> extract_graph -> summarize -> embed) then builds the knowledge graph
from that text with no further changes.

For video we combine BOTH modalities, exactly as the plan specifies:

* Audio track  -> extracted with ffmpeg -> transcribed. When
  ``COGNEE_VIDEO_TRANSCRIBE_MODEL`` is set the audio goes straight to
  ``litellm.atranscription`` with that model (fast-fail, routed through the same
  LiteLLM proxy); otherwise it falls back to ``LLMGateway.create_transcript``
  (cognee's ``TRANSCRIPTION_MODEL``, wrapped in a long tenacity retry). Optional
  and failure-tolerant either way.
* Video frames -> sampled every ``COGNEE_VIDEO_FRAME_INTERVAL_SEC`` (capped at
  ``COGNEE_VIDEO_MAX_FRAMES``) -> captioned by a vision model. When
  ``COGNEE_VIDEO_VISION_MODEL`` is set the caption goes straight to
  ``litellm.acompletion`` with that model (routed through cognee's configured LLM
  endpoint); otherwise it falls back to ``LLMGateway.transcribe_image`` (which
  uses the main ``LLM_MODEL``).

The two are merged into a single Markdown-ish document with a ``## Transcript``
section and a ``## Visual frames`` section of timestamped captions.

This module is vendored under ``upstream_ext`` and registered at runtime by
``run_upstream_cognee.py`` via cognee's official ``use_loader`` hook, so nothing
inside the cognee package is modified.
"""

from __future__ import annotations

import asyncio
import base64
import os
import subprocess
import tempfile
from typing import Any

from cognee.infrastructure.files.storage import get_file_storage, get_storage_config
from cognee.infrastructure.files.utils.get_file_metadata import get_file_metadata
from cognee.infrastructure.llm.LLMGateway import LLMGateway
from cognee.infrastructure.loaders.LoaderInterface import LoaderInterface
from cognee.shared.logging_utils import get_logger

logger = get_logger(__name__)


def _env_int(name: str, default: int) -> int:
    try:
        return int(str(os.getenv(name, default)).strip())
    except (TypeError, ValueError):
        return default


def _env_float(name: str, default: float) -> float:
    try:
        return float(str(os.getenv(name, default)).strip())
    except (TypeError, ValueError):
        return default


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _fmt_ts(seconds: float) -> str:
    total = int(seconds)
    return f"{total // 60:02d}:{total % 60:02d}"


class VideoLoader(LoaderInterface):
    """Load a video by transcribing its audio and captioning sampled frames."""

    loader_name = "video_loader"

    # Vision caption prompt (kept close to cognee's built-in image prompt).
    _FRAME_PROMPT = (
        "Describe this video frame: key objects, people, on-screen text, "
        "setting, and any action taking place."
    )

    @property
    def supported_extensions(self) -> list[str]:
        return [
            "mp4",
            "mov",
            "m4v",
            "mkv",
            "avi",
            "webm",
            "wmv",
            "flv",
            "mpeg",
            "mpg",
            "3gp",
        ]

    @property
    def supported_mime_types(self) -> list[str]:
        return [
            "video/mp4",
            "video/quicktime",
            "video/x-m4v",
            "video/x-matroska",
            "video/x-msvideo",
            "video/webm",
            "video/x-ms-wmv",
            "video/x-flv",
            "video/mpeg",
            "video/3gpp",
        ]

    def can_handle(self, extension: str, mime_type: str) -> bool:
        """Lenient match: known video extension OR any ``video/*`` mime type.

        ``filetype`` sniffing can return a generic/absent extension for some
        containers, so we also accept anything whose mime type starts with
        ``video/``.
        """
        ext = (extension or "").lower().lstrip(".")
        if ext in self.supported_extensions:
            return True
        if mime_type and mime_type.lower().startswith("video/"):
            return True
        return False

    async def load(self, file_path: str, **kwargs: Any) -> str:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")

        with open(file_path, "rb") as f:
            file_metadata = await get_file_metadata(f)
        storage_file_name = "text_" + file_metadata["content_hash"] + ".txt"

        audio_enabled = _env_bool("COGNEE_VIDEO_AUDIO_ENABLED", True)
        interval = max(1.0, _env_float("COGNEE_VIDEO_FRAME_INTERVAL_SEC", 15.0))
        max_frames = max(1, _env_int("COGNEE_VIDEO_MAX_FRAMES", 20))
        concurrency = max(1, _env_int("COGNEE_VIDEO_FRAME_CONCURRENCY", 3))
        vision_model = (os.getenv("COGNEE_VIDEO_VISION_MODEL") or "").strip()

        transcript = ""
        if audio_enabled:
            transcript = await self._transcribe_audio(file_path)

        frame_captions = await self._caption_frames(
            file_path,
            interval_sec=interval,
            max_frames=max_frames,
            concurrency=concurrency,
            vision_model=vision_model or None,
        )

        text = self._compose_document(
            source_name=os.path.basename(file_path),
            transcript=transcript,
            frame_captions=frame_captions,
        )

        if not kwargs.get("persist", True):
            return text

        storage_config = get_storage_config()
        data_root_directory = storage_config["data_root_directory"]
        storage = get_file_storage(data_root_directory)
        full_file_path = await storage.store(storage_file_name, text)
        return full_file_path

    # ------------------------------------------------------------------ #
    # Audio
    # ------------------------------------------------------------------ #
    async def _transcribe_audio(self, file_path: str) -> str:
        """Extract the audio track and transcribe it. Failure-tolerant."""
        audio_path = None
        try:
            audio_path = await asyncio.to_thread(self._extract_audio_track, file_path)
        except Exception as exc:  # noqa: BLE001
            logger.warning(f"video_loader: audio extraction failed ({exc}); skipping transcript")
            return ""

        if not audio_path:
            return ""

        transcribe_model = (os.getenv("COGNEE_VIDEO_TRANSCRIBE_MODEL") or "").strip()
        try:
            # When a dedicated transcription model is configured, call litellm
            # directly. This routes through the same LiteLLM proxy but bypasses
            # cognee's create_transcript, which is wrapped in a tenacity retry
            # that hammers a bad/permanent 400 (e.g. unknown model name) for up
            # to 128s before giving up. Direct call fails fast and degrades.
            if transcribe_model:
                return await self._transcribe_via_litellm(audio_path, transcribe_model)

            result = await LLMGateway.create_transcript(audio_path)
            if result is None:
                return ""
            return (getattr(result, "text", "") or "").strip()
        except NotImplementedError:
            logger.warning(
                "video_loader: configured LLM provider has no transcription endpoint; "
                "skipping audio transcript"
            )
            return ""
        except Exception as exc:  # noqa: BLE001
            logger.warning(f"video_loader: transcription failed ({exc}); skipping transcript")
            return ""
        finally:
            if audio_path:
                try:
                    os.unlink(audio_path)
                except OSError:
                    pass

    async def _transcribe_via_litellm(self, audio_path: str, model: str) -> str:
        """Transcribe audio with an explicit model via litellm (fast-fail).

        Mirrors the vision override: routes through cognee's configured LLM
        endpoint/key/api_version so the request hits the same LiteLLM proxy the
        rest of cognee uses, but without cognee's long tenacity retry wrapper.
        """
        import litellm

        from cognee.infrastructure.llm.config import get_llm_config

        cfg = get_llm_config()
        try:
            with open(audio_path, "rb") as fh:
                response = await litellm.atranscription(
                    model=model,
                    file=fh,
                    api_key=cfg.llm_api_key,
                    api_base=cfg.llm_endpoint or None,
                    api_version=cfg.llm_api_version or None,
                )
            return (getattr(response, "text", "") or "").strip()
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                f"video_loader: transcription model '{model}' failed ({exc}); "
                "skipping transcript"
            )
            return ""

    @staticmethod
    def _extract_audio_track(file_path: str) -> str | None:
        """Use the ffmpeg binary shipped by imageio-ffmpeg to pull a 16k mono wav.

        Returns the temp wav path, or ``None`` if the video has no audio stream.
        """
        try:
            import imageio_ffmpeg
        except ImportError as exc:  # pragma: no cover - dependency guard
            raise RuntimeError(
                "imageio-ffmpeg is not installed in the cognee venv "
                "(pip install imageio-ffmpeg)"
            ) from exc

        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
        fd, out_path = tempfile.mkstemp(suffix=".wav")
        os.close(fd)
        cmd = [
            ffmpeg_exe,
            "-y",
            "-i",
            file_path,
            "-vn",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-f",
            "wav",
            out_path,
        ]
        proc = subprocess.run(cmd, capture_output=True)
        if proc.returncode != 0 or not os.path.exists(out_path) or os.path.getsize(out_path) == 0:
            # No audio stream (or ffmpeg failed) -> clean up and signal "no audio".
            try:
                os.unlink(out_path)
            except OSError:
                pass
            stderr = proc.stderr.decode("utf-8", "ignore")[-400:] if proc.stderr else ""
            logger.info(f"video_loader: no usable audio track extracted. ffmpeg: {stderr}")
            return None
        return out_path

    # ------------------------------------------------------------------ #
    # Frames
    # ------------------------------------------------------------------ #
    async def _caption_frames(
        self,
        file_path: str,
        interval_sec: float,
        max_frames: int,
        concurrency: int,
        vision_model: str | None,
    ) -> list[tuple[float, str]]:
        try:
            frames = await asyncio.to_thread(
                self._extract_frames, file_path, interval_sec, max_frames
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning(f"video_loader: frame extraction failed ({exc}); skipping frames")
            return []

        if not frames:
            return []

        semaphore = asyncio.Semaphore(concurrency)

        async def _one(ts: float, img_path: str) -> tuple[float, str]:
            async with semaphore:
                caption = await self._caption_one_frame(img_path, vision_model)
            return ts, caption

        try:
            results = await asyncio.gather(
                *[_one(ts, path) for ts, path in frames],
                return_exceptions=True,
            )
        finally:
            for _, path in frames:
                try:
                    os.unlink(path)
                except OSError:
                    pass

        captions: list[tuple[float, str]] = []
        for item in results:
            if isinstance(item, Exception):
                logger.warning(f"video_loader: a frame caption failed ({item})")
                continue
            ts, caption = item
            if caption:
                captions.append((ts, caption))
        captions.sort(key=lambda x: x[0])
        return captions

    @staticmethod
    def _extract_frames(
        file_path: str, interval_sec: float, max_frames: int
    ) -> list[tuple[float, str]]:
        """Sample frames at fixed intervals and write each to a temp jpg.

        Returns a list of ``(timestamp_seconds, temp_jpg_path)``.
        """
        try:
            import cv2
        except ImportError as exc:  # pragma: no cover - dependency guard
            raise RuntimeError(
                "opencv-python-headless is not installed in the cognee venv "
                "(pip install opencv-python-headless)"
            ) from exc

        cap = cv2.VideoCapture(file_path)
        if not cap.isOpened():
            raise RuntimeError(f"OpenCV could not open video: {file_path}")

        try:
            fps = cap.get(cv2.CAP_PROP_FPS) or 0.0
            frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0.0
            duration = (frame_count / fps) if fps > 0 else 0.0

            if duration <= 0:
                # Unknown duration: just grab the first frame.
                timestamps = [0.0]
            else:
                timestamps = []
                t = 0.0
                while t < duration and len(timestamps) < max_frames:
                    timestamps.append(t)
                    t += interval_sec

            frames: list[tuple[float, str]] = []
            for ts in timestamps:
                cap.set(cv2.CAP_PROP_POS_MSEC, ts * 1000.0)
                ok, frame = cap.read()
                if not ok or frame is None:
                    continue
                ok, buf = cv2.imencode(".jpg", frame)
                if not ok:
                    continue
                fd, img_path = tempfile.mkstemp(suffix=".jpg")
                with os.fdopen(fd, "wb") as fh:
                    fh.write(buf.tobytes())
                frames.append((ts, img_path))
            return frames
        finally:
            cap.release()

    async def _caption_one_frame(self, img_path: str, vision_model: str | None) -> str:
        if vision_model:
            return await self._caption_via_litellm(img_path, vision_model)
        # Fallback: cognee's built-in vision path (uses LLM_MODEL).
        try:
            result = await LLMGateway.transcribe_image(img_path)
            return (result.choices[0].message.content or "").strip()
        except NotImplementedError:
            logger.warning(
                "video_loader: configured LLM provider has no vision endpoint; "
                "skipping frame caption"
            )
            return ""
        except Exception as exc:  # noqa: BLE001
            logger.warning(f"video_loader: transcribe_image failed ({exc})")
            return ""

    async def _caption_via_litellm(self, img_path: str, model: str) -> str:
        """Caption a frame with an explicit vision model via litellm.

        Routes through cognee's configured LLM endpoint/key/api_version so the
        override still goes to the same LiteLLM proxy the rest of cognee uses.
        """
        import litellm

        from cognee.infrastructure.llm.config import get_llm_config

        cfg = get_llm_config()
        with open(img_path, "rb") as fh:
            encoded = base64.b64encode(fh.read()).decode("utf-8")

        try:
            response = await litellm.acompletion(
                model=model,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": self._FRAME_PROMPT},
                            {
                                "type": "image_url",
                                "image_url": {"url": f"data:image/jpeg;base64,{encoded}"},
                            },
                        ],
                    }
                ],
                api_key=cfg.llm_api_key,
                api_base=cfg.llm_endpoint or None,
                api_version=cfg.llm_api_version or None,
                max_completion_tokens=300,
            )
            return (response.choices[0].message.content or "").strip()
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                f"video_loader: vision model '{model}' caption failed ({exc})"
            )
            return ""

    # ------------------------------------------------------------------ #
    # Compose
    # ------------------------------------------------------------------ #
    def _compose_document(
        self,
        source_name: str,
        transcript: str,
        frame_captions: list[tuple[float, str]],
    ) -> str:
        parts: list[str] = [f"# Video: {source_name}", ""]

        parts.append("## Transcript")
        parts.append(transcript.strip() if transcript.strip() else "_No audio transcript available._")
        parts.append("")

        parts.append("## Visual frames")
        if frame_captions:
            for ts, caption in frame_captions:
                parts.append(f"- [{_fmt_ts(ts)}] {caption}")
        else:
            parts.append("_No frame captions available._")
        parts.append("")

        return "\n".join(parts)
