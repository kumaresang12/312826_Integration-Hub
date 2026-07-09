"""Robust audio loader override for upstream Cognee (transcript -> text -> graph).

cognee ships a built-in ``audio_loader``, but on LOCAL storage it hands the raw
uploaded file straight to the transcription API. With a LiteLLM / Azure Whisper
backend that breaks in two ways:

  1. **Unrecognized file format.** The stored upload can reach Whisper without a
     recognized audio extension (Azure then 400s "Unrecognized file format"),
     or in a container Azure does not accept — cognee's built-in loader lists
     ``aac``/``amr``/``aiff``/``mid``, none of which are in Azure Whisper's set
     (``flac, m4a, mp3, mp4, mpeg, mpga, oga, ogg, wav, webm``).
  2. **128s retry storm.** cognee's ``create_transcript`` is wrapped in a
     ``stop_after_delay(128)`` tenacity retry, so a *permanent* 400 (bad model,
     bad format) is hammered for ~2 minutes before it gives up.

This vendored loader mirrors ``VideoLoader``: it transcodes ANY audio input to a
16 kHz mono WAV with the ffmpeg binary bundled by ``imageio-ffmpeg`` (so Whisper
always receives a supported format with a real ``.wav`` name), then transcribes
it. When a transcription model is configured (``COGNEE_AUDIO_TRANSCRIBE_MODEL``,
falling back to ``COGNEE_VIDEO_TRANSCRIBE_MODEL`` then ``TRANSCRIPTION_MODEL``) it
calls ``litellm.atranscription`` DIRECTLY — fast-fail, bypassing cognee's retry
wrapper. Otherwise it falls back to ``LLMGateway.create_transcript`` on the WAV.

It produces the same ``text_<content_hash>.txt`` artifact as the built-in loader,
so the normal cognify pipeline builds the knowledge graph unchanged. Registered
at runtime via cognee's ``use_loader`` hook (ahead of the built-in
``audio_loader``) from ``run_upstream_cognee.py`` — nothing inside the cognee
package is modified.

Disable with ``COGNEE_AUDIO_LOADER_ENABLED=false`` to fall back to cognee's
built-in audio loader.
"""

from __future__ import annotations

import asyncio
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


def _transcribe_model() -> str:
    """Resolve the transcription model, sharing config with the video loader.

    Order: COGNEE_AUDIO_TRANSCRIBE_MODEL -> COGNEE_VIDEO_TRANSCRIBE_MODEL ->
    TRANSCRIPTION_MODEL. When empty, we defer to cognee's create_transcript
    (which itself reads TRANSCRIPTION_MODEL via the LLM config).
    """
    for var in (
        "COGNEE_AUDIO_TRANSCRIBE_MODEL",
        "COGNEE_VIDEO_TRANSCRIBE_MODEL",
        "TRANSCRIPTION_MODEL",
    ):
        val = (os.getenv(var) or "").strip()
        if val:
            return val
    return ""


class AudioLoader(LoaderInterface):
    """Transcribe audio robustly by transcoding to WAV first."""

    loader_name = "audio_loader_ext"

    @property
    def supported_extensions(self) -> list[str]:
        return [
            "aac",
            "mid",
            "midi",
            "mp3",
            "mpga",
            "m4a",
            "mp4a",
            "ogg",
            "oga",
            "opus",
            "flac",
            "wav",
            "amr",
            "aiff",
            "aif",
            "wma",
        ]

    @property
    def supported_mime_types(self) -> list[str]:
        return [
            "audio/aac",
            "audio/midi",
            "audio/mpeg",
            "audio/mp4",
            "audio/ogg",
            "audio/opus",
            "audio/flac",
            "audio/wav",
            "audio/x-wav",
            "audio/x-m4a",
            "audio/amr",
            "audio/aiff",
            "audio/webm",
            "audio/x-ms-wma",
        ]

    def can_handle(self, extension: str, mime_type: str) -> bool:
        """Lenient match: known audio extension OR any ``audio/*`` mime type."""
        ext = (extension or "").lower().lstrip(".")
        if ext in self.supported_extensions:
            return True
        if mime_type and mime_type.lower().startswith("audio/"):
            return True
        return False

    async def load(self, file_path: str, **kwargs: Any) -> str:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")

        with open(file_path, "rb") as f:
            file_metadata = await get_file_metadata(f)
        # Name ingested file based on original content hash (matches the
        # built-in audio loader so downstream de-dup/lookup is unchanged).
        storage_file_name = "text_" + file_metadata["content_hash"] + ".txt"

        transcript = await self._transcribe(file_path)

        if not kwargs.get("persist", True):
            return transcript

        storage_config = get_storage_config()
        data_root_directory = storage_config["data_root_directory"]
        storage = get_file_storage(data_root_directory)
        full_file_path = await storage.store(storage_file_name, transcript)
        return full_file_path

    async def _transcribe(self, file_path: str) -> str:
        # Transcode to a 16 kHz mono WAV so Whisper always receives a supported
        # format with a real .wav name. This is what fixes both the
        # "Unrecognized file format" 400 and any codec Azure won't accept.
        wav_path = None
        try:
            wav_path = await asyncio.to_thread(self._to_wav, file_path)
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                f"audio_loader_ext: transcode failed ({exc}); using original file"
            )
            wav_path = None

        source = wav_path or file_path
        model = _transcribe_model()
        try:
            if model:
                return await self._transcribe_via_litellm(source, model)
            result = await LLMGateway.create_transcript(source)
            if result is None:
                return ""
            return (getattr(result, "text", "") or "").strip()
        except NotImplementedError:
            logger.warning(
                "audio_loader_ext: configured LLM provider has no transcription "
                "endpoint; returning empty transcript"
            )
            return ""
        except Exception as exc:  # noqa: BLE001
            logger.warning(f"audio_loader_ext: transcription failed ({exc})")
            return ""
        finally:
            if wav_path:
                try:
                    os.unlink(wav_path)
                except OSError:
                    pass

    async def _transcribe_via_litellm(self, audio_path: str, model: str) -> str:
        """Transcribe with an explicit model via litellm (fast-fail).

        Routes through cognee's configured LLM endpoint/key/api_version so the
        request hits the same LiteLLM proxy the rest of cognee uses, but without
        cognee's long tenacity retry wrapper.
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
                f"audio_loader_ext: transcription model '{model}' failed ({exc})"
            )
            return ""

    @staticmethod
    def _to_wav(file_path: str) -> str | None:
        """Transcode any audio to a 16 kHz mono WAV via imageio-ffmpeg's binary.

        Returns the temp wav path. Raises on failure so the caller can fall back
        to the original file.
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
            try:
                os.unlink(out_path)
            except OSError:
                pass
            stderr = proc.stderr.decode("utf-8", "ignore")[-400:] if proc.stderr else ""
            raise RuntimeError(f"ffmpeg produced no WAV output. ffmpeg: {stderr}")
        return out_path
