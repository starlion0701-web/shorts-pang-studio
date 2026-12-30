from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Callable

from PIL import Image, ImageDraw, ImageFont

from config import find_korean_font_path, get_ffmpeg_executable
from media_engine import synthesize_bgm_wav, synthesize_sfx_wav
from models import SceneItem, ShortsProject, SubtitleTheme

VIDEO_W = 1080
VIDEO_H = 1920
FPS = 30

SUBTITLE_THEMES: dict[SubtitleTheme, dict[str, tuple[int, int, int]]] = {
    "pangpang_yellow": {
        "banner_line1": (255, 255, 255),
        "banner_line2": (255, 232, 48),
        "sub_text": (255, 255, 255),
        "sub_highlight": (255, 232, 48),
        "badge_bg": (250, 204, 21),
        "badge_fg": (15, 23, 42),
        "progress": (255, 232, 48),
    },
    "neon_cyan": {
        "banner_line1": (255, 255, 255),
        "banner_line2": (56, 239, 255),
        "sub_text": (255, 255, 255),
        "sub_highlight": (56, 239, 255),
        "badge_bg": (34, 211, 238),
        "badge_fg": (9, 13, 24),
        "progress": (34, 211, 238),
    },
    "crimson_impact": {
        "banner_line1": (255, 255, 255),
        "banner_line2": (255, 92, 118),
        "sub_text": (255, 255, 255),
        "sub_highlight": (255, 210, 63),
        "badge_bg": (244, 63, 94),
        "badge_fg": (255, 255, 255),
        "progress": (244, 63, 94),
    },
    "clean_white": {
        "banner_line1": (248, 250, 252),
        "banner_line2": (163, 230, 53),
        "sub_text": (255, 255, 255),
        "sub_highlight": (163, 230, 53),
        "badge_bg": (248, 250, 252),
        "badge_fg": (15, 23, 42),
        "progress": (163, 230, 53),
    },
}


def _load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    path = find_korean_font_path(bold=bold)
    if not path:
        return ImageFont.load_default()
    font = ImageFont.truetype(path, size)
    # If variable font (NotoSansKR-VF), set heavy/bold weight when supported
    if "VF" in path.upper():
        try:
            font.set_variation_by_axes([800 if bold else 500])
        except Exception:
            pass
    return font


def _fit_text_font(
    draw: ImageDraw.ImageDraw,
    text: str,
    max_width: int,
    start_size: int,
    min_size: int = 36,
) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    size = start_size
    while size >= min_size:
        font = _load_font(size, bold=True)
        bbox = draw.textbbox((0, 0), text, font=font, stroke_width=6)
        if (bbox[2] - bbox[0]) <= max_width:
            return font
        size -= 4
    return _load_font(min_size, bold=True)


def _draw_highlighted_line(
    draw: ImageDraw.ImageDraw,
    line: str,
    y: int,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    highlights: list[str],
    base_color: tuple[int, int, int],
    highlight_color: tuple[int, int, int],
    stroke_width: int = 7,
) -> None:
    # Split line into colored segments while preserving exact character order
    segments: list[tuple[str, bool]] = [(line, False)]
    for hw in [h.strip() for h in highlights if h.strip()]:
        next_segments: list[tuple[str, bool]] = []
        for seg_text, is_hl in segments:
            if is_hl or hw not in seg_text:
                next_segments.append((seg_text, is_hl))
                continue
            parts = seg_text.split(hw)
            for idx, part in enumerate(parts):
                if part:
                    next_segments.append((part, False))
                if idx < len(parts) - 1:
                    next_segments.append((hw, True))
        segments = next_segments

    total_bbox = draw.textbbox((0, 0), line, font=font, stroke_width=stroke_width)
    total_w = total_bbox[2] - total_bbox[0]
    cursor_x = (VIDEO_W - total_w) // 2

    for seg_text, is_hl in segments:
        color = highlight_color if is_hl else base_color
        # Drop shadow for extra crisp Shorts legibility
        draw.text(
            (cursor_x + 3, y + 4),
            seg_text,
            font=font,
            fill=(0, 0, 0, 195),
            stroke_width=stroke_width,
            stroke_fill=(0, 0, 0, 195),
        )
        draw.text(
            (cursor_x, y),
            seg_text,
            font=font,
            fill=(*color, 255),
            stroke_width=stroke_width,
            stroke_fill=(8, 10, 18, 255),
        )
        sb = draw.textbbox((0, 0), seg_text, font=font)
        cursor_x += sb[2] - sb[0]


def _render_scene_overlay_png(
    project: ShortsProject,
    scene: SceneItem,
    total_scenes: int,
    out_path: Path,
) -> Path:
    theme = SUBTITLE_THEMES.get(project.subtitle_theme, SUBTITLE_THEMES["pangpang_yellow"])
    overlay = Image.new("RGBA", (VIDEO_W, VIDEO_H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # 1. Top dark gradient hood for signature 지식팡팡 banner legibility
    top_hood_h = 430
    for y in range(top_hood_h):
        alpha = int(228 * ((1.0 - (y / top_hood_h)) ** 1.35))
        draw.line([(0, y), (VIDEO_W, y)], fill=(8, 10, 18, alpha))

    # 2. Bottom dark gradient hood for crisp subtitles
    bot_hood_h = 540
    for i in range(bot_hood_h):
        y = VIDEO_H - bot_hood_h + i
        alpha = int(235 * ((i / bot_hood_h) ** 1.3))
        draw.line([(0, y), (VIDEO_W, y)], fill=(8, 10, 18, alpha))

    # 3. Channel pill badge at top center
    badge_text = f"⚡ {project.channel_name}"
    badge_font = _load_font(34, bold=True)
    bb = draw.textbbox((0, 0), badge_text, font=badge_font)
    bw = (bb[2] - bb[0]) + 52
    bh = 58
    bx0 = (VIDEO_W - bw) // 2
    by0 = 78
    draw.rounded_rectangle(
        (bx0, by0, bx0 + bw, by0 + bh),
        radius=29,
        fill=(*theme["badge_bg"], 245),
    )
    draw.text(
        (bx0 + 26, by0 + 10),
        badge_text,
        font=badge_font,
        fill=(*theme["badge_fg"], 255),
    )

    # 4. Top 2-line viral hook banner
    line1 = project.top_banner_line1.strip()
    line2 = project.top_banner_line2.strip()
    f1 = _fit_text_font(draw, line1, max_width=940, start_size=74, min_size=44)
    f2 = _fit_text_font(draw, line2, max_width=940, start_size=82, min_size=46)

    if line1:
        b1 = draw.textbbox((0, 0), line1, font=f1, stroke_width=7)
        x1 = (VIDEO_W - (b1[2] - b1[0])) // 2
        draw.text((x1 + 3, 158 + 4), line1, font=f1, fill=(0, 0, 0, 190), stroke_width=7, stroke_fill=(0, 0, 0, 190))
        draw.text((x1, 158), line1, font=f1, fill=(*theme["banner_line1"], 255), stroke_width=7, stroke_fill=(10, 12, 20, 255))

    if line2:
        b2 = draw.textbbox((0, 0), line2, font=f2, stroke_width=8)
        x2 = (VIDEO_W - (b2[2] - b2[0])) // 2
        draw.text((x2 + 3, 252 + 4), line2, font=f2, fill=(0, 0, 0, 190), stroke_width=8, stroke_fill=(0, 0, 0, 190))
        draw.text((x2, 252), line2, font=f2, fill=(*theme["banner_line2"], 255), stroke_width=8, stroke_fill=(10, 12, 20, 255))

    # 5. Bottom highlighted subtitle block (inside YouTube Shorts UI safe area above bottom 280px)
    raw_lines = [ln.strip() for ln in scene.subtitle.splitlines() if ln.strip()]
    if not raw_lines:
        raw_lines = [scene.narration[:22]]
    sub_lines = raw_lines[:2]
    sub_font = _fit_text_font(
        draw,
        max(sub_lines, key=len),
        max_width=900,
        start_size=68,
        min_size=42,
    )

    line_heights = []
    max_line_w = 0
    for ln in sub_lines:
        lb = draw.textbbox((0, 0), ln, font=sub_font, stroke_width=7)
        max_line_w = max(max_line_w, lb[2] - lb[0])
        line_heights.append(lb[3] - lb[1])

    block_h = sum(line_heights) + max(0, len(sub_lines) - 1) * 26
    pad_x, pad_y = 44, 28
    box_w = min(980, max_line_w + pad_x * 2)
    box_h = block_h + pad_y * 2
    box_x0 = (VIDEO_W - box_w) // 2
    box_y0 = 1525 - box_h // 2

    # Translucent dark pill behind subtitle for guaranteed readability
    draw.rounded_rectangle(
        (box_x0, box_y0, box_x0 + box_w, box_y0 + box_h),
        radius=28,
        fill=(10, 12, 22, 168),
        outline=(255, 255, 255, 42),
        width=2,
    )

    cur_y = box_y0 + pad_y - 4
    for idx, ln in enumerate(sub_lines):
        _draw_highlighted_line(
            draw=draw,
            line=ln,
            y=cur_y,
            font=sub_font,
            highlights=scene.highlight_words,
            base_color=theme["sub_text"],
            highlight_color=theme["sub_highlight"],
            stroke_width=7,
        )
        cur_y += line_heights[idx] + 26

    # 6. Segmented scene progress bar at bottom safe edge
    bar_margin = 70
    bar_y = 1710
    bar_gap = 12
    seg_w = (VIDEO_W - bar_margin * 2 - bar_gap * (max(1, total_scenes) - 1)) / max(1, total_scenes)
    for i in range(total_scenes):
        sx0 = int(bar_margin + i * (seg_w + bar_gap))
        sx1 = int(sx0 + seg_w)
        fill_col = (*theme["progress"], 240) if i <= scene.index else (255, 255, 255, 65)
        draw.rounded_rectangle((sx0, bar_y, sx1, bar_y + 10), radius=5, fill=fill_col)

    overlay.save(out_path, format="PNG")
    return out_path


def _generate_thumbnail(project: ShortsProject, project_dir: Path) -> Path:
    theme = SUBTITLE_THEMES.get(project.subtitle_theme, SUBTITLE_THEMES["pangpang_yellow"])
    base_path = Path(project.scenes[0].image_path) if project.scenes and project.scenes[0].image_path else None
    if base_path and base_path.exists():
        canvas = Image.open(base_path).convert("RGBA").resize((VIDEO_W, VIDEO_H))
    else:
        canvas = Image.new("RGBA", (VIDEO_W, VIDEO_H), (15, 23, 42, 255))

    shade = Image.new("RGBA", (VIDEO_W, VIDEO_H), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(shade)
    sdraw.rectangle((0, 0, VIDEO_W, VIDEO_H), fill=(8, 10, 20, 105))
    # Dramatic center ribbon
    sdraw.rounded_rectangle((68, 690, VIDEO_W - 68, 1180), radius=36, fill=(10, 12, 24, 210), outline=(*theme["banner_line2"], 240), width=6)

    hook = project.seo.thumbnail_hook.strip() or project.top_banner_line1
    main_line = project.top_banner_line2.strip() or project.topic[:14]

    f_badge = _load_font(42, bold=True)
    f_hook = _fit_text_font(sdraw, hook, max_width=860, start_size=92, min_size=52)
    f_main = _fit_text_font(sdraw, main_line, max_width=860, start_size=84, min_size=46)

    badge = f"⚡ {project.channel_name}"
    bb = sdraw.textbbox((0, 0), badge, font=f_badge)
    sdraw.text(((VIDEO_W - (bb[2] - bb[0])) // 2, 742), badge, font=f_badge, fill=(*theme["banner_line2"], 255))

    hb = sdraw.textbbox((0, 0), hook, font=f_hook, stroke_width=8)
    sdraw.text(((VIDEO_W - (hb[2] - hb[0])) // 2, 840), hook, font=f_hook, fill=(255, 255, 255, 255), stroke_width=8, stroke_fill=(0, 0, 0, 255))

    mb = sdraw.textbbox((0, 0), main_line, font=f_main, stroke_width=8)
    sdraw.text(((VIDEO_W - (mb[2] - mb[0])) // 2, 995), main_line, font=f_main, fill=(*theme["banner_line2"], 255), stroke_width=8, stroke_fill=(0, 0, 0, 255))

    out_path = project_dir / "thumbnail.png"
    Image.alpha_composite(canvas, shade).convert("RGB").save(out_path, format="PNG")
    return out_path


def _format_srt_ts(seconds: float) -> str:
    ms = int(round((seconds - int(seconds)) * 1000))
    total_s = int(seconds)
    hrs = total_s // 3600
    mins = (total_s % 3600) // 60
    secs = total_s % 60
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"


def _write_srt_file(project: ShortsProject, durations: list[float], out_path: Path) -> Path:
    blocks: list[str] = []
    cursor = 0.0
    for idx, (sc, dur) in enumerate(zip(project.scenes, durations), start=1):
        start_ts = _format_srt_ts(cursor)
        end_ts = _format_srt_ts(cursor + max(0.5, dur - 0.08))
        blocks.append(f"{idx}\n{start_ts} --> {end_ts}\n{sc.subtitle}\n")
        cursor += dur
    out_path.write_text("\n".join(blocks), encoding="utf-8")
    return out_path


def _motion_filter(effect: str, frames: int) -> str:
    f = max(30, frames)
    if effect == "zoom_out":
        return (
            f"scale=1260:2240:flags=fast_bilinear,"
            f"zoompan=z='max(1.0,1.14-0.14*on/{f})':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={f}:s={VIDEO_W}x{VIDEO_H}:fps={FPS}"
        )
    if effect == "pan_left":
        return (
            f"scale=1260:2240:flags=fast_bilinear,"
            f"zoompan=z='1.10':x='(iw-iw/zoom)*(1-on/{f})':y='ih/2-(ih/zoom/2)':d={f}:s={VIDEO_W}x{VIDEO_H}:fps={FPS}"
        )
    if effect == "pan_right":
        return (
            f"scale=1260:2240:flags=fast_bilinear,"
            f"zoompan=z='1.10':x='(iw-iw/zoom)*(on/{f})':y='ih/2-(ih/zoom/2)':d={f}:s={VIDEO_W}x{VIDEO_H}:fps={FPS}"
        )
    if effect == "pulse":
        return (
            f"scale=1260:2240:flags=fast_bilinear,"
            f"zoompan=z='1.05+0.04*sin(on*0.12)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={f}:s={VIDEO_W}x{VIDEO_H}:fps={FPS}"
        )
    # default zoom_in
    return (
        f"scale=1260:2240:flags=fast_bilinear,"
        f"zoompan=z='min(1.14,1.0+0.14*on/{f})':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={f}:s={VIDEO_W}x{VIDEO_H}:fps={FPS}"
    )


def _run_ffmpeg(cmd: list[str]) -> None:
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        err_tail = (proc.stderr or proc.stdout or "")[-800:]
        raise RuntimeError(f"FFmpeg 실행 실패 (code {proc.returncode}): {err_tail}")


def render_shorts_video(
    project: ShortsProject,
    project_dir: Path,
    progress_cb: Callable[[int, str], None] | None = None,
) -> dict[str, object]:
    ffmpeg = get_ffmpeg_executable()
    if not ffmpeg:
        raise RuntimeError("FFmpeg 실행 파일을 찾을 수 없습니다. imageio-ffmpeg 패키지를 확인해 주세요.")

    if not project.scenes:
        raise RuntimeError("렌더링할 씬이 없습니다.")

    segment_paths: list[Path] = []
    durations: list[float] = []
    total_scenes = len(project.scenes)

    for idx, scene in enumerate(project.scenes):
        if progress_cb:
            pct = 55 + int((idx / max(1, total_scenes)) * 30)
            progress_cb(pct, f"씬 {idx + 1}/{total_scenes} 모션·자막·오디오 합성 중...")

        if not scene.image_path or not Path(scene.image_path).exists():
            raise RuntimeError(f"씬 {idx + 1} 이미지 파일이 없습니다.")
        if not scene.audio_path or not Path(scene.audio_path).exists():
            raise RuntimeError(f"씬 {idx + 1} 음성 파일이 없습니다.")

        dur = max(2.0, round((scene.audio_duration_sec or scene.duration_sec) + 0.28, 2))
        durations.append(dur)
        frames = int(round(dur * FPS))

        overlay_png = project_dir / f"overlay_{idx + 1:02d}.png"
        _render_scene_overlay_png(project, scene, total_scenes, overlay_png)

        seg_mp4 = project_dir / f"seg_{idx + 1:02d}.mp4"
        sfx_wav = (
            synthesize_sfx_wav(scene.sfx_cue, project_dir / f"sfx_{idx + 1:02d}.wav")
            if scene.sfx_cue != "none"
            else None
        )

        motion_vf = _motion_filter(scene.motion_effect, frames)
        if sfx_wav and sfx_wav.exists():
            filter_complex = (
                f"[0:v]{motion_vf},format=rgba[bg];"
                f"[1:v]format=rgba[ov];"
                f"[bg][ov]overlay=0:0:shortest=1,format=yuv420p[vout];"
                f"[2:a]apad=whole_dur={dur:.2f},volume=1.18[voice];"
                f"[3:a]volume=0.32[sfx];"
                f"[voice][sfx]amix=inputs=2:duration=first:dropout_transition=0[aout]"
            )
            cmd = [
                ffmpeg,
                "-y",
                "-loop", "1", "-i", str(scene.image_path),
                "-loop", "1", "-i", str(overlay_png),
                "-i", str(scene.audio_path),
                "-i", str(sfx_wav),
                "-filter_complex", filter_complex,
                "-map", "[vout]",
                "-map", "[aout]",
                "-t", f"{dur:.2f}",
                "-r", str(FPS),
                "-c:v", "libx264",
                "-preset", "veryfast",
                "-crf", "23",
                "-threads", "0",
                "-c:a", "aac",
                "-b:a", "192k",
                "-ar", "44100",
                "-ac", "2",
                str(seg_mp4),
            ]
        else:
            filter_complex = (
                f"[0:v]{motion_vf},format=rgba[bg];"
                f"[1:v]format=rgba[ov];"
                f"[bg][ov]overlay=0:0:shortest=1,format=yuv420p[vout];"
                f"[2:a]apad=whole_dur={dur:.2f},volume=1.18[aout]"
            )
            cmd = [
                ffmpeg,
                "-y",
                "-loop", "1", "-i", str(scene.image_path),
                "-loop", "1", "-i", str(overlay_png),
                "-i", str(scene.audio_path),
                "-filter_complex", filter_complex,
                "-map", "[vout]",
                "-map", "[aout]",
                "-t", f"{dur:.2f}",
                "-r", str(FPS),
                "-c:v", "libx264",
                "-preset", "veryfast",
                "-crf", "23",
                "-threads", "0",
                "-c:a", "aac",
                "-b:a", "192k",
                "-ar", "44100",
                "-ac", "2",
                str(seg_mp4),
            ]

        _run_ffmpeg(cmd)
        segment_paths.append(seg_mp4)

    # Concatenate all scenes
    if progress_cb:
        progress_cb(88, "전체 씬 병합 및 저작권 프리 BGM 마스터링 중...")

    concat_list = project_dir / "concat_list.txt"
    concat_lines = [f"file '{p.resolve().as_posix()}'" for p in segment_paths]
    concat_list.write_text("\n".join(concat_lines), encoding="utf-8")

    merged_mp4 = project_dir / "merged_no_bgm.mp4"
    _run_ffmpeg(
        [
            ffmpeg,
            "-y",
            "-f", "concat",
            "-safe", "0",
            "-i", str(concat_list),
            "-c:v", "copy",
            "-c:a", "aac",
            "-b:a", "192k",
            str(merged_mp4),
        ]
    )

    total_duration = round(sum(durations), 2)
    final_mp4 = project_dir / "shorts_final.mp4"
    bgm_wav = synthesize_bgm_wav(project.bgm_mood, total_duration, project_dir / "bgm.wav")

    if bgm_wav and bgm_wav.exists():
        _run_ffmpeg(
            [
                ffmpeg,
                "-y",
                "-i", str(merged_mp4),
                "-i", str(bgm_wav),
                "-filter_complex",
                "[0:a]volume=1.05[vo];[1:a]volume=0.14[bg];[vo][bg]amix=inputs=2:duration=first:dropout_transition=2[aout]",
                "-map", "0:v:0",
                "-map", "[aout]",
                "-c:v", "copy",
                "-c:a", "aac",
                "-b:a", "192k",
                "-movflags", "+faststart",
                str(final_mp4),
            ]
        )
    else:
        _run_ffmpeg(
            [
                ffmpeg,
                "-y",
                "-i", str(merged_mp4),
                "-c", "copy",
                "-movflags", "+faststart",
                str(final_mp4),
            ]
        )

    if progress_cb:
        progress_cb(96, "고클릭률 썸네일 및 SRT 자막 파일 생성 중...")

    srt_path = _write_srt_file(project, durations, project_dir / "subtitles.srt")
    thumb_path = _generate_thumbnail(project, project_dir)

    return {
        "video_path": str(final_mp4),
        "thumbnail_path": str(thumb_path),
        "srt_path": str(srt_path),
        "total_duration_sec": total_duration,
    }
