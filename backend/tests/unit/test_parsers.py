"""Unit tests for RAG parsers (PDF, URL, YouTube)."""

import pytest
from unittest.mock import MagicMock, patch


class TestPdfParser:
    def test_parse_pdf_returns_text(self):
        fake_page = MagicMock()
        fake_page.get_text.return_value = "Page one content"
        fake_doc = MagicMock()
        fake_doc.__iter__ = MagicMock(return_value=iter([fake_page]))

        with patch("pymupdf.open", return_value=fake_doc):
            from app.rag.parsers.pdf import parse_pdf
            result = parse_pdf(b"fake-pdf-bytes")

        assert "Page one content" in result

    def test_parse_pdf_joins_multiple_pages(self):
        pages = [MagicMock(), MagicMock()]
        pages[0].get_text.return_value = "First page"
        pages[1].get_text.return_value = "Second page"
        fake_doc = MagicMock()
        fake_doc.__iter__ = MagicMock(return_value=iter(pages))

        with patch("pymupdf.open", return_value=fake_doc):
            from app.rag.parsers.pdf import parse_pdf
            result = parse_pdf(b"fake-pdf-bytes")

        assert "First page" in result
        assert "Second page" in result

    def test_parse_pdf_empty_doc(self):
        fake_doc = MagicMock()
        fake_doc.__iter__ = MagicMock(return_value=iter([]))

        with patch("pymupdf.open", return_value=fake_doc):
            from app.rag.parsers.pdf import parse_pdf
            result = parse_pdf(b"empty-pdf")

        assert result == ""


class TestUrlParser:
    def test_parse_url_returns_text(self):
        with (
            patch("trafilatura.fetch_url", return_value="<html>content</html>"),
            patch("trafilatura.extract", return_value="Extracted article text"),
        ):
            from app.rag.parsers.url import parse_url
            result = parse_url("https://example.com/article")

        assert result == "Extracted article text"

    def test_parse_url_raises_when_fetch_fails(self):
        with patch("trafilatura.fetch_url", return_value=None):
            from app.rag.parsers.url import parse_url
            with pytest.raises(ValueError, match="Could not fetch URL"):
                parse_url("https://example.com/broken")

    def test_parse_url_raises_when_extract_fails(self):
        with (
            patch("trafilatura.fetch_url", return_value="<html></html>"),
            patch("trafilatura.extract", return_value=None),
        ):
            from app.rag.parsers.url import parse_url
            with pytest.raises(ValueError, match="Could not extract content"):
                parse_url("https://example.com/empty")


class TestYoutubeParser:
    def test_extract_video_id_standard_url(self):
        from app.rag.parsers.youtube import extract_video_id
        vid = extract_video_id("https://www.youtube.com/watch?v=dQw4w9WgXcQ")
        assert vid == "dQw4w9WgXcQ"

    def test_extract_video_id_short_url(self):
        from app.rag.parsers.youtube import extract_video_id
        vid = extract_video_id("https://youtu.be/dQw4w9WgXcQ")
        assert vid == "dQw4w9WgXcQ"

    def test_extract_video_id_raises_on_invalid(self):
        from app.rag.parsers.youtube import extract_video_id
        with pytest.raises(ValueError, match="Could not extract YouTube video ID"):
            extract_video_id("https://example.com/not-a-youtube-url")

    def test_parse_youtube_joins_transcript(self):
        transcript = [
            {"text": "Hello world", "start": 0.0, "duration": 2.0},
            {"text": "This is a test", "start": 2.0, "duration": 3.0},
        ]
        with patch(
            "app.rag.parsers.youtube.YouTubeTranscriptApi.get_transcript",
            return_value=transcript,
            create=True,
        ):
            from app.rag.parsers.youtube import parse_youtube
            result = parse_youtube("https://www.youtube.com/watch?v=dQw4w9WgXcQ")

        assert result == "Hello world This is a test"

    def test_parse_youtube_raises_on_bad_url(self):
        from app.rag.parsers.youtube import parse_youtube
        with pytest.raises(ValueError):
            parse_youtube("https://example.com/not-youtube")
