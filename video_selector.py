# video_selector.py
import os
import requests
from config import DOWNLOAD_DIR, VIDEO_PROFILES

class VideoSelector:

    def __init__(self):
        os.makedirs(DOWNLOAD_DIR, exist_ok=True)

    def filter_by_profile(self, videos, profile_key):
        profile = VIDEO_PROFILES[profile_key]
        selected = []

        for video in videos:
            for file in video.get("video_files", []):
                width = file.get("width")
                height = file.get("height")

                if not width or not height:
                    continue

                ratio = width / height

                if (
                    profile["min_ratio"] <= ratio <= profile["max_ratio"]
                    and file.get("file_type") == "video/mp4"
                ):
                    selected.append({
                        "id": video["id"],
                        "url": file["link"],
                        "width": width,
                        "height": height
                    })
                    break

        return selected

    def download_video(self, url, filename):
        path = os.path.join(DOWNLOAD_DIR, filename)

        with requests.get(url, stream=True, timeout=20) as r:
            r.raise_for_status()
            with open(path, "wb") as f:
                for chunk in r.iter_content(8192):
                    if chunk:
                        f.write(chunk)

        return path