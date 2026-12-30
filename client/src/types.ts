export type StylePreset = 'knowledge' | 'affiliate' | 'trivia' | 'story';
export type MotionEffect = 'zoom_in' | 'zoom_out' | 'pan_left' | 'pan_right' | 'pulse';
export type SfxCue = 'none' | 'pop' | 'ding' | 'whoosh' | 'boom';
export type BgmMood = 'upbeat' | 'curious' | 'warm' | 'tech' | 'none';
export type SubtitleTheme = 'pangpang_yellow' | 'neon_cyan' | 'crimson_impact' | 'clean_white';
export type PrivacyStatus = 'private' | 'unlisted' | 'public';

export interface SceneItem {
  index: number;
  role: string;
  narration: string;
  subtitle: string;
  highlight_words: string[];
  image_prompt: string;
  motion_effect: MotionEffect;
  sfx_cue: SfxCue;
  duration_sec: number;
  image_path?: string | null;
  image_source: string;
  image_url?: string | null;
  audio_path?: string | null;
  audio_url?: string | null;
  audio_duration_sec?: number | null;
}

export interface SeoMetadata {
  title: string;
  alt_titles: string[];
  description: string;
  hashtags: string[];
  tags: string[];
  pinned_comment: string;
  engagement_comment: string;
  thumbnail_hook: string;
  category_id: string;
}

export interface MonetizationConfig {
  enable_affiliate: boolean;
  product_name: string;
  affiliate_url: string;
  disclosure_text: string;
  longform_funnel_cta: string;
}

export interface PolicyCheckItem {
  name: string;
  passed: boolean;
  detail: string;
}

export interface PolicyCheckResult {
  score: number;
  grade: string;
  checks: PolicyCheckItem[];
  tips: string[];
}

export interface ShortsProject {
  id: string;
  topic: string;
  category: string;
  style: StylePreset;
  channel_name: string;
  top_banner_line1: string;
  top_banner_line2: string;
  voice: string;
  tts_rate: string;
  bgm_mood: BgmMood;
  subtitle_theme: SubtitleTheme;
  scenes: SceneItem[];
  seo: SeoMetadata;
  monetization: MonetizationConfig;
  policy_check?: PolicyCheckResult | null;
  status: string;
  progress: number;
  progress_message: string;
  video_url?: string | null;
  thumbnail_url?: string | null;
  srt_url?: string | null;
  total_duration_sec: number;
  youtube_video_id?: string | null;
  youtube_url?: string | null;
  error_message?: string | null;
  created_at: string;
  updated_at: string;
}

export interface TrendIdea {
  topic: string;
  hook_preview: string;
  category: string;
  style: StylePreset;
  viral_score: number;
  estimated_ctr: string;
  monetization_fit: string;
  why_it_works: string;
  suggested_product: string;
  source_url: string;
}

export interface MetaOptions {
  voices: { id: string; name: string; gender: string }[];
  categories: string[];
  styles: { id: StylePreset; label: string; desc: string }[];
  bgm_moods: { id: BgmMood; label: string }[];
  subtitle_themes: { id: SubtitleTheme; label: string; accent: string }[];
}

export interface YouTubeAuthStatus {
  client_secrets_uploaded: boolean;
  token_present: boolean;
  connected: boolean;
  channel_title: string;
  channel_id: string;
  error: string;
}

export interface HealthResponse {
  status: string;
  service: string;
  version: string;
  gemini_configured: boolean;
  tavily_configured: boolean;
  ffmpeg_ready: boolean;
  model: string;
  youtube: YouTubeAuthStatus;
}

export interface ScheduleRule {
  enabled: boolean;
  cron_hour: number;
  cron_minute: number;
  videos_per_run: number;
  category: string;
  style: StylePreset;
  voice: string;
  bgm_mood: BgmMood;
  subtitle_theme: SubtitleTheme;
  use_ai_images: boolean;
  auto_upload_youtube: boolean;
  privacy_status: PrivacyStatus;
  enable_affiliate: boolean;
  affiliate_url: string;
}

export interface AutopilotLog {
  id: number;
  timestamp: string;
  level: string;
  message: string;
  project_id?: string | null;
}

export interface RevenueSimResult {
  monthly_uploads: number;
  monthly_shorts_views: number;
  views_90d: number;
  ypp_shorts_progress_pct: number;
  breakdown: {
    shorts_ad_krw: number;
    affiliate_krw: number;
    longform_ad_krw: number;
  };
  affiliate_funnel: {
    clicks: number;
    orders: number;
  };
  total_monthly_krw: number;
  annual_projection_krw: number;
  recommendation: string;
}
