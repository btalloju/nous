from youtube_transcript_api import YouTubeTranscriptApi
import re


def extract_video_id(url: str) -> str:
    patterns = [
        r"(?:v=|youtu\.be/)([A-Za-z0-9_-]{11})",
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    raise ValueError(f"Could not extract YouTube video ID from: {url}")


def parse_youtube(url: str) -> str:
    video_id = extract_video_id(url)
    transcript_list = YouTubeTranscriptApi.get_transcript(video_id)
    return " ".join(item["text"] for item in transcript_list)
