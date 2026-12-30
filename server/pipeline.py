from __future__ import annotations

from pathlib import Path
from typing import Any

from media_engine import generate_scene_audio, generate_scene_image
from models import (
    BatchCreateRequest,
    CreateScriptRequest,
    ShortsProject,
    YouTubeUploadRequest,
)
from monetization import evaluate_policy_safety
from script_engine import generate_viral_script
from storage import append_autopilot_log, get_project, get_project_dir, save_project
from video_renderer import render_shorts_video
from youtube_uploader import upload_project_to_youtube


def _update_progress(project: ShortsProject, status: str, pct: int, message: str) -> None:
    project.status = status
    project.progress = pct
    project.progress_message = message
    project.error_message = None
    save_project(project)


def produce_project_video(
    project_id: str,
    regenerate_images: bool = False,
    regenerate_audio: bool = False,
    use_ai_images: bool = True,
) -> ShortsProject:
    project = get_project(project_id)
    if not project:
        raise ValueError(f"프로젝트를 찾을 수 없습니다: {project_id}")

    project_dir = get_project_dir(project.id)
    total = max(1, len(project.scenes))

    try:
        _update_progress(project, "generating_media", 25, "AI 씬 이미지 및 한국어 신경망 TTS 생성 중...")

        for idx, scene in enumerate(project.scenes):
            need_img = regenerate_images or not scene.image_path or not Path(scene.image_path).exists()
            if need_img:
                pct = 25 + int((idx / total) * 18)
                _update_progress(project, "generating_media", pct, f"씬 {idx + 1}/{total} 비주얼 생성 중...")
                img_path, img_src = generate_scene_image(
                    scene=scene,
                    project_dir=project_dir,
                    topic=project.topic,
                    use_ai_images=use_ai_images,
                )
                scene.image_path = img_path
                scene.image_source = img_src

            need_audio = regenerate_audio or not scene.audio_path or not Path(scene.audio_path).exists()
            if need_audio:
                pct = 43 + int((idx / total) * 12)
                _update_progress(project, "generating_media", pct, f"씬 {idx + 1}/{total} 한국어 TTS 나레이션 생성 중...")
                audio_path, dur, _ = generate_scene_audio(
                    scene=scene,
                    project_dir=project_dir,
                    voice=project.voice,
                    rate=project.tts_rate,
                )
                scene.audio_path = audio_path
                scene.audio_duration_sec = dur
                scene.duration_sec = dur

        save_project(project)

        def on_render_progress(pct: int, msg: str) -> None:
            _update_progress(project, "rendering", pct, msg)

        render_result = render_shorts_video(project, project_dir, progress_cb=on_render_progress)
        project.video_path = str(render_result["video_path"])
        project.thumbnail_path = str(render_result["thumbnail_path"])
        project.srt_path = str(render_result["srt_path"])
        project.total_duration_sec = float(render_result["total_duration_sec"])
        project.policy_check = evaluate_policy_safety(project)
        _update_progress(project, "rendered", 100, f"1080x1920 쇼츠 MP4 렌더링 완료 ({project.total_duration_sec:.1f}초)")
        return project
    except Exception as exc:
        project.status = "failed"
        project.error_message = str(exc)
        project.progress_message = f"오류 발생: {exc}"
        save_project(project)
        raise


def run_batch_factory(req: BatchCreateRequest) -> dict[str, Any]:
    created_ids: list[str] = []
    append_autopilot_log(f"일괄 생산 시작: 총 {len(req.topics)}개 주제", level="info")
    for raw_topic in req.topics:
        topic = raw_topic.strip()
        if not topic:
            continue
        try:
            script_req = CreateScriptRequest(
                topic=topic,
                category=req.category,
                style=req.style,
                voice=req.voice,
                tts_rate=req.tts_rate,
                bgm_mood=req.bgm_mood,
                subtitle_theme=req.subtitle_theme,
                enable_affiliate=req.enable_affiliate,
                affiliate_url=req.affiliate_url,
                use_ai_images=req.use_ai_images,
            )
            project = generate_viral_script(script_req)
            save_project(project)
            created_ids.append(project.id)
            append_autopilot_log(f"[배치] 대본 완료 → 렌더링 시작: {topic}", project_id=project.id)
            project = produce_project_video(project.id, use_ai_images=req.use_ai_images)
            append_autopilot_log(f"[배치] MP4 렌더링 완료 ({project.total_duration_sec:.1f}초): {topic}", project_id=project.id)

            if req.auto_upload:
                try:
                    up = upload_project_to_youtube(
                        project,
                        YouTubeUploadRequest(privacy_status=req.privacy_status),
                    )
                    project.youtube_video_id = up["video_id"]
                    project.youtube_url = up["youtube_url"]
                    project.status = "uploaded"
                    project.progress_message = f"유튜브 자동 업로드 완료: {up['youtube_url']}"
                    save_project(project)
                    append_autopilot_log(f"[배치] 유튜브 업로드 완료: {up['youtube_url']}", project_id=project.id)
                except Exception as up_exc:
                    append_autopilot_log(f"[배치] 유튜브 업로드 건너뜀 ({up_exc})", level="warn", project_id=project.id)
        except Exception as exc:
            append_autopilot_log(f"[배치] 제작 실패 ({topic}): {exc}", level="error")

    append_autopilot_log(f"일괄 생산 종료: {len(created_ids)}개 처리 완료", level="info")
    return {"ok": True, "project_ids": created_ids}
