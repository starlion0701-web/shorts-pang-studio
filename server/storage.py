from __future__ import annotations

import json
import shutil
import sqlite3
import zipfile
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any

from config import DB_PATH, PROJECTS_DIR
from models import ScheduleRule, ShortsProject

KST = timezone(timedelta(hours=9))


def now_kst_iso() -> str:
    return datetime.now(KST).isoformat(timespec="seconds")


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS projects (
                id TEXT PRIMARY KEY,
                topic TEXT NOT NULL,
                status TEXT NOT NULL,
                payload TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS kv_store (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS autopilot_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                level TEXT NOT NULL,
                message TEXT NOT NULL,
                project_id TEXT
            )
            """
        )
        conn.commit()


def get_project_dir(project_id: str) -> Path:
    path = PROJECTS_DIR / project_id
    path.mkdir(parents=True, exist_ok=True)
    return path


def save_project(project: ShortsProject) -> ShortsProject:
    now = now_kst_iso()
    if not project.created_at:
        project.created_at = now
    project.updated_at = now
    payload = project.model_dump_json()
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO projects (id, topic, status, payload, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                topic=excluded.topic,
                status=excluded.status,
                payload=excluded.payload,
                updated_at=excluded.updated_at
            """,
            (project.id, project.topic, project.status, payload, project.created_at, project.updated_at),
        )
        conn.commit()
    return project


def get_project(project_id: str) -> ShortsProject | None:
    with _connect() as conn:
        row = conn.execute("SELECT payload FROM projects WHERE id = ?", (project_id,)).fetchone()
    if not row:
        return None
    return ShortsProject.model_validate_json(row["payload"])


def list_projects(limit: int = 100) -> list[ShortsProject]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT payload FROM projects ORDER BY updated_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
    result: list[ShortsProject] = []
    for row in rows:
        try:
            result.append(ShortsProject.model_validate_json(row["payload"]))
        except Exception:
            continue
    return result


def delete_project(project_id: str) -> bool:
    with _connect() as conn:
        cur = conn.execute("DELETE FROM projects WHERE id = ?", (project_id,))
        conn.commit()
        deleted = cur.rowcount > 0
    project_dir = PROJECTS_DIR / project_id
    if project_dir.exists():
        shutil.rmtree(project_dir, ignore_errors=True)
    return deleted


def load_schedule_rule() -> ScheduleRule:
    with _connect() as conn:
        row = conn.execute("SELECT value FROM kv_store WHERE key = 'schedule_rule'").fetchone()
    if not row:
        return ScheduleRule()
    try:
        return ScheduleRule.model_validate_json(row["value"])
    except Exception:
        return ScheduleRule()


def save_schedule_rule(rule: ScheduleRule) -> ScheduleRule:
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO kv_store (key, value, updated_at)
            VALUES ('schedule_rule', ?, ?)
            ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at
            """,
            (rule.model_dump_json(), now_kst_iso()),
        )
        conn.commit()
    return rule


def append_autopilot_log(message: str, level: str = "info", project_id: str | None = None) -> None:
    with _connect() as conn:
        conn.execute(
            "INSERT INTO autopilot_logs (timestamp, level, message, project_id) VALUES (?, ?, ?, ?)",
            (now_kst_iso(), level, message, project_id),
        )
        conn.commit()


def get_autopilot_logs(limit: int = 50) -> list[dict[str, Any]]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT id, timestamp, level, message, project_id FROM autopilot_logs ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


def build_project_zip(project: ShortsProject) -> Path:
    project_dir = get_project_dir(project.id)
    zip_path = project_dir / f"{project.id}_package.zip"
    metadata_txt = _format_metadata_txt(project)
    meta_path = project_dir / "youtube_seo_and_script.txt"
    meta_path.write_text(metadata_txt, encoding="utf-8")

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.write(meta_path, arcname="youtube_seo_and_script.txt")
        if project.video_path and Path(project.video_path).exists():
            zf.write(project.video_path, arcname="shorts_final.mp4")
        if project.thumbnail_path and Path(project.thumbnail_path).exists():
            zf.write(project.thumbnail_path, arcname="thumbnail.png")
        if project.srt_path and Path(project.srt_path).exists():
            zf.write(project.srt_path, arcname="subtitles.srt")
        for sc in project.scenes:
            if sc.image_path and Path(sc.image_path).exists():
                ext = Path(sc.image_path).suffix or ".png"
                zf.write(sc.image_path, arcname=f"scenes/scene_{sc.index + 1:02d}{ext}")
            if sc.audio_path and Path(sc.audio_path).exists():
                ext = Path(sc.audio_path).suffix or ".mp3"
                zf.write(sc.audio_path, arcname=f"audio/scene_{sc.index + 1:02d}{ext}")
    return zip_path


def _format_metadata_txt(project: ShortsProject) -> str:
    lines = [
        f"=== {project.channel_name} 쇼츠 제작 패키지 ===",
        f"주제: {project.topic}",
        f"스타일: {project.style} | 카테고리: {project.category}",
        f"상단 배너: {project.top_banner_line1} / {project.top_banner_line2}",
        "",
        "[추천 제목]",
        f"1) {project.seo.title}",
    ]
    for idx, alt in enumerate(project.seo.alt_titles, start=2):
        lines.append(f"{idx}) {alt}")
    lines += [
        "",
        "[유튜브 설명란]",
        project.seo.description,
        "",
        "[고정 댓글 (수익화/제휴)]",
        project.seo.pinned_comment,
        "",
        "[참여 유도 댓글]",
        project.seo.engagement_comment,
        "",
        "[태그]",
        ", ".join(project.seo.tags),
        "",
        "[씬별 대본]",
    ]
    for sc in project.scenes:
        lines.append(f"Scene {sc.index + 1} ({sc.role}) | 자막: {sc.subtitle}")
        lines.append(f"  나레이션: {sc.narration}")
        lines.append(f"  이미지 프롬프트: {sc.image_prompt}")
    return "\n".join(lines)


init_db()
