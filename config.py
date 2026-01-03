# config.py
import os

from dotenv import load_dotenv
# Carrega .env
load_dotenv()

# ==========================
# CONFIGURAÇÕES GERAIS
# ==========================

PEXELS_API_KEY = os.getenv("PEXELS_API_KEY")
if not PEXELS_API_KEY:
    raise RuntimeError("PEXELS_API_KEY não encontrada no .env")

DOWNLOAD_DIR = "downloads"
TTS_DIR = "tts"
MAX_RESULTS = 10

VIDEO_PROFILES = {
    "vertical": {
        "min_ratio": 0.55,
        "max_ratio": 0.60,
        "label": "9:16 (Reels / TikTok / Shorts)"
    },
    "horizontal": {
        "min_ratio": 1.70,
        "max_ratio": 1.80,
        "label": "16:9 (YouTube)"
    },
    "square": {
        "min_ratio": 0.95,
        "max_ratio": 1.05,
        "label": "1:1 (Instagram / Facebook)"
    }
}

# EDGE TTS
"""
    pt-BR-AntonioNeural                Male      General                Friendly, Positive
    pt-BR-FranciscaNeural              Female    General                Friendly, Positive
    pt-BR-ThalitaMultilingualNeural    Female    General                Friendly, Positive
    
    pt-PT-DuarteNeural                 Male      General                Friendly, Positive
    pt-PT-RaquelNeural                 Female    General                Friendly, Positive
"""

TTS_VOICE = {
        "Antonio" : "pt-BR-AntonioNeural",
        "Francisca" : "pt-BR-FranciscaNeural",
        "Thalita" : "pt-BR-ThalitaMultilingualNeural",
        "Duarte" : "pt-PT-DuarteNeural",
        "Raquel" : "pt-PT-RaquelNeural",    
    }