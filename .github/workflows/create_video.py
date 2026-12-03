import os
import time
import requests
import subprocess
from pathlib import Path

API = "https://apihub.agnes-ai.com"
KEY = os.environ["AGNES_API_KEY"]
TOPIC = os.environ["VIDEO_TOPIC"]

MODEL = "agnes-video-2.5-flash"
HEADERS = {
    "Authorization": f"Bearer {KEY}",
    "Content-Type": "application/json"
}

OUT = Path("output")
OUT.mkdir(exist_ok=True)

def create_clip(number):
    prompt = (
        f"Create a cinematic vertical Bengali storytelling video scene "
        f"about: {TOPIC}. Scene {number} of 6. "
        "Realistic visuals, smooth camera movement, consistent visual style, "
        "no text, no subtitles, 9:16 portrait."
    )

    response = requests.post(
        API + "/v1/videos",
        headers=HEADERS,
        json={
            "model": MODEL,
            "prompt": prompt,
            "mode": "text",
            "seconds": "10",
            "size": "720P",
            "aspect_ratio": "9:16",
            "n": 1
        },
        timeout=120
    )
    response.raise_for_status()
    data = response.json()

    video_id = data.get("video_id") or data.get("id")
    if not video_id:
        raise RuntimeError(f"No video ID: {data}")

    for _ in range(60):
        time.sleep(15)
        check = requests.get(
            API + "/agnesapi",
            headers=HEADERS,
            params={
                "video_id": video_id,
                "model_name": MODEL
            },
            timeout=60
        )
        check.raise_for_status()
        result = check.json()

        if result.get("status") == "completed":
            url = result.get("url") or result.get("video_url")
            if not url:
                raise RuntimeError(f"Video URL missing: {result}")

            file = OUT / f"clip_{number}.mp4"
            video = requests.get(url, timeout=180)
            video.raise_for_status()
            file.write_bytes(video.content)
            return file

        if result.get("status") == "failed":
            raise RuntimeError(f"Video generation failed: {result}")

    raise TimeoutError("Video generation timed out")

clips = []

for i in range(1, 7):
    print(f"Creating scene {i}/6")
    clips.append(create_clip(i))

list_file = OUT / "clips.txt"
with list_file.open("w") as f:
    for clip in clips:
        f.write(f"file '{clip.resolve()}'\n")

subprocess.run([
    "ffmpeg", "-y",
    "-f", "concat", "-safe", "0",
    "-i", str(list_file),
    "-c:v", "libx264",
    "-pix_fmt", "yuv420p",
    "-an",
    str(OUT / "rishi_reel.mp4")
], check=True)

print("Video created:", OUT / "rishi_reel.mp4")
