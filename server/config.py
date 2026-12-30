from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

SERVER_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SERVER_DIR.parent
WORKSPACE_ROOT = PROJECT_ROOT.parent

# Load workspace root .env first, then local .env if present (never overwrite already-set env vars unless local overrides)
ROOT_ENV = WORKSPACE_ROOT / ".env"
LOCAL_ENV = PROJECT_ROOT / ".env"
if ROOT_ENV.exists():
    load_dotenv(ROOT_ENV, override=False)
if LOCAL_ENV.exists():
    load_dotenv(LOCAL_ENV, override=True)

DATA_DIR = SERVER_DIR / "data"
PROJECTS_DIR = DATA_DIR / "projects"
DB_PATH = DATA_DIR / "studio.db"
SETTINGS_PATH = DATA_DIR / "runtime_settings.json"
YOUTUBE_CLIENT_SECRETS_PATH = DATA_DIR / "client_secrets.json"
YOUTUBE_TOKEN_PATH = DATA_DIR / "youtube_token.json"

DATA_DIR.mkdir(parents=True, exist_ok=True)
PROJECTS_DIR.mkdir(parents=True, exist_ok=True)

TEXT_MODELS = [
    m
    for m in [
        os.getenv("GEMINI_MODEL", "").strip(),
        "gemini-2.5-flash",
        "gemini-2.5-flash-lite",
        "gemini-3.5-flash-lite",
        "gemini-2.0-flash",
    ]
    if m
]

IMAGE_MODELS = [
    m
    for m in [
        os.getenv("GEMINI_IMAGE_MODEL", "").strip(),
        "gemini-2.5-flash-image",
        "gemini-3.1-flash-lite-image",
        "gemini-2.0-flash-exp-image-generation",
    ]
    if m
]

DEFAULT_RUNTIME_SETTINGS: dict[str, Any] = {
    "channel_name": "지식팡팡",
    "channel_handle": "@jisikpangpang",
    "default_voice": "ko-KR-SunHiNeural",
    "default_tts_rate": "+14%",
    "default_style": "knowledge",
    "default_bgm_mood": "upbeat",
    "default_subtitle_theme": "pangpang_yellow",
    "affiliate_disclosure": "이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.",
    "default_affiliate_url": "",
    "pexels_api_key": "",
    "elevenlabs_api_key": "",
    "elevenlabs_voice_id": "",
    "openai_api_key": "",
}


def load_runtime_settings() -> dict[str, Any]:
    merged = dict(DEFAULT_RUNTIME_SETTINGS)
    if SETTINGS_PATH.exists():
        try:
            saved = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
            if isinstance(saved, dict):
                merged.update(saved)
        except Exception:
            pass
    # Overlay env keys if not explicitly overridden in runtime settings
    if not merged.get("pexels_api_key"):
        merged["pexels_api_key"] = os.getenv("PEXELS_API_KEY", "").strip()
    if not merged.get("elevenlabs_api_key"):
        merged["elevenlabs_api_key"] = os.getenv("ELEVENLABS_API_KEY", "").strip()
    if not merged.get("openai_api_key"):
        merged["openai_api_key"] = os.getenv("OPENAI_API_KEY", "").strip()
    return merged


def save_runtime_settings(updates: dict[str, Any]) -> dict[str, Any]:
    current = load_runtime_settings()
    for key, value in updates.items():
        if key in DEFAULT_RUNTIME_SETTINGS and value is not None:
            current[key] = value
    SETTINGS_PATH.write_text(
        json.dumps(current, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return current


def get_gemini_api_key() -> str | None:
    key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if key and key.strip() and not key.strip().startswith("your_"):
        return key.strip()
    return None


def get_tavily_api_key() -> str | None:
    key = os.getenv("TAVILY_API_KEY")
    if key and key.strip() and not key.strip().startswith("your_"):
        return key.strip()
    return None


def find_korean_font_path(bold: bool = True) -> str | None:
    """Locate a crisp Korean font across Windows and Linux containers."""
    candidates = [
        # Windows Korean fonts (prefer Bold Gothic for viral Shorts readability)
        "C:/Windows/Fonts/malgunbd.ttf" if bold else "C:/Windows/Fonts/malgun.ttf",
        "C:/Windows/Fonts/NotoSansKR-VF.ttf",
        "C:/Windows/Fonts/NGULIM.TTF",
        "C:/Windows/Fonts/malgun.ttf",
        # Linux / Cloud Run Docker Noto CJK fonts
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf",
        "/usr/share/fonts/truetype/nanum/NanumBarunGothicBold.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return None


def get_ffmpeg_executable() -> str | None:
    try:
        import imageio_ffmpeg

        exe = imageio_ffmpeg.get_ffmpeg_exe()
        if exe and os.path.exists(exe):
            return exe
    except Exception:
        pass
    import shutil

    return shutil.which("ffmpeg")
