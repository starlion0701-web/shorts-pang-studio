from __future__ import annotations

import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import BackgroundTasks, FastAPI, File, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from config import (
    PROJECTS_DIR,
    SERVER_DIR,
    TEXT_MODELS,
    get_ffmpeg_executable,
    get_gemini_api_key,
    get_tavily_api_key,
    load_runtime_settings,
    save_runtime_settings,
)
from media_engine import (
    AVAILABLE_KOREAN_VOICES,
    generate_scene_image,
    save_uploaded_scene_image,
)
from models import (
    BatchCreateRequest,
    CreateScriptRequest,
    RegenerateSceneImageRequest,
    RenderProjectRequest,
    RevenueSimRequest,
    RuntimeSettingsUpdate,
    ScheduleRule,
    TrendDiscoverRequest,
    UpdateProjectRequest,
    YouTubeUploadRequest,
)
from monetization import evaluate_policy_safety, simulate_monthly_revenue
from pipeline import produce_project_video, run_batch_factory
from scheduler_service import (
    get_scheduler_status,
    run_autopilot_cycle,
    start_scheduler,
    update_schedule,
)
from script_engine import generate_viral_script
from storage import (
    build_project_zip,
    delete_project,
    get_autopilot_logs,
    get_project,
    get_project_dir,
    list_projects,
    save_project,
)
from trend_radar import discover_viral_trends
from youtube_uploader import (
    complete_oauth_callback,
    create_oauth_authorization_url,
    disconnect_youtube,
    get_youtube_auth_status,
    save_client_secrets_json,
    upload_project_to_youtube,
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    start_scheduler()
    yield


app = FastAPI(
    title="지식팡팡 쇼츠 팩토리 (ShortsPang AI Studio)",
    version="1.0.0",
    description="유튜브 쇼츠 수익화 올인원 자동화 프로그램 — 트렌드 발굴, 대본·SEO·제휴, AI 비주얼, 한국어 TTS, 1080x1920 MP4 렌더링, 유튜브 자동 업로드 & 스케줄러",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5177",
        "http://127.0.0.1:5177",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:8018",
        "http://127.0.0.1:8018",
        "http://localhost:8080",
        "http://127.0.0.1:8080",
        "https://script.google.com",
        "https://script.googleusercontent.com",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _attach_media_urls(project_dict: dict[str, Any]) -> dict[str, Any]:
    pid = project_dict["id"]
    if project_dict.get("video_path") and Path(project_dict["video_path"]).exists():
        project_dict["video_url"] = f"/api/media/{pid}/{Path(project_dict['video_path']).name}"
    else:
        project_dict["video_url"] = None

    if project_dict.get("thumbnail_path") and Path(project_dict["thumbnail_path"]).exists():
        project_dict["thumbnail_url"] = f"/api/media/{pid}/{Path(project_dict['thumbnail_path']).name}"
    else:
        project_dict["thumbnail_url"] = None

    if project_dict.get("srt_path") and Path(project_dict["srt_path"]).exists():
        project_dict["srt_url"] = f"/api/media/{pid}/{Path(project_dict['srt_path']).name}"
    else:
        project_dict["srt_url"] = None

    for sc in project_dict.get("scenes", []):
        if sc.get("image_path") and Path(sc["image_path"]).exists():
            sc["image_url"] = f"/api/media/{pid}/{Path(sc['image_path']).name}"
        else:
            sc["image_url"] = None
        if sc.get("audio_path") and Path(sc["audio_path"]).exists():
            sc["audio_url"] = f"/api/media/{pid}/{Path(sc['audio_path']).name}"
        else:
            sc["audio_url"] = None
    return project_dict


@app.get("/health")
def health_check() -> dict[str, Any]:
    gemini_ready = bool(get_gemini_api_key())
    tavily_ready = bool(get_tavily_api_key())
    ffmpeg_path = get_ffmpeg_executable()
    return {
        "status": "ok",
        "service": "shorts-pang-studio",
        "version": "1.0.0",
        "gemini_configured": gemini_ready,
        "tavily_configured": tavily_ready,
        "ffmpeg_ready": bool(ffmpeg_path),
        "model": TEXT_MODELS[0] if gemini_ready and TEXT_MODELS else "fallback-blueprint",
        "youtube": get_youtube_auth_status(),
    }


@app.get("/api/meta/options")
def get_meta_options() -> dict[str, Any]:
    return {
        "voices": AVAILABLE_KOREAN_VOICES,
        "categories": ["일상꿀팁", "생활꿀템", "건강상식", "심리과학", "재테크절약", "IT스마트폰", "요리살림"],
        "styles": [
            {"id": "knowledge", "label": "지식팡팡 생활꿀팁형", "desc": "초반 2초 반전 훅 + 3~4단계 즉각 실천 팁"},
            {"id": "affiliate", "label": "생활꿀템·제휴(쿠팡)형", "desc": "불편함 공감 → 꿀템 해결 → 고정댓글 제휴 전환"},
            {"id": "trivia", "label": "심리·과학·역사 팩트형", "desc": "99%가 모르는 흥미 팩트 + 댓글 유도 결말"},
            {"id": "story", "label": "사연·재테크 스토리형", "desc": "몰입형 실생활 상황 → 교훈/절약 노하우"},
        ],
        "bgm_moods": [
            {"id": "upbeat", "label": "경쾌한 지식팡팡 팝 (추천)"},
            {"id": "curious", "label": "호기심 미스터리 비트"},
            {"id": "warm", "label": "따뜻한 일상 로파이"},
            {"id": "tech", "label": "트렌디 테크 펄스"},
            {"id": "none", "label": "BGM 없음 (음성만)"},
        ],
        "subtitle_themes": [
            {"id": "pangpang_yellow", "label": "지식팡팡 옐로우 (추천)", "accent": "#FFE830"},
            {"id": "neon_cyan", "label": "네온 시안 테크", "accent": "#38EFFF"},
            {"id": "crimson_impact", "label": "크림슨 임팩트 레드", "accent": "#FF5C76"},
            {"id": "clean_white", "label": "클린 라임 화이트", "accent": "#A3E635"},
        ],
    }


@app.get("/api/settings")
def get_settings() -> dict[str, Any]:
    s = load_runtime_settings()
    masked = dict(s)
    for secret_key in ("pexels_api_key", "elevenlabs_api_key", "openai_api_key"):
        val = str(masked.get(secret_key, ""))
        masked[f"{secret_key}_configured"] = bool(val)
        masked[secret_key] = f"{val[:4]}...{val[-4:]}" if len(val) > 10 else ("***" if val else "")
    return {
        "settings": masked,
        "engines": {
            "gemini": bool(get_gemini_api_key()),
            "tavily": bool(get_tavily_api_key()),
            "edge_tts": True,
            "ffmpeg": bool(get_ffmpeg_executable()),
            "youtube": get_youtube_auth_status(),
        },
    }


@app.put("/api/settings")
def update_settings(req: RuntimeSettingsUpdate) -> dict[str, Any]:
    updates = {k: v for k, v in req.model_dump().items() if v is not None}
    # Prevent masked value overwrite
    for secret_key in ("pexels_api_key", "elevenlabs_api_key", "openai_api_key"):
        if secret_key in updates and ("..." in str(updates[secret_key]) or updates[secret_key] == "***"):
            updates.pop(secret_key, None)
    save_runtime_settings(updates)
    return get_settings()


@app.post("/api/trends/discover")
def api_discover_trends(req: TrendDiscoverRequest) -> dict[str, Any]:
    return discover_viral_trends(req)


@app.get("/api/projects")
def api_list_projects() -> dict[str, Any]:
    items = [_attach_media_urls(p.model_dump()) for p in list_projects()]
    return {"projects": items}


@app.get("/api/projects/{project_id}")
def api_get_project(project_id: str) -> dict[str, Any]:
    project = get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="프로젝트를 찾을 수 없습니다.")
    return {"project": _attach_media_urls(project.model_dump())}


@app.post("/api/projects/create")
def api_create_project(req: CreateScriptRequest, background_tasks: BackgroundTasks) -> dict[str, Any]:
    project = generate_viral_script(req)
    save_project(project)
    if req.auto_render:
        project.status = "generating_media"
        project.progress = 22
        project.progress_message = "자동 렌더링 대기열에 등록되었습니다..."
        save_project(project)
        background_tasks.add_task(produce_project_video, project.id, False, False, req.use_ai_images)
    return {"ok": True, "project": _attach_media_urls(project.model_dump())}


@app.put("/api/projects/{project_id}")
def api_update_project(project_id: str, req: UpdateProjectRequest) -> dict[str, Any]:
    project = get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="프로젝트를 찾을 수 없습니다.")
    patch = req.model_dump(exclude_none=True)
    updated_data = project.model_dump()
    updated_data.update(patch)
    updated = project.model_validate(updated_data)
    updated.policy_check = evaluate_policy_safety(updated)
    save_project(updated)
    return {"ok": True, "project": _attach_media_urls(updated.model_dump())}


@app.delete("/api/projects/{project_id}")
def api_delete_project(project_id: str) -> dict[str, Any]:
    ok = delete_project(project_id)
    if not ok:
        raise HTTPException(status_code=404, detail="삭제할 프로젝트를 찾을 수 없습니다.")
    return {"ok": True, "deleted_id": project_id}


@app.post("/api/projects/{project_id}/render")
def api_render_project(
    project_id: str,
    req: RenderProjectRequest,
    background_tasks: BackgroundTasks,
) -> dict[str, Any]:
    project = get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="프로젝트를 찾을 수 없습니다.")
    project.status = "generating_media"
    project.progress = 22
    project.progress_message = "이미지·음성·MP4 렌더링 작업을 시작했습니다..."
    project.error_message = None
    save_project(project)
    background_tasks.add_task(
        produce_project_video,
        project_id,
        req.regenerate_images,
        req.regenerate_audio,
        req.use_ai_images,
    )
    return {"ok": True, "project": _attach_media_urls(project.model_dump())}


@app.post("/api/projects/{project_id}/scenes/{scene_index}/regenerate-image")
def api_regenerate_scene_image(
    project_id: str,
    scene_index: int,
    req: RegenerateSceneImageRequest,
) -> dict[str, Any]:
    project = get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="프로젝트를 찾을 수 없습니다.")
    if scene_index < 0 or scene_index >= len(project.scenes):
        raise HTTPException(status_code=400, detail="유효하지 않은 씬 인덱스입니다.")

    scene = project.scenes[scene_index]
    if req.image_prompt is not None:
        scene.image_prompt = req.image_prompt.strip()
    img_path, src = generate_scene_image(
        scene=scene,
        project_dir=get_project_dir(project.id),
        topic=project.topic,
        use_ai_images=(req.source_preference != "procedural"),
        source_preference=req.source_preference,
    )
    scene.image_path = img_path
    scene.image_source = src
    save_project(project)
    return {"ok": True, "project": _attach_media_urls(project.model_dump())}


@app.post("/api/projects/{project_id}/scenes/{scene_index}/upload-image")
async def api_upload_scene_image(
    project_id: str,
    scene_index: int,
    file: UploadFile = File(...),
) -> dict[str, Any]:
    project = get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="프로젝트를 찾을 수 없습니다.")
    if scene_index < 0 or scene_index >= len(project.scenes):
        raise HTTPException(status_code=400, detail="유효하지 않은 씬 인덱스입니다.")

    raw = await file.read()
    img_path = save_uploaded_scene_image(raw, get_project_dir(project.id), scene_index)
    project.scenes[scene_index].image_path = img_path
    project.scenes[scene_index].image_source = "upload"
    save_project(project)
    return {"ok": True, "project": _attach_media_urls(project.model_dump())}


@app.get("/api/projects/{project_id}/download-zip")
def api_download_zip(project_id: str):
    project = get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="프로젝트를 찾을 수 없습니다.")
    zip_path = build_project_zip(project)
    return FileResponse(
        path=str(zip_path),
        media_type="application/zip",
        filename=f"{project.id}_shorts_package.zip",
    )


@app.get("/api/media/{project_id}/{filename}")
def api_serve_media(project_id: str, filename: str):
    safe_name = Path(filename).name
    target = (PROJECTS_DIR / project_id / safe_name).resolve()
    if not str(target).startswith(str(PROJECTS_DIR.resolve())) or not target.exists():
        raise HTTPException(status_code=404, detail="미디어 파일을 찾을 수 없습니다.")
    return FileResponse(path=str(target))


@app.post("/api/batch/create")
def api_batch_create(req: BatchCreateRequest, background_tasks: BackgroundTasks) -> dict[str, Any]:
    background_tasks.add_task(run_batch_factory, req)
    return {
        "ok": True,
        "queued_count": len(req.topics),
        "message": f"{len(req.topics)}개 쇼츠 일괄 자동 제작이 백그라운드에서 시작되었습니다.",
    }


@app.get("/api/scheduler")
def api_get_scheduler() -> dict[str, Any]:
    return {
        "scheduler": get_scheduler_status(),
        "logs": get_autopilot_logs(limit=40),
    }


@app.put("/api/scheduler")
def api_update_scheduler(rule: ScheduleRule) -> dict[str, Any]:
    return {
        "ok": True,
        "scheduler": update_schedule(rule),
        "logs": get_autopilot_logs(limit=40),
    }


@app.post("/api/scheduler/run-now")
def api_run_scheduler_now(background_tasks: BackgroundTasks) -> dict[str, Any]:
    background_tasks.add_task(run_autopilot_cycle)
    return {"ok": True, "message": "오토파일럿 1회 즉시 실행을 시작했습니다. 로그와 프로젝트 목록을 확인하세요."}


@app.post("/api/monetization/simulate")
def api_simulate_revenue(req: RevenueSimRequest) -> dict[str, Any]:
    return simulate_monthly_revenue(req)


@app.get("/api/youtube/status")
def api_youtube_status() -> dict[str, Any]:
    return get_youtube_auth_status()


@app.post("/api/youtube/client-secrets")
async def api_upload_client_secrets(file: UploadFile = File(...)) -> dict[str, Any]:
    try:
        raw = await file.read()
        return save_client_secrets_json(raw)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/youtube/auth-url")
def api_youtube_auth_url(request: Request) -> dict[str, Any]:
    base = str(request.base_url).rstrip("/")
    redirect_uri = f"{base}/api/youtube/callback"
    try:
        return create_oauth_authorization_url(redirect_uri)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/youtube/callback", response_class=HTMLResponse)
def api_youtube_callback(
    request: Request,
    state: str = Query(...),
    code: str = Query(...),
):
    base = str(request.base_url).rstrip("/")
    fallback_redirect = f"{base}/api/youtube/callback"
    try:
        result = complete_oauth_callback(state=state, code=code, fallback_redirect_uri=fallback_redirect)
        ch = result.get("status", {}).get("channel_title", "YouTube 채널")
        return HTMLResponse(
            f"""
            <html><body style="background:#090d16;color:#f8fafc;font-family:sans-serif;display:flex;align-items:center;justify-content:center;height:100vh;margin:0;">
              <div style="text-align:center;padding:36px;border:1px solid #334155;border-radius:16px;background:#111827;">
                <h2 style="color:#facc15;">✅ 유튜브 채널 연동 완료!</h2>
                <p>연결된 채널: <b>{ch}</b></p>
                <p style="color:#94a3b8;font-size:14px;">이 창을 닫고 지식팡팡 쇼츠 팩토리로 돌아가세요.</p>
              </div>
            </body></html>
            """
        )
    except Exception as exc:
        return HTMLResponse(f"<h3>YouTube OAuth 오류: {exc}</h3>", status_code=400)


@app.post("/api/youtube/disconnect")
def api_youtube_disconnect() -> dict[str, Any]:
    return disconnect_youtube()


@app.post("/api/projects/{project_id}/upload-youtube")
def api_upload_youtube(project_id: str, req: YouTubeUploadRequest) -> dict[str, Any]:
    project = get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="프로젝트를 찾을 수 없습니다.")
    try:
        res = upload_project_to_youtube(project, req)
        project.youtube_video_id = res["video_id"]
        project.youtube_url = res["youtube_url"]
        project.status = "uploaded"
        project.progress_message = f"유튜브 업로드 완료 ({res['privacy_status']}): {res['youtube_url']}"
        save_project(project)
        return {"ok": True, "upload": res, "project": _attach_media_urls(project.model_dump())}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


# Serve built React SPA when present (Docker / production / unified local run)
STATIC_CANDIDATES = [
    SERVER_DIR / "static",
    SERVER_DIR.parent / "client" / "dist",
]
for static_dir in STATIC_CANDIDATES:
    if static_dir.exists() and (static_dir / "index.html").exists():
        assets_dir = static_dir / "assets"
        if assets_dir.exists():
            app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

        @app.get("/{full_path:path}")
        def serve_spa(full_path: str, _dir: Path = static_dir):
            if full_path.startswith("api/") or full_path == "health":
                raise HTTPException(status_code=404, detail="Not found")
            candidate = (_dir / full_path).resolve()
            if full_path and str(candidate).startswith(str(_dir.resolve())) and candidate.is_file():
                return FileResponse(str(candidate))
            return FileResponse(str(_dir / "index.html"))

        break


if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", "8018"))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=False)
