import type {
  AutopilotLog,
  BgmMood,
  HealthResponse,
  MetaOptions,
  PrivacyStatus,
  RevenueSimResult,
  ScheduleRule,
  ShortsProject,
  StylePreset,
  SubtitleTheme,
  TrendIdea,
  YouTubeAuthStatus,
} from './types';

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init);
  if (!res.ok) {
    let msg = `요청 실패 (${res.status})`;
    try {
      const data = await res.json();
      msg = data.detail || data.message || msg;
    } catch {
      // ignore
    }
    throw new Error(msg);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => request<HealthResponse>('/health'),
  metaOptions: () => request<MetaOptions>('/api/meta/options'),

  listProjects: () => request<{ projects: ShortsProject[] }>('/api/projects'),
  getProject: (id: string) => request<{ project: ShortsProject }>(`/api/projects/${id}`),

  createProject: (payload: {
    topic: string;
    category: string;
    style: StylePreset;
    scene_count: number;
    channel_name?: string;
    voice?: string;
    tts_rate?: string;
    bgm_mood?: BgmMood;
    subtitle_theme?: SubtitleTheme;
    enable_affiliate: boolean;
    product_name: string;
    affiliate_url: string;
    longform_funnel_cta: string;
    auto_render: boolean;
    use_ai_images: boolean;
  }) =>
    request<{ ok: boolean; project: ShortsProject }>('/api/projects/create', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  updateProject: (id: string, payload: Partial<ShortsProject>) =>
    request<{ ok: boolean; project: ShortsProject }>(`/api/projects/${id}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  deleteProject: (id: string) =>
    request<{ ok: boolean; deleted_id: string }>(`/api/projects/${id}`, { method: 'DELETE' }),

  renderProject: (
    id: string,
    payload: { regenerate_images: boolean; regenerate_audio: boolean; use_ai_images: boolean }
  ) =>
    request<{ ok: boolean; project: ShortsProject }>(`/api/projects/${id}/render`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  regenerateSceneImage: (
    projectId: string,
    sceneIndex: number,
    payload: { image_prompt?: string; source_preference: 'auto' | 'gemini' | 'pexels' | 'procedural' }
  ) =>
    request<{ ok: boolean; project: ShortsProject }>(
      `/api/projects/${projectId}/scenes/${sceneIndex}/regenerate-image`,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      }
    ),

  uploadSceneImage: (projectId: string, sceneIndex: number, file: File) => {
    const fd = new FormData();
    fd.append('file', file);
    return request<{ ok: boolean; project: ShortsProject }>(
      `/api/projects/${projectId}/scenes/${sceneIndex}/upload-image`,
      {
        method: 'POST',
        body: fd,
      }
    );
  },

  discoverTrends: (payload: {
    category: string;
    keyword: string;
    channel_url: string;
    count: number;
  }) =>
    request<{
      ok: boolean;
      source: string;
      model: string;
      benchmark_channel: string;
      ideas: TrendIdea[];
    }>('/api/trends/discover', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  batchCreate: (payload: {
    topics: string[];
    category: string;
    style: StylePreset;
    voice: string;
    tts_rate: string;
    bgm_mood: BgmMood;
    subtitle_theme: SubtitleTheme;
    use_ai_images: boolean;
    enable_affiliate: boolean;
    affiliate_url: string;
    auto_upload: boolean;
    privacy_status: PrivacyStatus;
  }) =>
    request<{ ok: boolean; queued_count: number; message: string }>('/api/batch/create', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  getScheduler: () =>
    request<{
      scheduler: { rule: ScheduleRule; scheduler_running: boolean; next_run_at: string | null };
      logs: AutopilotLog[];
    }>('/api/scheduler'),

  updateScheduler: (rule: ScheduleRule) =>
    request<{
      ok: boolean;
      scheduler: { rule: ScheduleRule; scheduler_running: boolean; next_run_at: string | null };
      logs: AutopilotLog[];
    }>('/api/scheduler', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(rule),
    }),

  runSchedulerNow: () =>
    request<{ ok: boolean; message: string }>('/api/scheduler/run-now', { method: 'POST' }),

  simulateRevenue: (payload: {
    daily_uploads: number;
    avg_views_per_short: number;
    shorts_rpm_krw: number;
    affiliate_click_rate_pct: number;
    affiliate_conversion_pct: number;
    avg_commission_krw: number;
    longform_monthly_views: number;
    longform_rpm_krw: number;
  }) =>
    request<RevenueSimResult>('/api/monetization/simulate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  getSettings: () =>
    request<{
      settings: Record<string, string | boolean>;
      engines: {
        gemini: boolean;
        tavily: boolean;
        edge_tts: boolean;
        ffmpeg: boolean;
        youtube: YouTubeAuthStatus;
      };
    }>('/api/settings'),

  updateSettings: (payload: Record<string, string>) =>
    request<{ settings: Record<string, string | boolean> }>('/api/settings', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  uploadClientSecrets: (file: File) => {
    const fd = new FormData();
    fd.append('file', file);
    return request<{ ok: boolean; message: string }>('/api/youtube/client-secrets', {
      method: 'POST',
      body: fd,
    });
  },

  youtubeAuthUrl: () => request<{ ok: boolean; auth_url: string }>('/api/youtube/auth-url'),
  youtubeDisconnect: () => request<{ ok: boolean; message: string }>('/api/youtube/disconnect', { method: 'POST' }),

  uploadToYoutube: (
    projectId: string,
    payload: {
      privacy_status: PrivacyStatus;
      publish_at_iso: string | null;
      post_pinned_comment: boolean;
      upload_captions: boolean;
      title_override?: string;
      description_override?: string;
    }
  ) =>
    request<{
      ok: boolean;
      upload: { video_id: string; youtube_url: string; privacy_status: string; comment_posted: boolean };
      project: ShortsProject;
    }>(`/api/projects/${projectId}/upload-youtube`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
};
