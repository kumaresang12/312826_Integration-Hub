"""Tests for VideoSearchService and related helpers."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

_src = Path(__file__).resolve().parent.parent / "src"
_pkg = _src / "reinvention_ai_integration_hub"
_services = _pkg / "services"
for p in (_src, _pkg, _services):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from video_search_service import (
    VideoSearchResult,
    VideoSearchService,
    get_video_search_service,
    is_learning_video_query,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_SAMPLE_HTML = """
<html><script>
var ytInitialData = {
  "contents": [
    {"videoRenderer": {
      "videoId": "abc123",
      "title": {"runs": [{"text": "Build Integration Workflows"}]},
      "lengthText": {"simpleText": "12:34"},
      "thumbnail": {"thumbnails": [
        {"url": "https://i.ytimg.com/vi/abc123/default.jpg", "width": 120},
        {"url": "https://i.ytimg.com/vi/abc123/hqdefault.jpg", "width": 480}
      ]}
    }},
    {"videoRenderer": {
      "videoId": "def456",
      "title": {"simpleText": "Integration Hub Tutorial"},
      "lengthText": {"simpleText": "8:10"},
      "thumbnail": {"thumbnails": [
        {"url": "https://i.ytimg.com/vi/def456/hqdefault.jpg", "width": 480}
      ]}
    }},
    {"videoRenderer": {
      "videoId": "ghi789",
      "title": {"runs": [{"text": "SAP Setup Guide"}]},
      "lengthText": {"simpleText": "5:00"},
      "thumbnail": {"thumbnails": [
        {"url": "https://i.ytimg.com/vi/ghi789/hqdefault.jpg", "width": 480}
      ]}
    }}
  ]
};
</script></html>
"""


# ---------------------------------------------------------------------------
# VideoSearchResult
# ---------------------------------------------------------------------------


class TestVideoSearchResult:
    def test_has_videos_true_when_videos_present(self):
        result = VideoSearchResult(videos=[{"url": "https://youtube.com/watch?v=x"}])
        assert result.has_videos is True

    def test_has_videos_false_when_empty(self):
        result = VideoSearchResult(videos=[])
        assert result.has_videos is False

    def test_error_defaults_to_none(self):
        result = VideoSearchResult(videos=[], query="test")
        assert result.error is None


# ---------------------------------------------------------------------------
# is_learning_video_query
# ---------------------------------------------------------------------------


class TestIsLearningVideoQuery:
    @pytest.mark.parametrize(
        "query",
        [
            "how to configure SAP workflow",
            "how do i set up integration hub",
            "learn SAP basis",
            "tutorial on workflow automation",
            "training video for new joiners",
            "step by step guide to deploying",
            "deep dive into integration patterns",
            "best practices for API design",
            "overview of SAP modules",
            "introduction to integration hub",
            "walkthrough of the deployment process",
            "explain the difference between REST and SOAP",
            "what is an API gateway",
            "guide to setting up CI/CD",
            "understanding SAP architecture",
            "provide me a video on configure",
            "use case for microservices",
            "IMPLEMENTATION of SAP workflow",
        ],
    )
    def test_returns_true_for_learning_signals(self, query: str):
        assert is_learning_video_query(query) is True

    @pytest.mark.parametrize(
        "query",
        [
            "show me the monthly report",
            "list all active employees",
            "run payroll for march",
            "approve the leave request",
            "check my notifications",
        ],
    )
    def test_returns_false_for_non_learning_queries(self, query: str):
        assert is_learning_video_query(query) is False

    def test_case_insensitive(self):
        assert is_learning_video_query("HOW TO Configure Workflow") is True

    def test_empty_string_returns_false(self):
        assert is_learning_video_query("") is False

    def test_none_like_empty_returns_false(self):
        assert is_learning_video_query("   ") is False


# ---------------------------------------------------------------------------
# VideoSearchService.is_learning_query (static wrapper)
# ---------------------------------------------------------------------------


class TestIsLearningQuery:
    def test_delegates_to_module_function(self):
        assert VideoSearchService.is_learning_query("how to deploy") is True
        assert VideoSearchService.is_learning_query("run monthly report") is False


# ---------------------------------------------------------------------------
# VideoSearchService._text_from_runs
# ---------------------------------------------------------------------------


class TestTextFromRuns:
    def test_simple_text(self):
        assert VideoSearchService._text_from_runs({"simpleText": "Hello"}) == "Hello"

    def test_runs_list(self):
        value = {"runs": [{"text": "Build "}, {"text": "Workflows"}]}
        assert VideoSearchService._text_from_runs(value) == "Build Workflows"

    def test_runs_skips_non_dict_items(self):
        value = {"runs": [{"text": "Valid"}, "not_a_dict", {"text": " item"}]}
        assert VideoSearchService._text_from_runs(value) == "Valid item"

    def test_strips_whitespace(self):
        assert VideoSearchService._text_from_runs({"simpleText": "  padded  "}) == "padded"

    def test_non_dict_input_returns_empty(self):
        assert VideoSearchService._text_from_runs(None) == ""
        assert VideoSearchService._text_from_runs("string") == ""
        assert VideoSearchService._text_from_runs([]) == ""

    def test_empty_dict_returns_empty(self):
        assert VideoSearchService._text_from_runs({}) == ""


# ---------------------------------------------------------------------------
# VideoSearchService._best_thumbnail_url
# ---------------------------------------------------------------------------


class TestBestThumbnailUrl:
    def test_picks_highest_width(self):
        value = {
            "thumbnails": [
                {"url": "https://example.com/low.jpg", "width": 120},
                {"url": "https://example.com/high.jpg", "width": 480},
                {"url": "https://example.com/mid.jpg", "width": 320},
            ]
        }
        assert VideoSearchService._best_thumbnail_url(value) == "https://example.com/high.jpg"

    def test_single_thumbnail(self):
        value = {"thumbnails": [{"url": "https://example.com/only.jpg", "width": 120}]}
        assert VideoSearchService._best_thumbnail_url(value) == "https://example.com/only.jpg"

    def test_empty_thumbnails_list_returns_empty(self):
        assert VideoSearchService._best_thumbnail_url({"thumbnails": []}) == ""

    def test_non_dict_input_returns_empty(self):
        assert VideoSearchService._best_thumbnail_url(None) == ""
        assert VideoSearchService._best_thumbnail_url("string") == ""

    def test_missing_width_treated_as_zero(self):
        value = {
            "thumbnails": [
                {"url": "https://example.com/no_width.jpg"},
                {"url": "https://example.com/has_width.jpg", "width": 100},
            ]
        }
        assert VideoSearchService._best_thumbnail_url(value) == "https://example.com/has_width.jpg"


# ---------------------------------------------------------------------------
# VideoSearchService._walk_video_renderers
# ---------------------------------------------------------------------------


class TestWalkVideoRenderers:
    def test_finds_direct_video_renderer(self):
        data = {"videoRenderer": {"videoId": "abc"}}
        result = VideoSearchService._walk_video_renderers(data)
        assert result == [{"videoId": "abc"}]

    def test_finds_nested_video_renderer(self):
        data = {"contents": [{"videoRenderer": {"videoId": "xyz"}}]}
        result = VideoSearchService._walk_video_renderers(data)
        assert result == [{"videoId": "xyz"}]

    def test_finds_multiple_renderers(self):
        data = {
            "contents": [
                {"videoRenderer": {"videoId": "v1"}},
                {"videoRenderer": {"videoId": "v2"}},
            ]
        }
        result = VideoSearchService._walk_video_renderers(data)
        assert len(result) == 2

    def test_non_dict_non_list_returns_empty(self):
        assert VideoSearchService._walk_video_renderers("string") == []
        assert VideoSearchService._walk_video_renderers(42) == []
        assert VideoSearchService._walk_video_renderers(None) == []

    def test_empty_list_returns_empty(self):
        assert VideoSearchService._walk_video_renderers([]) == []


# ---------------------------------------------------------------------------
# VideoSearchService._extract_youtube_videos
# ---------------------------------------------------------------------------


class TestExtractYoutubeVideos:
    def test_returns_videos_with_all_fields(self):
        videos = VideoSearchService._extract_youtube_videos(_SAMPLE_HTML, limit=3)
        assert len(videos) == 3
        first = videos[0]
        assert first["type"] == "video"
        assert first["title"] == "Build Integration Workflows"
        assert first["url"] == "https://www.youtube.com/watch?v=abc123"
        assert first["thumbnail"] == "https://i.ytimg.com/vi/abc123/hqdefault.jpg"
        assert first["duration"] == "12:34"
        assert first["platform"] == "YouTube"
        assert first["source"] == "LLM"

    def test_respects_limit(self):
        videos = VideoSearchService._extract_youtube_videos(_SAMPLE_HTML, limit=1)
        assert len(videos) == 1

    def test_deduplicates_by_video_id(self):
        html = """
        <html><script>
        var ytInitialData = {"contents": [
          {"videoRenderer": {"videoId": "dup", "title": {"simpleText": "First"}}},
          {"videoRenderer": {"videoId": "dup", "title": {"simpleText": "Duplicate"}}}
        ]};
        </script></html>
        """
        videos = VideoSearchService._extract_youtube_videos(html, limit=5)
        assert len(videos) == 1
        assert videos[0]["title"] == "First"

    def test_skips_video_without_title(self):
        html = """
        <html><script>
        var ytInitialData = {"contents": [
          {"videoRenderer": {"videoId": "notitle"}},
          {"videoRenderer": {"videoId": "hastitle", "title": {"simpleText": "Good Video"}}}
        ]};
        </script></html>
        """
        videos = VideoSearchService._extract_youtube_videos(html, limit=5)
        assert len(videos) == 1
        assert videos[0]["url"] == "https://www.youtube.com/watch?v=hastitle"

    def test_accepts_video_without_duration_or_thumbnail(self):
        html = """
        <html><script>
        var ytInitialData = {"contents": [
          {"videoRenderer": {"videoId": "minimal", "title": {"simpleText": "Minimal Video"}}}
        ]};
        </script></html>
        """
        videos = VideoSearchService._extract_youtube_videos(html, limit=3)
        assert len(videos) == 1
        assert videos[0]["title"] == "Minimal Video"
        assert videos[0]["duration"] == ""
        assert videos[0]["thumbnail"] == ""

    def test_returns_empty_when_no_yt_initial_data(self):
        html = "<html><body>No script here</body></html>"
        assert VideoSearchService._extract_youtube_videos(html) == []

    def test_returns_empty_on_json_parse_failure(self):
        html = "<html><script>var ytInitialData = {invalid json};</script></html>"
        assert VideoSearchService._extract_youtube_videos(html) == []

    def test_uses_headline_as_title_fallback(self):
        html = """
        <html><script>
        var ytInitialData = {"contents": [
          {"videoRenderer": {
            "videoId": "headlineid",
            "headline": {"simpleText": "Headline Title"}
          }}
        ]};
        </script></html>
        """
        videos = VideoSearchService._extract_youtube_videos(html, limit=3)
        assert len(videos) == 1
        assert videos[0]["title"] == "Headline Title"


# ---------------------------------------------------------------------------
# VideoSearchService.search_learning_videos (async, mocked HTTP)
# ---------------------------------------------------------------------------


class TestSearchLearningVideos:
    def test_empty_query_returns_empty(self):
        svc = VideoSearchService()
        result = asyncio.get_event_loop().run_until_complete(
            svc.search_learning_videos("   ")
        )
        assert result == []

    def test_returns_parsed_videos_on_success(self):
        svc = VideoSearchService()

        mock_response = MagicMock()
        mock_response.status = 200
        mock_response.text = AsyncMock(return_value=_SAMPLE_HTML)
        mock_response.__aenter__ = AsyncMock(return_value=mock_response)
        mock_response.__aexit__ = AsyncMock(return_value=False)

        mock_session = MagicMock()
        mock_session.get = MagicMock(return_value=mock_response)
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=False)

        with patch("aiohttp.ClientSession", return_value=mock_session):
            videos = asyncio.get_event_loop().run_until_complete(
                svc.search_learning_videos("how to configure SAP", limit=2)
            )

        assert len(videos) == 2
        assert all(v["platform"] == "YouTube" for v in videos)

    def test_returns_empty_on_http_error(self):
        svc = VideoSearchService()

        mock_response = MagicMock()
        mock_response.status = 429
        mock_response.__aenter__ = AsyncMock(return_value=mock_response)
        mock_response.__aexit__ = AsyncMock(return_value=False)

        mock_session = MagicMock()
        mock_session.get = MagicMock(return_value=mock_response)
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=False)

        with patch("aiohttp.ClientSession", return_value=mock_session):
            videos = asyncio.get_event_loop().run_until_complete(
                svc.search_learning_videos("tutorial")
            )

        assert videos == []

    def test_returns_empty_on_network_exception(self):
        svc = VideoSearchService()

        mock_session = MagicMock()
        mock_session.__aenter__ = AsyncMock(side_effect=Exception("Connection refused"))
        mock_session.__aexit__ = AsyncMock(return_value=False)

        with patch("aiohttp.ClientSession", return_value=mock_session):
            videos = asyncio.get_event_loop().run_until_complete(
                svc.search_learning_videos("tutorial")
            )

        assert videos == []


# ---------------------------------------------------------------------------
# VideoSearchService.search_videos (wraps search_learning_videos)
# ---------------------------------------------------------------------------


class TestSearchVideos:
    def test_returns_video_search_result_on_success(self):
        svc = VideoSearchService()

        mock_response = MagicMock()
        mock_response.status = 200
        mock_response.text = AsyncMock(return_value=_SAMPLE_HTML)
        mock_response.__aenter__ = AsyncMock(return_value=mock_response)
        mock_response.__aexit__ = AsyncMock(return_value=False)

        mock_session = MagicMock()
        mock_session.get = MagicMock(return_value=mock_response)
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=False)

        with patch("aiohttp.ClientSession", return_value=mock_session):
            result = asyncio.get_event_loop().run_until_complete(
                svc.search_videos("how to configure SAP", limit=3)
            )

        assert isinstance(result, VideoSearchResult)
        assert result.has_videos is True
        assert result.query == "how to configure SAP"
        assert result.error is None

    def test_returns_empty_result_with_error_on_exception(self):
        svc = VideoSearchService()

        with patch.object(
            svc,
            "search_learning_videos",
            AsyncMock(side_effect=RuntimeError("boom")),
        ):
            result = asyncio.get_event_loop().run_until_complete(
                svc.search_videos("tutorial")
            )

        assert isinstance(result, VideoSearchResult)
        assert result.has_videos is False
        assert result.error == "boom"


# ---------------------------------------------------------------------------
# get_video_search_service (singleton)
# ---------------------------------------------------------------------------


class TestGetVideoSearchService:
    def test_returns_video_search_service_instance(self):
        svc = get_video_search_service()
        assert isinstance(svc, VideoSearchService)

    def test_returns_same_instance_on_repeated_calls(self):
        svc1 = get_video_search_service()
        svc2 = get_video_search_service()
        assert svc1 is svc2
