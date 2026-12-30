from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from config import YOUTUBE_CLIENT_SECRETS_PATH, YOUTUBE_TOKEN_PATH
from models import ShortsProject, YouTubeUploadRequest

YOUTUBE_SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.force-ssl",
    "https://www.googleapis.com/auth/youtube.readonly",
]

_pending_oauth_states: dict[str, str] = {}


def get_youtube_auth_status() -> dict[str, Any]:
    has_secrets = YOUTUBE_CLIENT_SECRETS_PATH.exists()
    has_token = YOUTUBE_TOKEN_PATH.exists()
    connected = False
    channel_title = ""
    channel_id = ""
    error = ""

    if has_token:
        try:
            creds = _load_valid_credentials()
            if creds and creds.valid:
                connected = True
                from googleapiclient.discovery import build

                yt = build("youtube", "v3", credentials=creds)
                resp = yt.channels().list(part="snippet", mine=True).execute()
                items = resp.get("items", [])
                if items:
                    channel_id = items[0].get("id", "")
                    channel_title = items[0].get("snippet", {}).get("title", "")
        except Exception as exc:
            error = str(exc)

    return {
        "client_secrets_uploaded": has_secrets,
        "token_present": has_token,
        "connected": connected,
        "channel_title": channel_title,
        "channel_id": channel_id,
        "error": error,
    }


def save_client_secrets_json(raw_bytes: bytes) -> dict[str, Any]:
    parsed = json.loads(raw_bytes.decode("utf-8"))
    if "installed" not in parsed and "web" not in parsed:
        raise ValueError("Google Cloud OAuth client_secrets.json 형식이 아닙니다 ('web' 또는 'installed' 키 필요).")
    YOUTUBE_CLIENT_SECRETS_PATH.write_bytes(raw_bytes)
    return {"ok": True, "message": "client_secrets.json 저장 완료. 이제 유튜브 계정을 연결할 수 있습니다."}


def create_oauth_authorization_url(redirect_uri: str) -> dict[str, Any]:
    if not YOUTUBE_CLIENT_SECRETS_PATH.exists():
        raise FileNotFoundError("먼저 Google Cloud Console에서 받은 client_secrets.json 파일을 업로드해 주세요.")
    from google_auth_oauthlib.flow import Flow

    flow = Flow.from_client_secrets_file(
        str(YOUTUBE_CLIENT_SECRETS_PATH),
        scopes=YOUTUBE_SCOPES,
        redirect_uri=redirect_uri,
    )
    auth_url, state = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent",
    )
    _pending_oauth_states[state] = redirect_uri
    return {"ok": True, "auth_url": auth_url, "state": state}


def complete_oauth_callback(state: str, code: str, fallback_redirect_uri: str) -> dict[str, Any]:
    from google_auth_oauthlib.flow import Flow

    redirect_uri = _pending_oauth_states.pop(state, fallback_redirect_uri)
    flow = Flow.from_client_secrets_file(
        str(YOUTUBE_CLIENT_SECRETS_PATH),
        scopes=YOUTUBE_SCOPES,
        state=state,
        redirect_uri=redirect_uri,
    )
    flow.fetch_token(code=code)
    creds = flow.credentials
    YOUTUBE_TOKEN_PATH.write_text(creds.to_json(), encoding="utf-8")
    return {"ok": True, "status": get_youtube_auth_status()}


def disconnect_youtube() -> dict[str, Any]:
    if YOUTUBE_TOKEN_PATH.exists():
        YOUTUBE_TOKEN_PATH.unlink(missing_ok=True)
    return {"ok": True, "message": "유튜브 계정 연결이 해제되었습니다."}


def _load_valid_credentials():
    if not YOUTUBE_TOKEN_PATH.exists():
        return None
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials

    creds = Credentials.from_authorized_user_file(str(YOUTUBE_TOKEN_PATH), YOUTUBE_SCOPES)
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        YOUTUBE_TOKEN_PATH.write_text(creds.to_json(), encoding="utf-8")
    return creds


def upload_project_to_youtube(project: ShortsProject, req: YouTubeUploadRequest) -> dict[str, Any]:
    if not project.video_path or not Path(project.video_path).exists():
        raise FileNotFoundError("업로드할 완성 MP4 영상이 없습니다. 먼저 영상을 렌더링해 주세요.")

    creds = _load_valid_credentials()
    if not creds or not creds.valid:
        raise RuntimeError("유튜브 채널 OAuth 인증이 필요합니다. 설정 탭에서 유튜브 채널을 먼저 연결해 주세요.")

    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    yt = build("youtube", "v3", credentials=creds)

    title = (req.title_override or project.seo.title).strip()[:100]
    description = (req.description_override or project.seo.description).strip()[:4900]
    if "#Shorts" not in title and "#Shorts" not in description:
        description = f"{description}\n\n#Shorts".strip()

    status_body: dict[str, Any] = {
        "privacyStatus": "private" if req.publish_at_iso else req.privacy_status,
        "selfDeclaredMadeForKids": False,
    }
    if req.publish_at_iso:
        status_body["publishAt"] = req.publish_at_iso

    body = {
        "snippet": {
            "title": title,
            "description": description,
            "tags": project.seo.tags[:15],
            "categoryId": project.seo.category_id or "27",
            "defaultLanguage": "ko",
            "defaultAudioLanguage": "ko",
        },
        "status": status_body,
    }

    media = MediaFileUpload(project.video_path, mimetype="video/mp4", resumable=True)
    request = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    response = None
    while response is None:
        _, response = request.next_chunk()

    video_id = response["id"]
    youtube_url = f"https://www.youtube.com/shorts/{video_id}"

    comment_posted = False
    if req.post_pinned_comment and project.seo.pinned_comment.strip():
        try:
            yt.commentThreads().insert(
                part="snippet",
                body={
                    "snippet": {
                        "videoId": video_id,
                        "topLevelComment": {
                            "snippet": {"textOriginal": project.seo.pinned_comment.strip()}
                        },
                    }
                },
            ).execute()
            comment_posted = True
        except Exception as exc:
            print(f"[YOUTUBE] First comment skipped (likely private video or comment disabled): {exc}")

    caption_uploaded = False
    if req.upload_captions and project.srt_path and Path(project.srt_path).exists():
        try:
            cap_media = MediaFileUpload(project.srt_path, mimetype="application/octet-stream")
            yt.captions().insert(
                part="snippet",
                body={
                    "snippet": {
                        "videoId": video_id,
                        "language": "ko",
                        "name": "한국어 (지식팡팡 자동자막)",
                    }
                },
                media_body=cap_media,
            ).execute()
            caption_uploaded = True
        except Exception as exc:
            print(f"[YOUTUBE] Caption upload skipped: {exc}")

    return {
        "ok": True,
        "video_id": video_id,
        "youtube_url": youtube_url,
        "privacy_status": status_body["privacyStatus"],
        "publish_at": req.publish_at_iso,
        "comment_posted": comment_posted,
        "caption_uploaded": caption_uploaded,
    }
