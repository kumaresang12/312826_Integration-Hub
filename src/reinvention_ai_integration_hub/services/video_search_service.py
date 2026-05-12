"""Lightweight video search helpers for learning-resource cards.

The ask-mode fallback should be able to return directly playable videos without
requiring the LLM to invent links.  YouTube's public search page includes the
metadata we need in ``ytInitialData``; this helper extracts a small, structured
set of video results and fails closed when that markup changes.
"""

from __future__ import annotations

import json
import logging
import os
import re
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import quote_plus

import aiohttp

logger = logging.getLogger(__name__)

# Singleton instance for VideoSearchService
_video_search_service_instance: "VideoSearchService | None" = None


@dataclass
class VideoSearchResult:
    """Result container for video search operations."""

    videos: list[dict[str, Any]] = field(default_factory=list)
    query: str = ""
    error: str | None = None

    @property
    def has_videos(self) -> bool:
        """Return True if at least one video was found."""
        return len(self.videos) > 0

YOUTUBE_SEARCH_URL = "https://www.youtube.com/results?search_query={query}"
YOUTUBE_WATCH_URL = "https://www.youtube.com/watch?v={video_id}"


def is_learning_video_query(query: str) -> bool:
    """Return True when the user is asking for learning/video resources."""
    clean_query = " ".join((query or "").lower().split())
    if not clean_query:
        return False

    learning_signals = (
        "how do i",
        "how to",
        "learn",
        "learning",
        "training",
        "tutorial",
        "video",
        "course",
        "set up",
        "setup",
        "configure",
        "implement",
        "implementation",
        "install",
        "deploy",
        "explain",
        "what is",
        "introduction to",
        "overview of",
        "guide",
        "guide to",
        "understand",
        "understanding",
        "walkthrough",
        "step by step",
        "best practices",
        "how does",
        "deep dive",
        "use case",
        "provide",
    )
    return any(signal in clean_query for signal in learning_signals)


class VideoSearchService:
    """Search public video platforms and normalize results for Canvas."""

    _YT_INITIAL_DATA_RE = re.compile(
        r"ytInitialData\s*=\s*(\{.*?\});\s*</script>",
        re.DOTALL,
    )

    @staticmethod
    def is_learning_query(query: str) -> bool:
        """Return True when query is learning/video oriented.

        This is a static method wrapper around the module-level function
        for convenient access via the class.
        """
        return is_learning_video_query(query)

    async def search_videos(
        self, query: str, *, limit: int = 3, timeout_seconds: int = 15
    ) -> VideoSearchResult:
        """Search for learning videos and return a structured result.

        This method wraps ``search_learning_videos`` and returns a
        ``VideoSearchResult`` object with ``has_videos`` and ``videos``
        properties for convenient checking.
        """
        try:
            videos = await self.search_learning_videos(
                query, limit=limit, timeout_seconds=timeout_seconds
            )
            return VideoSearchResult(videos=videos, query=query)
        except Exception as exc:
            logger.warning("[VIDEO_SEARCH] search_videos failed: %s", exc)
            return VideoSearchResult(videos=[], query=query, error=str(exc))

    async def search_learning_videos(
        self, query: str, *, limit: int = 3, timeout_seconds: int = 15
    ) -> list[dict[str, Any]]:
        """Return 2-3 specific video components for a learning query.

        Results are intentionally limited to videos with concrete URL,
        thumbnail, duration, and platform fields so the UI can render or play
        them directly.
        """
        clean_query = " ".join(query.split())
        if not clean_query:
            return []

        search_query = quote_plus(f"{clean_query}")
        url = YOUTUBE_SEARCH_URL.format(query=search_query)
        configured_timeout = int(os.getenv("VIDEO_SEARCH_TIMEOUT_SECONDS", str(timeout_seconds)))
        max_retries = max(1, int(os.getenv("VIDEO_SEARCH_MAX_RETRIES", "2")))
        timeout = aiohttp.ClientTimeout(total=configured_timeout)
        headers = {
            "Accept-Language": "en-US,en;q=0.9",
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0 Safari/537.36"
            ),
        }

        html = ""
        for attempt in range(1, max_retries + 1):
            try:
                async with aiohttp.ClientSession(timeout=timeout, headers=headers) as session:
                    async with session.get(url) as response:
                        if response.status >= 400:
                            logger.warning(
                                "[VIDEO_SEARCH] YouTube search failed status=%s attempt=%s/%s",
                                response.status,
                                attempt,
                                max_retries,
                            )
                            # Retry only for likely transient cases.
                            if response.status in {429, 500, 502, 503, 504} and attempt < max_retries:
                                continue
                            return []
                        html = await response.text()
                        break
            except Exception as exc:
                logger.warning(
                    "[VIDEO_SEARCH] YouTube search failed attempt=%s/%s error=%s: %s",
                    attempt,
                    max_retries,
                    type(exc).__name__,
                    exc,
                )
                if attempt >= max_retries:
                    return []

        if not html:
            return []

        return self._extract_youtube_videos(html, limit=limit)

    @classmethod
    def _extract_youtube_videos(
        cls, html: str, *, limit: int = 3
    ) -> list[dict[str, Any]]:
        match = cls._YT_INITIAL_DATA_RE.search(html)
        if not match:
            return []

        try:
            initial_data = json.loads(match.group(1))
        except json.JSONDecodeError:
            logger.warning("[VIDEO_SEARCH] Failed to parse ytInitialData")
            return []

        videos: list[dict[str, Any]] = []
        seen_ids: set[str] = set()
        for renderer in cls._walk_video_renderers(initial_data):
            video_id = renderer.get("videoId")
            if not video_id or video_id in seen_ids:
                continue

            title = cls._text_from_runs(renderer.get("title")) or cls._text_from_runs(
                renderer.get("headline")
            )
            duration = cls._text_from_runs(renderer.get("lengthText"))
            thumbnail = cls._best_thumbnail_url(renderer.get("thumbnail"))
            # Keep extraction resilient to transient YouTube markup differences.
            # A valid video card only needs video_id + title for URL/title rendering.
            if not title:
                continue

            seen_ids.add(video_id)
            videos.append(
                {
                    "type": "video",
                    "title": title,
                    "url": YOUTUBE_WATCH_URL.format(video_id=video_id),
                    "thumbnail": thumbnail,
                    "duration": duration,
                    "platform": "YouTube",
                    "source": "LLM",
                }
            )
            if len(videos) >= limit:
                break

        return videos

    @classmethod
    def _walk_video_renderers(cls, value: Any) -> list[dict[str, Any]]:
        if isinstance(value, dict):
            renderer = value.get("videoRenderer")
            if isinstance(renderer, dict):
                return [renderer]

            found: list[dict[str, Any]] = []
            for child in value.values():
                found.extend(cls._walk_video_renderers(child))
            return found

        if isinstance(value, list):
            found: list[dict[str, Any]] = []
            for child in value:
                found.extend(cls._walk_video_renderers(child))
            return found

        return []

    @staticmethod
    def _text_from_runs(value: Any) -> str:
        if not isinstance(value, dict):
            return ""
        if isinstance(value.get("simpleText"), str):
            return value["simpleText"].strip()
        runs = value.get("runs")
        if isinstance(runs, list):
            return "".join(
                run.get("text", "") for run in runs if isinstance(run, dict)
            ).strip()
        return ""

    @staticmethod
    def _best_thumbnail_url(value: Any) -> str:
        if not isinstance(value, dict):
            return ""
        thumbnails = value.get("thumbnails")
        if not isinstance(thumbnails, list) or not thumbnails:
            return ""
        best = max(
            (thumb for thumb in thumbnails if isinstance(thumb, dict)),
            key=lambda thumb: int(thumb.get("width") or 0),
            default={},
        )
        return best.get("url", "")


def get_video_search_service() -> VideoSearchService:
    """Factory function to get or create the VideoSearchService singleton."""
    global _video_search_service_instance
    if _video_search_service_instance is None:
        _video_search_service_instance = VideoSearchService()
    return _video_search_service_instance