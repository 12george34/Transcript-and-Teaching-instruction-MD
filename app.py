import os
import re
import io
import json
from urllib.parse import urlparse, parse_qs
from urllib.request import urlopen, Request

from flask import Flask, render_template, request, send_file, jsonify
from youtube_transcript_api import YouTubeTranscriptApi

# Path to your teaching instructions file.
# This file lives right next to app.py in the repo, so it works both locally and when deployed.
TEACHING_INSTRUCTIONS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "teaching_instructions.txt")

app = Flask(__name__)


def extract_video_id(url: str) -> str:
    parsed = urlparse(url)

    if parsed.hostname in ("youtu.be",):
        return parsed.path.lstrip("/")

    if parsed.hostname and "youtube.com" in parsed.hostname:
        if parsed.path == "/watch":
            return parse_qs(parsed.query).get("v", [None])[0]
        if parsed.path.startswith(("/shorts/", "/embed/")):
            return parsed.path.split("/")[2]

    return url.strip()


def get_video_title(video_url: str) -> str:
    oembed_url = f"https://www.youtube.com/oembed?url={video_url}&format=json"
    req = Request(oembed_url, headers={"User-Agent": "Mozilla/5.0"})
    with urlopen(req, timeout=10) as response:
        data = json.loads(response.read().decode("utf-8"))
        return data.get("title", "").strip()


def safe_filename(name: str) -> str:
    return re.sub(r'[\\/:*?"<>|]', "-", name).strip()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/generate", methods=["POST"])
def generate():
    try:
        data = request.get_json(silent=True) or {}
        url = (data.get("url") or "").strip()

        if not url:
            return jsonify({"error": "Please paste a YouTube video URL."}), 400

        video_id = extract_video_id(url)
        if not video_id:
            return jsonify({"error": "Couldn't extract a video ID from that URL."}), 400

        try:
            video_title = get_video_title(url) or video_id
        except Exception:
            video_title = video_id

        try:
            fetched_transcript = YouTubeTranscriptApi.get_transcript(video_id)
            full_text = " ".join([entry["text"] for entry in fetched_transcript])
        except Exception as e:
            return jsonify({"error": f"Couldn't fetch transcript: {e}"}), 400

        try:
            with open(TEACHING_INSTRUCTIONS_PATH, "r", encoding="utf-8") as f:
                teaching_instructions = f.read()
        except FileNotFoundError:
            teaching_instructions = ""

        md_content = f"""# {video_title}

## Teaching Instructions

{teaching_instructions}

## Transcript

{full_text}
"""

        safe_name = safe_filename(video_title)
        buffer = io.BytesIO(md_content.encode("utf-8"))
        buffer.seek(0)

        return send_file(
            buffer,
            mimetype="text/markdown",
            as_attachment=True,
            download_name=f"{safe_name}.md",
        )
    except Exception as e:
        # Catch-all so the frontend always gets a real error message instead of a blank crash page
        return jsonify({"error": f"Unexpected server error: {e}"}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)