from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, Field

StylePreset = Literal["knowledge", "affiliate", "trivia", "story"]
MotionEffect = Literal["zoom_in", "zoom_out", "pan_left", "pan_right", "pulse"]
SfxCue = Literal["none", "pop", "ding", "whoosh", "boom"]
BgmMood = Literal["upbeat", "curious", "warm", "tech", "none"]
SubtitleTheme = Literal["pangpang_yellow", "neon_cyan", "crimson_impact", "clean_white"]
PrivacyStatus = Literal["private", "unlisted", "public"]


class SceneItem(BaseModel):
    index: int = Field(ge=0)
    role: str = "body"  # hook | body | twist | cta
    narration: str
    subtitle: str
    highlight_words: list[str] = Field(default_factory=list)
    image_prompt: str = ""
    motion_effect: MotionEffect = "zoom_in"
    sfx_cue: SfxCue = "pop"
    duration_sec: float = Field(default=4.5, ge=1.5, le=20.0)
    image_path: str | None = None
    image_source: str = "pending"  # pending | gemini | pexels | upload | procedural
    audio_path: str | None = None
    audio_duration_sec: float | None = None


class SeoMetadata(BaseModel):
    title: str
    alt_titles: list[str] = Field(default_factory=list)
    description: str
    hashtags: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    pinned_comment: str = ""
    engagement_comment: str = ""
    thumbnail_hook: str = ""
    category_id: str = "27"  # 27=Education, 26=Howto & Style, 22=People & Blogs


class MonetizationConfig(BaseModel):
    enable_affiliate: bool = False
    product_name: str = ""
    affiliate_url: str = ""
    disclosure_text: str = (
        "이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다."
    )
    longform_funnel_cta: str = ""


class PolicyCheckResult(BaseModel):
    score: int = Field(ge=0, le=100)
    grade: str = "A"
    checks: list[dict[str, Any]] = Field(default_factory=list)
    tips: list[str] = Field(default_factory=list)


class ShortsProject(BaseModel):
    id: str
    topic: str
    category: str = "일상꿀팁"
    style: StylePreset = "knowledge"
    channel_name: str = "지식팡팡"
    top_banner_line1: str
    top_banner_line2: str
    voice: str = "ko-KR-SunHiNeural"
    tts_rate: str = "+14%"
    bgm_mood: BgmMood = "upbeat"
    subtitle_theme: SubtitleTheme = "pangpang_yellow"
    scenes: list[SceneItem] = Field(default_factory=list)
    seo: SeoMetadata
    monetization: MonetizationConfig = Field(default_factory=MonetizationConfig)
    policy_check: PolicyCheckResult | None = None
    status: str = "script_ready"  # script_ready | generating_media | rendering | rendered | uploaded | failed
    progress: int = 0
    progress_message: str = ""
    video_path: str | None = None
    thumbnail_path: str | None = None
    srt_path: str | None = None
    total_duration_sec: float = 0.0
    youtube_video_id: str | None = None
    youtube_url: str | None = None
    error_message: str | None = None
    created_at: str = ""
    updated_at: str = ""


class CreateScriptRequest(BaseModel):
    topic: str = Field(min_length=2, max_length=200)
    category: str = "일상꿀팁"
    style: StylePreset = "knowledge"
    scene_count: int = Field(default=6, ge=4, le=10)
    channel_name: str | None = None
    voice: str | None = None
    tts_rate: str | None = None
    bgm_mood: BgmMood | None = None
    subtitle_theme: SubtitleTheme | None = None
    enable_affiliate: bool = False
    product_name: str = ""
    affiliate_url: str = ""
    longform_funnel_cta: str = ""
    auto_render: bool = False
    use_ai_images: bool = True


class UpdateProjectRequest(BaseModel):
    topic: str | None = None
    category: str | None = None
    style: StylePreset | None = None
    channel_name: str | None = None
    top_banner_line1: str | None = None
    top_banner_line2: str | None = None
    voice: str | None = None
    tts_rate: str | None = None
    bgm_mood: BgmMood | None = None
    subtitle_theme: SubtitleTheme | None = None
    scenes: list[SceneItem] | None = None
    seo: SeoMetadata | None = None
    monetization: MonetizationConfig | None = None


class RenderProjectRequest(BaseModel):
    regenerate_images: bool = False
    regenerate_audio: bool = False
    use_ai_images: bool = True


class RegenerateSceneImageRequest(BaseModel):
    image_prompt: str | None = None
    source_preference: Literal["auto", "gemini", "pexels", "procedural"] = "auto"


class TrendDiscoverRequest(BaseModel):
    category: str = "일상꿀팁"
    keyword: str = ""
    channel_url: str = "https://www.youtube.com/@jisikpangpang"
    count: int = Field(default=8, ge=3, le=15)


class TrendIdea(BaseModel):
    topic: str
    hook_preview: str
    category: str
    style: StylePreset = "knowledge"
    viral_score: int = Field(ge=60, le=99)
    estimated_ctr: str = "8.5%"
    monetization_fit: str = "쇼츠 광고 + 생활꿀템 제휴"
    why_it_works: str = ""
    suggested_product: str = ""
    source_url: str = ""


class BatchCreateRequest(BaseModel):
    topics: list[str] = Field(min_length=1, max_length=15)
    category: str = "일상꿀팁"
    style: StylePreset = "knowledge"
    voice: str = "ko-KR-SunHiNeural"
    tts_rate: str = "+14%"
    bgm_mood: BgmMood = "upbeat"
    subtitle_theme: SubtitleTheme = "pangpang_yellow"
    use_ai_images: bool = True
    enable_affiliate: bool = False
    affiliate_url: str = ""
    auto_upload: bool = False
    privacy_status: PrivacyStatus = "private"


class YouTubeUploadRequest(BaseModel):
    privacy_status: PrivacyStatus = "private"
    publish_at_iso: str | None = None  # e.g. 2026-12-31T09:00:00+09:00
    post_pinned_comment: bool = True
    upload_captions: bool = True
    title_override: str | None = None
    description_override: str | None = None


class ScheduleRule(BaseModel):
    enabled: bool = False
    cron_hour: int = Field(default=9, ge=0, le=23)
    cron_minute: int = Field(default=0, ge=0, le=59)
    videos_per_run: int = Field(default=1, ge=1, le=5)
    category: str = "일상꿀팁"
    style: StylePreset = "knowledge"
    voice: str = "ko-KR-SunHiNeural"
    bgm_mood: BgmMood = "upbeat"
    subtitle_theme: SubtitleTheme = "pangpang_yellow"
    use_ai_images: bool = True
    auto_upload_youtube: bool = False
    privacy_status: PrivacyStatus = "private"
    enable_affiliate: bool = False
    affiliate_url: str = ""


class RevenueSimRequest(BaseModel):
    daily_uploads: int = Field(default=2, ge=1, le=20)
    avg_views_per_short: int = Field(default=35000, ge=500, le=5000000)
    shorts_rpm_krw: float = Field(default=110.0, ge=10.0, le=1000.0)
    affiliate_click_rate_pct: float = Field(default=0.8, ge=0.0, le=15.0)
    affiliate_conversion_pct: float = Field(default=4.5, ge=0.0, le=40.0)
    avg_commission_krw: float = Field(default=1800.0, ge=0.0, le=100000.0)
    longform_monthly_views: int = Field(default=50000, ge=0, le=10000000)
    longform_rpm_krw: float = Field(default=3500.0, ge=500.0, le=30000.0)


class RuntimeSettingsUpdate(BaseModel):
    channel_name: str | None = None
    channel_handle: str | None = None
    default_voice: str | None = None
    default_tts_rate: str | None = None
    default_style: StylePreset | None = None
    default_bgm_mood: BgmMood | None = None
    default_subtitle_theme: SubtitleTheme | None = None
    affiliate_disclosure: str | None = None
    default_affiliate_url: str | None = None
    pexels_api_key: str | None = None
    elevenlabs_api_key: str | None = None
    elevenlabs_voice_id: str | None = None
    openai_api_key: str | None = None
