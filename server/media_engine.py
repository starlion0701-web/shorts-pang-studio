from __future__ import annotations

import asyncio
import io
import math
import random
import struct
import wave
from pathlib import Path
from typing import Any

import httpx
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

from config import (
    IMAGE_MODELS,
    find_korean_font_path,
    get_gemini_api_key,
    load_runtime_settings,
)
from models import BgmMood, SceneItem, SfxCue

AVAILABLE_KOREAN_VOICES: list[dict[str, str]] = [
    {"id": "ko-KR-SunHiNeural", "name": "선희 (밝고 또렷한 쇼츠 여성 — 추천)", "gender": "Female"},
    {"id": "ko-KR-InJoonNeural", "name": "인준 (신뢰감 있는 해설 남성 — 추천)", "gender": "Male"},
    {"id": "ko-KR-HyunsuMultilingualNeural", "name": "현수 (차분하고 지적인 남성)", "gender": "Male"},
    {"id": "ko-KR-BongJinNeural", "name": "봉진 (다큐·스토리텔링 남성)", "gender": "Male"},
    {"id": "ko-KR-GookMinNeural", "name": "국민 (친근한 생활 정보 남성)", "gender": "Male"},
    {"id": "ko-KR-JiMinNeural", "name": "지민 (경쾌한 꿀템 리뷰 여성)", "gender": "Female"},
    {"id": "ko-KR-SeoHyeonNeural", "name": "서현 (부드러운 스토리 여성)", "gender": "Female"},
    {"id": "ko-KR-YuJinNeural", "name": "유진 (에너지 넘치는 쇼츠 여성)", "gender": "Female"},
]

PALETTES = [
    ((18, 24, 52), (46, 28, 92), (255, 214, 51), (56, 189, 248)),
    ((14, 34, 46), (17, 74, 92), (52, 211, 153), (251, 191, 36)),
    ((42, 16, 38), (94, 24, 68), (251, 113, 133), (253, 224, 71)),
    ((22, 28, 40), (54, 48, 98), (129, 140, 248), (45, 212, 191)),
    ((34, 24, 16), (86, 46, 20), (251, 146, 60), (250, 204, 21)),
    ((16, 32, 28), (28, 72, 62), (163, 230, 53), (56, 189, 248)),
]


def _fit_vertical_canvas(img: Image.Image, width: int = 1080, height: int = 1920) -> Image.Image:
    rgb = img.convert("RGB")
    return ImageOps.fit(rgb, (width, height), method=Image.Resampling.LANCZOS)


def _generate_procedural_scene_image(scene: SceneItem, out_path: Path, topic: str) -> Path:
    """High-craft 1080x1920 vertical editorial graphic fallback (zero broken renders)."""
    w, h = 1080, 1920
    c_top, c_bot, accent1, accent2 = PALETTES[scene.index % len(PALETTES)]
    img = Image.new("RGB", (w, h), c_top)
    draw = ImageDraw.Draw(img)

    # Smooth vertical gradient
    for y in range(h):
        t = y / max(1, h - 1)
        r = int(c_top[0] + (c_bot[0] - c_top[0]) * t)
        g = int(c_top[1] + (c_bot[1] - c_top[1]) * t)
        b = int(c_top[2] + (c_bot[2] - c_top[2]) * t)
        draw.line([(0, y), (w, y)], fill=(r, g, b))

    # Glowing bokeh / radial energy orbs
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow)
    rng = random.Random(scene.index * 997 + len(topic))
    cx1, cy1 = int(w * (0.25 + 0.5 * (scene.index % 2))), int(h * 0.42)
    gdraw.ellipse((cx1 - 360, cy1 - 360, cx1 + 360, cy1 + 360), fill=(*accent1, 95))
    cx2, cy2 = int(w * (0.75 - 0.5 * (scene.index % 2))), int(h * 0.62)
    gdraw.ellipse((cx2 - 320, cy2 - 320, cx2 + 320, cy2 + 320), fill=(*accent2, 85))
    for _ in range(14):
        px = rng.randint(60, w - 60)
        py = rng.randint(360, h - 420)
        pr = rng.randint(12, 58)
        col = accent1 if rng.random() > 0.5 else accent2
        gdraw.ellipse((px - pr, py - pr, px + pr, py + pr), fill=(*col, 55))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=52))
    img = Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB")

    # Crisp geometric studio rings & centerpiece editorial card
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)
    # Subtle grid lines
    for gx in range(90, w, 120):
        odraw.line([(gx, 320), (gx, h - 380)], fill=(255, 255, 255, 16), width=1)
    for gy in range(380, h - 380, 120):
        odraw.line([(60, gy), (w - 60, gy)], fill=(255, 255, 255, 16), width=1)

    # Center glowing showcase emblem
    mid_x, mid_y = w // 2, int(h * 0.49)
    odraw.ellipse((mid_x - 270, mid_y - 270, mid_x + 270, mid_y + 270), outline=(*accent1, 145), width=4)
    odraw.ellipse((mid_x - 210, mid_y - 210, mid_x + 210, mid_y + 210), fill=(10, 14, 28, 175), outline=(*accent2, 210), width=5)

    # Scene badge number & role inside centerpiece
    font_path = find_korean_font_path(bold=True)
    big_font = ImageFont.truetype(font_path, 128) if font_path else ImageFont.load_default()
    sub_font = ImageFont.truetype(font_path, 42) if font_path else ImageFont.load_default()
    role_map = {"hook": "핵심 포인트", "body": f"TIP {scene.index:02d}", "twist": "반전 비법", "cta": "구독 & 저장"}
    badge_num = f"{scene.index + 1:02d}"
    role_label = role_map.get(scene.role, f"STEP {scene.index + 1}")

    nb = odraw.textbbox((0, 0), badge_num, font=big_font)
    odraw.text((mid_x - (nb[2] - nb[0]) // 2, mid_y - 105), badge_num, font=big_font, fill=(*accent1, 255))
    rb = odraw.textbbox((0, 0), role_label, font=sub_font)
    odraw.text((mid_x - (rb[2] - rb[0]) // 2, mid_y + 52), role_label, font=sub_font, fill=(248, 250, 252, 245))

    final_img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    final_img.save(out_path, format="PNG")
    return out_path


def _try_gemini_image(prompt: str, out_path: Path) -> bool:
    api_key = get_gemini_api_key()
    if not api_key:
        return False
    enriched = (
        f"Vibrant Korean YouTube Shorts vertical scene visual: {prompt}. "
        "Clean high-contrast modern editorial 3D illustration / crisp studio photography aesthetic, "
        "rich lighting, centered subject in middle 60% safe zone (leave breathing room at top and bottom), "
        "vertical 9:16 portrait aspect ratio, strictly NO text, NO letters, NO numbers, NO watermarks."
    )
    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=api_key)
        for model_name in IMAGE_MODELS:
            try:
                resp = client.models.generate_content(
                    model=model_name,
                    contents=enriched,
                    config=types.GenerateContentConfig(response_modalities=["IMAGE"]),
                )
                candidates = getattr(resp, "candidates", None) or []
                for cand in candidates:
                    parts = getattr(getattr(cand, "content", None), "parts", None) or []
                    for part in parts:
                        inline = getattr(part, "inline_data", None)
                        raw = getattr(inline, "data", None) if inline else None
                        if raw:
                            img = Image.open(io.BytesIO(raw))
                            _fit_vertical_canvas(img).save(out_path, format="PNG")
                            return True
            except Exception as inner_exc:
                print(f"[MEDIA] Gemini image {model_name} failed: {inner_exc}")
                continue
    except Exception as exc:
        print(f"[MEDIA] Gemini image client failed: {exc}")
    return False


def _try_pexels_image(prompt: str, out_path: Path) -> bool:
    settings = load_runtime_settings()
    pexels_key = settings.get("pexels_api_key", "").strip()
    if not pexels_key:
        return False
    try:
        query = " ".join(prompt.replace(",", " ").split()[:6])
        headers = {"Authorization": pexels_key}
        with httpx.Client(timeout=15.0) as client:
            r = client.get(
                "https://api.pexels.com/v1/search",
                params={"query": query, "orientation": "portrait", "per_page": 3},
                headers=headers,
            )
            r.raise_for_status()
            photos = r.json().get("photos", [])
            if not photos:
                return False
            img_url = photos[0]["src"].get("large2x") or photos[0]["src"].get("portrait")
            if not img_url:
                return False
            img_resp = client.get(img_url)
            img_resp.raise_for_status()
            img = Image.open(io.BytesIO(img_resp.content))
            _fit_vertical_canvas(img).save(out_path, format="PNG")
            return True
    except Exception as exc:
        print(f"[MEDIA] Pexels fetch failed: {exc}")
        return False


def generate_scene_image(
    scene: SceneItem,
    project_dir: Path,
    topic: str,
    use_ai_images: bool = True,
    source_preference: str = "auto",
) -> tuple[str, str]:
    out_path = project_dir / f"scene_{scene.index + 1:02d}.png"
    prompt = scene.image_prompt or topic

    if source_preference == "procedural" or not use_ai_images:
        _generate_procedural_scene_image(scene, out_path, topic)
        return str(out_path), "procedural"

    if source_preference == "pexels":
        if _try_pexels_image(prompt, out_path):
            return str(out_path), "pexels"
        _generate_procedural_scene_image(scene, out_path, topic)
        return str(out_path), "procedural"

    # auto or gemini
    if _try_gemini_image(prompt, out_path):
        return str(out_path), "gemini"
    if source_preference == "auto" and _try_pexels_image(prompt, out_path):
        return str(out_path), "pexels"

    _generate_procedural_scene_image(scene, out_path, topic)
    return str(out_path), "procedural"


def save_uploaded_scene_image(raw_bytes: bytes, project_dir: Path, scene_index: int) -> str:
    out_path = project_dir / f"scene_{scene_index + 1:02d}_upload.png"
    img = Image.open(io.BytesIO(raw_bytes))
    _fit_vertical_canvas(img).save(out_path, format="PNG")
    return str(out_path)


def _measure_audio_duration(audio_path: Path, fallback_text: str) -> float:
    try:
        if audio_path.suffix.lower() == ".wav":
            with wave.open(str(audio_path), "rb") as wf:
                frames = wf.getnframes()
                rate = wf.getframerate()
                if rate > 0:
                    return max(1.8, round(frames / float(rate), 2))
        else:
            from mutagen import File as MutagenFile

            mf = MutagenFile(str(audio_path))
            if mf and mf.info and getattr(mf.info, "length", 0) > 0:
                return max(1.8, round(float(mf.info.length), 2))
    except Exception:
        pass
    return max(2.8, round(len(fallback_text.strip()) / 6.2, 2))


def _write_fallback_voice_wav(text: str, out_path: Path) -> float:
    """Offline fallback WAV with clean subtle cadence marker so video render stays testable without network."""
    duration = max(2.8, min(9.0, round(len(text.strip()) / 6.5, 2)))
    sr = 24000
    n_samples = int(sr * duration)
    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        frames = bytearray()
        for i in range(n_samples):
            t = i / sr
            # Very quiet soft chime at start of scene only, then silence
            if t < 0.14:
                env = math.sin(math.pi * (t / 0.14))
                val = int(1600 * env * math.sin(2 * math.pi * 523.25 * t))
            else:
                val = 0
            frames += struct.pack("<h", val)
        wf.writeframes(bytes(frames))
    return duration


def _try_elevenlabs_tts(text: str, out_path: Path, api_key: str, voice_id: str) -> bool:
    if not api_key:
        return False
    vid = voice_id.strip() or "21m00Tcm4TlvDq8ikWAM"
    try:
        with httpx.Client(timeout=30.0) as client:
            r = client.post(
                f"https://api.elevenlabs.io/v1/text-to-speech/{vid}",
                headers={"xi-api-key": api_key, "Content-Type": "application/json"},
                json={"text": text, "model_id": "eleven_multilingual_v2"},
            )
            r.raise_for_status()
            out_path.write_bytes(r.content)
            return True
    except Exception as exc:
        print(f"[MEDIA] ElevenLabs TTS failed: {exc}")
        return False


def _try_openai_tts(text: str, out_path: Path, api_key: str) -> bool:
    if not api_key:
        return False
    try:
        with httpx.Client(timeout=30.0) as client:
            r = client.post(
                "https://api.openai.com/v1/audio/speech",
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={"model": "gpt-4o-mini-tts", "voice": "alloy", "input": text},
            )
            r.raise_for_status()
            out_path.write_bytes(r.content)
            return True
    except Exception as exc:
        print(f"[MEDIA] OpenAI TTS failed: {exc}")
        return False


async def _run_edge_tts(text: str, voice: str, rate: str, out_path: Path) -> None:
    import edge_tts

    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate)
    await communicate.save(str(out_path))


def generate_scene_audio(
    scene: SceneItem,
    project_dir: Path,
    voice: str = "ko-KR-SunHiNeural",
    rate: str = "+14%",
) -> tuple[str, float, str]:
    settings = load_runtime_settings()
    mp3_path = project_dir / f"scene_{scene.index + 1:02d}.mp3"
    text = scene.narration.strip() or scene.subtitle.replace("\n", " ").strip()

    # Optional premium engines when explicitly configured
    if settings.get("elevenlabs_api_key"):
        if _try_elevenlabs_tts(text, mp3_path, settings["elevenlabs_api_key"], settings.get("elevenlabs_voice_id", "")):
            return str(mp3_path), _measure_audio_duration(mp3_path, text), "elevenlabs"

    if settings.get("openai_api_key") and voice == "openai-alloy":
        if _try_openai_tts(text, mp3_path, settings["openai_api_key"]):
            return str(mp3_path), _measure_audio_duration(mp3_path, text), "openai"

    # Primary free high-quality Korean neural TTS (Edge-TTS)
    try:
        asyncio.run(_run_edge_tts(text, voice, rate, mp3_path))
        if mp3_path.exists() and mp3_path.stat().st_size > 200:
            dur = _measure_audio_duration(mp3_path, text)
            return str(mp3_path), dur, "edge-tts"
    except Exception as exc:
        print(f"[MEDIA] Edge-TTS failed (using offline fallback): {exc}")

    wav_path = project_dir / f"scene_{scene.index + 1:02d}.wav"
    dur = _write_fallback_voice_wav(text, wav_path)
    return str(wav_path), dur, "offline-fallback"


def synthesize_bgm_wav(mood: BgmMood, duration_sec: float, out_path: Path) -> Path | None:
    """
    Generates 100% copyright-free procedural background music bed (44.1kHz stereo WAV)
    tailored for viral YouTube Shorts pacing.
    """
    if mood == "none":
        return None

    sr = 22050
    total_dur = max(4.0, duration_sec + 1.0)
    n_samples = int(sr * total_dur)

    # Chord progressions (Hz) by mood
    progressions: dict[str, tuple[float, list[tuple[float, float, float]]]] = {
        "upbeat": (118.0, [(261.63, 329.63, 392.00), (220.00, 261.63, 329.63), (174.61, 220.00, 261.63), (196.00, 246.94, 293.66)]),
        "curious": (108.0, [(220.00, 261.63, 329.63), (196.00, 246.94, 329.63), (174.61, 220.00, 261.63), (164.81, 207.65, 246.94)]),
        "warm": (96.0, [(261.63, 329.63, 392.00), (293.66, 349.23, 440.00), (220.00, 261.63, 329.63), (196.00, 246.94, 349.23)]),
        "tech": (124.0, [(246.94, 293.66, 369.99), (220.00, 261.63, 329.63), (196.00, 246.94, 293.66), (220.00, 277.18, 329.63)]),
    }
    bpm, chords = progressions.get(mood, progressions["upbeat"])
    beat_sec = 60.0 / bpm
    bar_sec = beat_sec * 4.0

    buf = bytearray()
    for i in range(n_samples):
        t = i / sr
        chord = chords[int(t // bar_sec) % len(chords)]
        beat_pos = (t % beat_sec) / beat_sec
        step_idx = int((t % bar_sec) / (beat_sec * 0.5)) % 8

        # Soft warm pad
        pad = (
            math.sin(2 * math.pi * chord[0] * t)
            + 0.7 * math.sin(2 * math.pi * chord[1] * t)
            + 0.5 * math.sin(2 * math.pi * chord[2] * t)
        ) * 0.12

        # Plucky rhythmic marimba arpeggio
        arp_freq = chord[step_idx % 3] * (2.0 if step_idx % 2 == 1 else 1.0)
        arp_t = t % (beat_sec * 0.5)
        arp_env = math.exp(-arp_t * 14.0)
        arp = math.sin(2 * math.pi * arp_freq * t) * arp_env * 0.18

        # Gentle kick pulse on beat 1 & 3
        kick = 0.0
        if int(t // beat_sec) % 2 == 0 and beat_pos < 0.25:
            kick_env = math.exp(-beat_pos * 18.0)
            kick_freq = 110.0 * math.exp(-beat_pos * 12.0) + 42.0
            kick = math.sin(2 * math.pi * kick_freq * beat_pos * beat_sec) * kick_env * 0.22

        # Global fade-in / fade-out
        fade = 1.0
        if t < 0.6:
            fade = t / 0.6
        elif t > total_dur - 1.2:
            fade = max(0.0, (total_dur - t) / 1.2)

        sample = max(-0.95, min(0.95, (pad + arp + kick) * fade))
        val = int(sample * 24000)
        buf += struct.pack("<hh", val, val)

    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(bytes(buf))
    return out_path


def synthesize_sfx_wav(cue: SfxCue, out_path: Path) -> Path | None:
    """Synthesizes clean copyright-free Shorts transition sound effects."""
    if cue == "none":
        return None
    sr = 22050
    dur = 0.28 if cue in ("pop", "ding") else 0.42
    n_samples = int(sr * dur)
    rng = random.Random(42)
    buf = bytearray()
    for i in range(n_samples):
        t = i / sr
        if cue == "pop":
            env = math.exp(-t * 22.0)
            freq = 320.0 + 520.0 * math.exp(-t * 18.0)
            s = math.sin(2 * math.pi * freq * t) * env * 0.65
        elif cue == "ding":
            env = math.exp(-t * 10.0)
            s = (math.sin(2 * math.pi * 1046.5 * t) + 0.45 * math.sin(2 * math.pi * 1567.98 * t)) * env * 0.45
        elif cue == "boom":
            env = math.exp(-t * 7.5)
            freq = 125.0 * math.exp(-t * 5.0) + 38.0
            s = math.sin(2 * math.pi * freq * t) * env * 0.72
        else:  # whoosh
            env = math.sin(math.pi * (t / dur)) ** 1.5
            s = (rng.uniform(-1.0, 1.0) * 0.25 + math.sin(2 * math.pi * (280 + 400 * t) * t) * 0.15) * env * 0.55
        val = int(max(-0.95, min(0.95, s)) * 22000)
        buf += struct.pack("<hh", val, val)

    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(bytes(buf))
    return out_path
