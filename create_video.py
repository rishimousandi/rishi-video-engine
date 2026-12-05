import os
import time
import requests
from pathlib import Path

API = "https://apihub.agnes-ai.com"
KEY = os.environ["AGNES_API_KEY"]
TOPIC = os.environ["VIDEO_TOPIC"]
MODEL = "agnes-video-2.5-flash"

headers = {
    "Authorization": f"Bearer {KEY}",
    "Content-Type": "application/json"
}

output = Path("output")
output.mkdir(exist_ok=True)

print("Submitting video request...")

response = requests.post(
    API + "/v1/videos",
    headers=headers,
    json={
        "model": MODEL,
        "prompt": (
            f"Cinematic Bengali storytelling scene about {TOPIC}. "
            "Realistic visuals, smooth camera movement, vertical video."
        ),
        "mode": "text",
        "seconds": "5",
        "size": "720P",
        "aspect_ratio": "9:16",
        "n": 1
    },
    timeout=120
)

print("CREATE RESPONSE:", response.status_code, response.text)

response.raise_for_status()
data = response.json()

video_id = data.get("video_id") or data.get("id")

if not video_id:
    raise RuntimeError("Video ID missing: " + str(data))

for attempt in range(60):
    time.sleep(15)

    result_response = requests.get(
        API + "/agnesapi",
        headers=headers,
        params={
            "video_id": video_id,
            "model_name": MODEL
        },
        timeout=60
    )

    print("CHECK:", result_response.text)
    result_response.raise_for_status()
    result = result_response.json()

    if result.get("status") == "completed":
        url = result.get("url") or result.get("video_url")
        if not url:
            raise RuntimeError("Video URL missing")

        video = requests.get(url, timeout=180)
        video.raise_for_status()

        (output / "test_video.mp4").write_bytes(video.content)
        print("VIDEO CREATED SUCCESSFULLY")
        break

    if result.get("status") == "failed":
        raise RuntimeError(str(result))
else:
    raise TimeoutError("Video generation timed out")
