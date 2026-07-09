"""Unit tests for the vendored ``VideoLoader`` (upstream_ext/video_loader.py).

``VideoLoader`` subclasses cognee's ``LoaderInterface`` and imports several
cognee runtime helpers at module load, so — like the Milvus/Turbopuffer adapter
tests — this module ``importorskip("cognee")`` and only runs in the cognee venv.

The heavy media work (OpenCV frame grab, ffmpeg audio extraction) and the LLM
calls are mocked, so these tests need neither the media libraries nor a live
LLM. They cover the pure logic: extension/mime matching, timestamp formatting,
document composition, and the ``load()`` orchestration with ``persist=False``.

Manual end-to-end (needs the full stack running) — not automated here:
    1. Start upstream cognee via run_upstream_cognee.py with
       COGNEE_VIDEO_LOADER_ENABLED=true and the video deps installed
       (opencv-python-headless, imageio-ffmpeg, Pillow). Ensure LLM_MODEL is
       vision-capable (or set COGNEE_VIDEO_VISION_MODEL) and TRANSCRIPTION_MODEL
       points at a Whisper deployment.
    2. Upload a short .mp4 to an EM collection and run cognify.
    3. Confirm the launcher logged "registered video_loader", a
       text_<hash>.txt artifact was produced, and graph nodes/edges (Memgraph)
       plus vectors (Milvus) appear for the dataset.
"""
from __future__ import annotations

import asyncio

import pytest

pytest.importorskip("cognee")

from upstream_ext.video_loader import VideoLoader, _fmt_ts  # noqa: E402


@pytest.fixture()
def loader() -> VideoLoader:
    return VideoLoader()


# ── can_handle ─────────────────────────────────────────────────────────
def test_can_handle_known_extension(loader: VideoLoader):
    assert loader.can_handle("mp4", "video/mp4") is True
    assert loader.can_handle("mov", "video/quicktime") is True


def test_can_handle_extension_case_insensitive_and_dotted(loader: VideoLoader):
    assert loader.can_handle("MP4", "") is True
    assert loader.can_handle(".mkv", "") is True


def test_can_handle_generic_video_mime_unknown_extension(loader: VideoLoader):
    # filetype sniffing can return a blank/odd extension; the video/* mime
    # should still route to us.
    assert loader.can_handle("", "video/mp2t") is True


def test_can_handle_rejects_non_video(loader: VideoLoader):
    assert loader.can_handle("txt", "text/plain") is False
    assert loader.can_handle("pdf", "application/pdf") is False
    assert loader.can_handle("", "") is False


def test_supported_lists_non_empty(loader: VideoLoader):
    assert loader.supported_extensions
    assert loader.supported_mime_types
    assert loader.loader_name == "video_loader"


# ── _fmt_ts ────────────────────────────────────────────────────────────
def test_fmt_ts():
    assert _fmt_ts(0) == "00:00"
    assert _fmt_ts(9) == "00:09"
    assert _fmt_ts(75) == "01:15"
    assert _fmt_ts(3599) == "59:59"


# ── _compose_document ──────────────────────────────────────────────────
def test_compose_document_with_both_modalities(loader: VideoLoader):
    text = loader._compose_document(
        source_name="clip.mp4",
        transcript="Hello world, this is the audio.",
        frame_captions=[(0.0, "a cat on a mat"), (15.0, "a dog runs")],
    )
    assert "# Video: clip.mp4" in text
    assert "## Transcript" in text
    assert "Hello world, this is the audio." in text
    assert "## Visual frames" in text
    assert "- [00:00] a cat on a mat" in text
    assert "- [00:15] a dog runs" in text


def test_compose_document_empty_sections(loader: VideoLoader):
    text = loader._compose_document(source_name="x.mp4", transcript="", frame_captions=[])
    assert "_No audio transcript available._" in text
    assert "_No frame captions available._" in text


# ── load() orchestration (persist=False, mocked media + metadata) ──────
def test_load_persist_false_combines_modalities(loader: VideoLoader, tmp_path, monkeypatch):
    from upstream_ext import video_loader as vl_mod

    clip = tmp_path / "clip.mp4"
    clip.write_bytes(b"not a real video")

    async def fake_meta(_f):
        return {"content_hash": "deadbeef"}

    async def fake_audio(_path):
        return "the speaker introduces the roadmap"

    async def fake_frames(_path, **_kwargs):
        return [(0.0, "a title slide"), (15.0, "an architecture diagram")]

    monkeypatch.setattr(vl_mod, "get_file_metadata", fake_meta)
    loader._transcribe_audio = fake_audio  # type: ignore[assignment]
    loader._caption_frames = fake_frames  # type: ignore[assignment]

    text = asyncio.run(loader.load(str(clip), persist=False))

    assert "the speaker introduces the roadmap" in text
    assert "- [00:00] a title slide" in text
    assert "- [00:15] an architecture diagram" in text


def test_load_respects_audio_disabled(loader: VideoLoader, tmp_path, monkeypatch):
    from upstream_ext import video_loader as vl_mod

    clip = tmp_path / "clip.mp4"
    clip.write_bytes(b"not a real video")

    monkeypatch.setenv("COGNEE_VIDEO_AUDIO_ENABLED", "false")

    called = {"audio": False}

    async def fake_meta(_f):
        return {"content_hash": "cafebabe"}

    async def fake_audio(_path):
        called["audio"] = True
        return "should not appear"

    async def fake_frames(_path, **_kwargs):
        return [(0.0, "a chart")]

    monkeypatch.setattr(vl_mod, "get_file_metadata", fake_meta)
    loader._transcribe_audio = fake_audio  # type: ignore[assignment]
    loader._caption_frames = fake_frames  # type: ignore[assignment]

    text = asyncio.run(loader.load(str(clip), persist=False))

    assert called["audio"] is False
    assert "should not appear" not in text
    assert "_No audio transcript available._" in text
    assert "- [00:00] a chart" in text


def test_load_missing_file_raises(loader: VideoLoader):
    with pytest.raises(FileNotFoundError):
        asyncio.run(loader.load("C:/nonexistent/does_not_exist.mp4", persist=False))
