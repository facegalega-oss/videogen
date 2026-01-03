# pexels_client.py
import requests
from config import PEXELS_API_KEY

class PexelsClient:
    BASE_URL = "https://api.pexels.com/videos/search"

    def __init__(self):
        if not PEXELS_API_KEY:
            raise ValueError("API KEY do Pexels não configurada.")
        self.headers = {
            "Authorization": PEXELS_API_KEY
        }

    def search_videos(self, query, per_page=10):
        params = {
            "query": query,
            "per_page": per_page
        }

        response = requests.get(
            self.BASE_URL,
            headers=self.headers,
            params=params,
            timeout=10
        )

        response.raise_for_status()
        return response.json()
