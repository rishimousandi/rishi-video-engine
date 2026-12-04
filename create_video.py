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
        f"Create a cinematic vertical 9:16 video scene "
        f"about {TOPIC}. Scene {number} of 6. "
        "Bengali storytelling style, realistic visuals, "
        "smooth camera movement, consistent characters, "
        "no text, no subtitles."
    )

    response = requests.post(
        API + "/v1/videos",
        headers=HEADERS,
        json={
            "model": MODEL,
            "prompt": prompt,
            "seconds": "10",
            "size": "720P",
            "aspect_ratio": "9:16"
        },
        timeout=120
    )
   if not response.ok:
    print("AGNES ERROR:", response.status_code)
    print("DETAILS:", response.text)
    raise RuntimeError("Agnes video request failed")

data = response.json() 

    video_id = data.get("video_id") or data.get("id")
    if not video_id:
        raise RuntimeError(f"Video ID missing: {data}")

    for attempt in range(60):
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

        status = result.get("status")

        if status == "completed":
            url = result.get("url") or result.get("video_url")
            if not url:
                raise RuntimeError("Video URL missing")

            video = requests.get(url, timeout=180)
            video.raise_for_status()

            path = OUT / f"clip_{number}.mp4"
            path.write_bytes(video.content)
            return path

        if status == "failed":
            raise RuntimeError(str(result))

    raise TimeoutError("Video generation timed out")


clips = []

for number in range(1, 7):
    print(f"Generating scene {number}/6")
    clips.append(create_clip(number))

list_file = OUT / "clips.txt"

with list_file.open("w") as file:
    for clip in clips:
        file.write(f"file '{clip.resolve()}'\n")

subprocess.run([
    "ffmpeg",
    "-y",
    "-f", "concat",
    "-safe", "0",
    "-i", str(list_file),
    "-c:v", "libx264",
    "-pix_fmt", "yuv420p",
    "-an",
    str(OUT / "rishi_reel.mp4")
], check=True)

print("SUCCESS: Video created")
