from __future__ import annotations

from typing import Any

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from models import CreateScriptRequest, ScheduleRule, TrendDiscoverRequest, YouTubeUploadRequest
from pipeline import produce_project_video
from script_engine import generate_viral_script
from storage import (
    append_autopilot_log,
    list_projects,
    load_schedule_rule,
    save_project,
    save_schedule_rule,
)
from trend_radar import discover_viral_trends
from youtube_uploader import upload_project_to_youtube

JOB_ID = "shorts_pang_daily_autopilot"
_scheduler = BackgroundScheduler(timezone="Asia/Seoul")
_started = False


def run_autopilot_cycle(rule: ScheduleRule | None = None) -> dict[str, Any]:
    active_rule = rule or load_schedule_rule()
    append_autopilot_log(
        f"오토파일럿 실행 시작 (카테고리: {active_rule.category}, 목표: {active_rule.videos_per_run}편)",
        level="info",
    )

    existing_topics = {p.topic.strip().lower() for p in list_projects(limit=200)}
    trend_resp = discover_viral_trends(
        TrendDiscoverRequest(
            category=active_rule.category,
            count=max(6, active_rule.videos_per_run + 4),
        )
    )
    ideas = trend_resp.get("ideas", [])
    fresh_ideas = [i for i in ideas if str(i.get("topic", "")).strip().lower() not in existing_topics]
    selected = (fresh_ideas or ideas)[: active_rule.videos_per_run]

    produced: list[str] = []
    for idea in selected:
        topic = str(idea.get("topic", "")).strip()
        if not topic:
            continue
        try:
            req = CreateScriptRequest(
                topic=topic,
                category=active_rule.category,
                style=active_rule.style,
                voice=active_rule.voice,
                bgm_mood=active_rule.bgm_mood,
                subtitle_theme=active_rule.subtitle_theme,
                enable_affiliate=active_rule.enable_affiliate,
                product_name=str(idea.get("suggested_product", "")),
                affiliate_url=active_rule.affiliate_url,
                use_ai_images=active_rule.use_ai_images,
            )
            project = generate_viral_script(req)
            save_project(project)
            project = produce_project_video(project.id, use_ai_images=active_rule.use_ai_images)
            produced.append(project.id)
            append_autopilot_log(
                f"[오토파일럿] 영상 렌더링 완료 ({project.total_duration_sec:.1f}초): {topic}",
                level="info",
                project_id=project.id,
            )
            if active_rule.auto_upload_youtube:
                try:
                    up = upload_project_to_youtube(
                        project,
                        YouTubeUploadRequest(privacy_status=active_rule.privacy_status),
                    )
                    project.youtube_video_id = up["video_id"]
                    project.youtube_url = up["youtube_url"]
                    project.status = "uploaded"
                    project.progress_message = f"오토파일럿 유튜브 업로드 완료: {up['youtube_url']}"
                    save_project(project)
                    append_autopilot_log(
                        f"[오토파일럿] 유튜브 자동 업로드 완료: {up['youtube_url']}",
                        level="info",
                        project_id=project.id,
                    )
                except Exception as up_exc:
                    append_autopilot_log(
                        f"[오토파일럿] 유튜브 업로드 보류 ({up_exc})",
                        level="warn",
                        project_id=project.id,
                    )
        except Exception as exc:
            append_autopilot_log(f"[오토파일럿] 제작 실패 ({topic}): {exc}", level="error")

    return {"ok": True, "produced_project_ids": produced}


def _apply_schedule(rule: ScheduleRule) -> None:
    if _scheduler.get_job(JOB_ID):
        _scheduler.remove_job(JOB_ID)
    if rule.enabled:
        _scheduler.add_job(
            run_autopilot_cycle,
            trigger=CronTrigger(hour=rule.cron_hour, minute=rule.cron_minute, timezone="Asia/Seoul"),
            id=JOB_ID,
            replace_existing=True,
        )


def start_scheduler() -> None:
    global _started
    if not _started:
        _scheduler.start()
        _started = True
    _apply_schedule(load_schedule_rule())


def update_schedule(rule: ScheduleRule) -> dict[str, Any]:
    saved = save_schedule_rule(rule)
    _apply_schedule(saved)
    status_word = f"활성화 (매일 {saved.cron_hour:02d}:{saved.cron_minute:02d} KST)" if saved.enabled else "일시중지"
    append_autopilot_log(f"스케줄 설정 변경: {status_word}", level="info")
    return get_scheduler_status()


def get_scheduler_status() -> dict[str, Any]:
    rule = load_schedule_rule()
    job = _scheduler.get_job(JOB_ID) if _started else None
    next_run = job.next_run_time.isoformat() if job and job.next_run_time else None
    return {
        "rule": rule.model_dump(),
        "scheduler_running": _started,
        "next_run_at": next_run,
    }
