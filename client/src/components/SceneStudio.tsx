import React, { useEffect, useState } from 'react';
import {
  Archive,
  Download,
  FileText,
  Film,
  Image as ImageIcon,
  Loader2,
  Play,
  RefreshCw,
  Save,
  Smartphone,
  Upload,
} from 'lucide-react';
import { api } from '../api';
import type {
  BgmMood,
  MetaOptions,
  MotionEffect,
  SceneItem,
  SfxCue,
  ShortsProject,
  SubtitleTheme,
} from '../types';

interface Props {
  project: ShortsProject | null;
  options: MetaOptions;
  onProjectUpdated: (p: ShortsProject) => void;
}

const THEME_ACCENTS: Record<SubtitleTheme, string> = {
  pangpang_yellow: '#FFE830',
  neon_cyan: '#38EFFF',
  crimson_impact: '#FF5C76',
  clean_white: '#A3E635',
};

export const SceneStudio: React.FC<Props> = ({ project, options, onProjectUpdated }) => {
  const [draft, setDraft] = useState<ShortsProject | null>(project);
  const [activeSceneIdx, setActiveSceneIdx] = useState(0);
  const [previewMode, setPreviewMode] = useState<'frame' | 'video'>('frame');
  const [saving, setSaving] = useState(false);
  const [rendering, setRendering] = useState(false);
  const [regenIdx, setRegenIdx] = useState<number | null>(null);
  const [useAiImages, setUseAiImages] = useState(true);
  const [toast, setToast] = useState<string | null>(null);

  useEffect(() => {
    setDraft(project);
    if (project?.video_url && previewMode === 'frame' && project.status === 'rendered') {
      // keep user choice unless first loaded with rendered video
    }
  }, [project]);

  if (!draft) {
    return (
      <div className="rounded-2xl border border-dashed border-slate-800 bg-slate-950/50 p-16 text-center">
        <Film className="h-10 w-10 text-slate-600 mx-auto mb-3" />
        <h3 className="text-base font-bold text-slate-300">편집할 프로젝트를 선택하세요</h3>
        <p className="text-xs text-slate-500 mt-1">
          '원클릭 팩토리' 탭에서 쇼츠를 생성하거나 기존 프로젝트를 클릭하면 여기에서 씬별로 세밀하게 수정·렌더링할 수 있습니다.
        </p>
      </div>
    );
  }

  const isBusy = draft.status === 'generating_media' || draft.status === 'rendering';
  const currentScene: SceneItem | undefined = draft.scenes[activeSceneIdx] || draft.scenes[0];
  const accentColor = THEME_ACCENTS[draft.subtitle_theme] || '#FFE830';

  const notify = (msg: string) => {
    setToast(msg);
    setTimeout(() => setToast(null), 3200);
  };

  const updateScene = (idx: number, patch: Partial<SceneItem>) => {
    setDraft((prev) => {
      if (!prev) return prev;
      const nextScenes = prev.scenes.map((s, i) => (i === idx ? { ...s, ...patch } : s));
      return { ...prev, scenes: nextScenes };
    });
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      const res = await api.updateProject(draft.id, {
        channel_name: draft.channel_name,
        top_banner_line1: draft.top_banner_line1,
        top_banner_line2: draft.top_banner_line2,
        voice: draft.voice,
        tts_rate: draft.tts_rate,
        bgm_mood: draft.bgm_mood,
        subtitle_theme: draft.subtitle_theme,
        scenes: draft.scenes,
      });
      setDraft(res.project);
      onProjectUpdated(res.project);
      notify('씬 변경사항이 저장되었습니다.');
    } catch (e) {
      notify(e instanceof Error ? e.message : '저장 실패');
    } finally {
      setSaving(false);
    }
  };

  const handleRender = async (regenAudio: boolean, regenImages: boolean) => {
    setRendering(true);
    try {
      await api.updateProject(draft.id, {
        channel_name: draft.channel_name,
        top_banner_line1: draft.top_banner_line1,
        top_banner_line2: draft.top_banner_line2,
        voice: draft.voice,
        tts_rate: draft.tts_rate,
        bgm_mood: draft.bgm_mood,
        subtitle_theme: draft.subtitle_theme,
        scenes: draft.scenes,
      });
      const res = await api.renderProject(draft.id, {
        regenerate_images: regenImages,
        regenerate_audio: regenAudio,
        use_ai_images: useAiImages,
      });
      setDraft(res.project);
      onProjectUpdated(res.project);
      notify('1080×1920 쇼츠 MP4 렌더링을 시작했습니다!');
    } catch (e) {
      notify(e instanceof Error ? e.message : '렌더링 시작 실패');
    } finally {
      setRendering(false);
    }
  };

  const handleRegenSceneImage = async (idx: number, source: 'auto' | 'gemini' | 'pexels' | 'procedural') => {
    setRegenIdx(idx);
    try {
      const sc = draft.scenes[idx];
      const res = await api.regenerateSceneImage(draft.id, idx, {
        image_prompt: sc.image_prompt,
        source_preference: source,
      });
      setDraft(res.project);
      onProjectUpdated(res.project);
      notify(`씬 ${idx + 1} 이미지를 재생성했습니다.`);
    } catch (e) {
      notify(e instanceof Error ? e.message : '이미지 재생성 실패');
    } finally {
      setRegenIdx(null);
    }
  };

  const handleUploadImage = async (idx: number, file: File) => {
    setRegenIdx(idx);
    try {
      const res = await api.uploadSceneImage(draft.id, idx, file);
      setDraft(res.project);
      onProjectUpdated(res.project);
      notify(`씬 ${idx + 1}에 내 이미지를 적용했습니다.`);
    } catch (e) {
      notify(e instanceof Error ? e.message : '이미지 업로드 실패');
    } finally {
      setRegenIdx(null);
    }
  };

  const renderHighlightedPreview = (text: string, highlights: string[]) => {
    let parts: { txt: string; hl: boolean }[] = [{ txt: text, hl: false }];
    for (const hw of highlights.filter((h) => h.trim())) {
      const next: { txt: string; hl: boolean }[] = [];
      for (const p of parts) {
        if (p.hl || !p.txt.includes(hw)) {
          next.push(p);
          continue;
        }
        const split = p.txt.split(hw);
        split.forEach((piece, i) => {
          if (piece) next.push({ txt: piece, hl: false });
          if (i < split.length - 1) next.push({ txt: hw, hl: true });
        });
      }
      parts = next;
    }
    return parts.map((p, idx) => (
      <span key={idx} style={{ color: p.hl ? accentColor : '#FFFFFF' }}>
        {p.txt}
      </span>
    ));
  };

  return (
    <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
      {/* Left: Global Banner & Scene Cards */}
      <div className="xl:col-span-7 space-y-4">
        {toast && (
          <div className="rounded-xl border border-yellow-400/40 bg-yellow-400/15 px-4 py-2.5 text-xs font-bold text-yellow-200">
            {toast}
          </div>
        )}

        {/* Top Banner & Global Style Editor */}
        <div className="rounded-2xl border border-slate-800 bg-[#0d1220]/90 p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-lg font-black text-white">🎬 {draft.topic}</h2>
              <p className="text-[11px] text-slate-400">
                상단 고정 배너, 성우, BGM, 씬별 자막과 이미지를 원하는 대로 수정하고 다시 렌더링할 수 있습니다.
              </p>
            </div>
            <button
              type="button"
              onClick={handleSave}
              disabled={saving}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700 bg-slate-900 px-3.5 py-2 text-xs font-bold text-white hover:border-yellow-400 transition cursor-pointer"
            >
              {saving ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Save className="h-3.5 w-3.5 text-yellow-400" />}
              변경사항 저장
            </button>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
            <div>
              <label className="block text-[11px] text-slate-400 mb-1">상단 채널 배지</label>
              <input
                value={draft.channel_name}
                onChange={(e) => setDraft({ ...draft, channel_name: e.target.value })}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
              />
            </div>
            <div>
              <label className="block text-[11px] text-slate-400 mb-1">상단 배너 1줄 (흰색)</label>
              <input
                value={draft.top_banner_line1}
                onChange={(e) => setDraft({ ...draft, top_banner_line1: e.target.value })}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
              />
            </div>
            <div>
              <label className="block text-[11px] text-slate-400 mb-1">상단 배너 2줄 (강조색)</label>
              <input
                value={draft.top_banner_line2}
                onChange={(e) => setDraft({ ...draft, top_banner_line2: e.target.value })}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-yellow-300 font-bold"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-4 gap-2.5">
            <div>
              <label className="block text-[11px] text-slate-400 mb-1">음성(TTS)</label>
              <select
                value={draft.voice}
                onChange={(e) => setDraft({ ...draft, voice: e.target.value })}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-xs text-white"
              >
                {options.voices.map((v) => (
                  <option key={v.id} value={v.id}>
                    {v.name}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-[11px] text-slate-400 mb-1">속도</label>
              <select
                value={draft.tts_rate}
                onChange={(e) => setDraft({ ...draft, tts_rate: e.target.value })}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-xs text-white"
              >
                <option value="+0%">1.0x</option>
                <option value="+8%">1.08x</option>
                <option value="+14%">1.14x</option>
                <option value="+22%">1.22x</option>
              </select>
            </div>
            <div>
              <label className="block text-[11px] text-slate-400 mb-1">BGM</label>
              <select
                value={draft.bgm_mood}
                onChange={(e) => setDraft({ ...draft, bgm_mood: e.target.value as BgmMood })}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-xs text-white"
              >
                {options.bgm_moods.map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.label}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-[11px] text-slate-400 mb-1">자막 테마</label>
              <select
                value={draft.subtitle_theme}
                onChange={(e) => setDraft({ ...draft, subtitle_theme: e.target.value as SubtitleTheme })}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-xs text-white"
              >
                {options.subtitle_themes.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.label}
                  </option>
                ))}
              </select>
            </div>
          </div>
        </div>

        {/* Scene List Editor */}
        <div className="space-y-3">
          {draft.scenes.map((sc, idx) => (
            <div
              key={idx}
              onClick={() => setActiveSceneIdx(idx)}
              className={`rounded-2xl border p-4 transition cursor-pointer ${
                activeSceneIdx === idx
                  ? 'border-yellow-400 bg-[#10182b] shadow-lg shadow-yellow-400/5'
                  : 'border-slate-800 bg-[#0d1220]/80 hover:border-slate-700'
              }`}
            >
              <div className="flex items-center justify-between gap-2 mb-3">
                <div className="flex items-center gap-2">
                  <span className="rounded-lg bg-yellow-400/20 px-2 py-0.5 text-xs font-black text-yellow-300">
                    씬 {idx + 1}
                  </span>
                  <span className="text-[11px] uppercase tracking-wider text-slate-400 font-bold">{sc.role}</span>
                  {sc.audio_duration_sec && (
                    <span className="text-[11px] text-sky-300">{sc.audio_duration_sec.toFixed(1)}초</span>
                  )}
                  <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] text-slate-400">
                    이미지: {sc.image_source}
                  </span>
                </div>

                <div className="flex items-center gap-1.5">
                  <button
                    type="button"
                    disabled={regenIdx === idx}
                    onClick={(e) => {
                      e.stopPropagation();
                      handleRegenSceneImage(idx, 'auto');
                    }}
                    className="inline-flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1 text-[11px] font-semibold text-slate-200 hover:border-yellow-400 cursor-pointer"
                  >
                    {regenIdx === idx ? (
                      <Loader2 className="h-3 w-3 animate-spin" />
                    ) : (
                      <RefreshCw className="h-3 w-3 text-yellow-400" />
                    )}
                    AI 이미지 생성
                  </button>
                  <label
                    onClick={(e) => e.stopPropagation()}
                    className="inline-flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1 text-[11px] font-semibold text-sky-300 hover:border-sky-400 cursor-pointer"
                  >
                    <Upload className="h-3 w-3" /> 내 사진
                    <input
                      type="file"
                      accept="image/*"
                      className="hidden"
                      onChange={(e) => {
                        const f = e.target.files?.[0];
                        if (f) handleUploadImage(idx, f);
                      }}
                    />
                  </label>
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-12 gap-3">
                {/* Scene Thumb */}
                <div className="sm:col-span-3">
                  <div className="aspect-[9/16] w-full overflow-hidden rounded-xl border border-slate-800 bg-slate-950 flex items-center justify-center">
                    {sc.image_url ? (
                      <img
                        src={`${sc.image_url}?t=${encodeURIComponent(draft.updated_at)}`}
                        alt={`scene-${idx + 1}`}
                        className="h-full w-full object-cover"
                      />
                    ) : (
                      <div className="text-center p-2">
                        <ImageIcon className="h-6 w-6 text-slate-600 mx-auto" />
                        <div className="text-[10px] text-slate-500 mt-1">렌더링 시 생성</div>
                      </div>
                    )}
                  </div>
                </div>

                {/* Scene Fields */}
                <div className="sm:col-span-9 space-y-2.5">
                  <div>
                    <label className="block text-[11px] text-slate-400 mb-1">TTS 나레이션 대사</label>
                    <textarea
                      rows={2}
                      value={sc.narration}
                      onChange={(e) => updateScene(idx, { narration: e.target.value })}
                      className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-white"
                    />
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                    <div>
                      <label className="block text-[11px] text-slate-400 mb-1">화면 하단 자막 (줄바꿈 2줄 권장)</label>
                      <textarea
                        rows={2}
                        value={sc.subtitle}
                        onChange={(e) => updateScene(idx, { subtitle: e.target.value })}
                        className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-yellow-200 font-semibold"
                      />
                    </div>
                    <div>
                      <label className="block text-[11px] text-slate-400 mb-1">강조 단어 (쉼표 구분)</label>
                      <input
                        value={sc.highlight_words.join(', ')}
                        onChange={(e) =>
                          updateScene(idx, {
                            highlight_words: e.target.value
                              .split(',')
                              .map((w) => w.trim())
                              .filter(Boolean),
                          })
                        }
                        className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-white"
                      />
                      <div className="grid grid-cols-2 gap-1.5 mt-1.5">
                        <select
                          value={sc.motion_effect}
                          onChange={(e) => updateScene(idx, { motion_effect: e.target.value as MotionEffect })}
                          className="rounded-lg border border-slate-700 bg-slate-950 px-2 py-1 text-[11px] text-slate-200"
                        >
                          <option value="zoom_in">줌 인</option>
                          <option value="zoom_out">줌 아웃</option>
                          <option value="pan_left">좌측 팬</option>
                          <option value="pan_right">우측 팬</option>
                          <option value="pulse">펄스</option>
                        </select>
                        <select
                          value={sc.sfx_cue}
                          onChange={(e) => updateScene(idx, { sfx_cue: e.target.value as SfxCue })}
                          className="rounded-lg border border-slate-700 bg-slate-950 px-2 py-1 text-[11px] text-slate-200"
                        >
                          <option value="pop">효과음: 팝</option>
                          <option value="ding">효과음: 딩</option>
                          <option value="whoosh">효과음: 우쉬</option>
                          <option value="boom">효과음: 붐</option>
                          <option value="none">효과음 없음</option>
                        </select>
                      </div>
                    </div>
                  </div>
                  <div>
                    <label className="block text-[11px] text-slate-400 mb-1">AI 이미지 프롬프트 (영문)</label>
                    <input
                      value={sc.image_prompt}
                      onChange={(e) => updateScene(idx, { image_prompt: e.target.value })}
                      className="w-full rounded-lg border border-slate-800 bg-slate-950 px-3 py-1.5 text-[11px] text-slate-300"
                    />
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Right: Sticky 9:16 Live Preview & MP4 Player + Render Controls */}
      <div className="xl:col-span-5">
        <div className="sticky top-6 rounded-2xl border border-slate-800 bg-[#0d1220]/95 p-5 shadow-2xl space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex rounded-xl bg-slate-950 p-1 border border-slate-800">
              <button
                type="button"
                onClick={() => setPreviewMode('frame')}
                className={`flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-bold transition cursor-pointer ${
                  previewMode === 'frame' ? 'bg-yellow-400 text-slate-950' : 'text-slate-400 hover:text-white'
                }`}
              >
                <Smartphone className="h-3.5 w-3.5" /> 9:16 프레임 프리뷰
              </button>
              <button
                type="button"
                onClick={() => setPreviewMode('video')}
                className={`flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-bold transition cursor-pointer ${
                  previewMode === 'video' ? 'bg-yellow-400 text-slate-950' : 'text-slate-400 hover:text-white'
                }`}
              >
                <Play className="h-3.5 w-3.5" /> 완성 MP4 재생
              </button>
            </div>
            {draft.total_duration_sec > 0 && (
              <span className="text-xs font-bold text-emerald-300">{draft.total_duration_sec.toFixed(1)}초</span>
            )}
          </div>

          {/* 9:16 Phone Viewport */}
          <div className="mx-auto w-full max-w-[315px] aspect-[9/16] relative overflow-hidden rounded-[28px] border-4 border-slate-800 bg-slate-950 shadow-2xl">
            {previewMode === 'video' && draft.video_url ? (
              <video
                key={`${draft.video_url}-${draft.updated_at}`}
                src={`${draft.video_url}?t=${encodeURIComponent(draft.updated_at)}`}
                controls
                playsInline
                className="h-full w-full object-cover"
              />
            ) : (
              <div className="relative h-full w-full select-none">
                {currentScene?.image_url ? (
                  <img
                    src={`${currentScene.image_url}?t=${encodeURIComponent(draft.updated_at)}`}
                    alt="preview"
                    className="h-full w-full object-cover"
                  />
                ) : (
                  <div className="h-full w-full bg-gradient-to-b from-indigo-950 via-slate-900 to-slate-950 flex items-center justify-center">
                    <span className="text-xs text-slate-500">렌더링 시 AI 비주얼 자동 생성</span>
                  </div>
                )}

                {/* Top gradient + 지식팡팡 Banner */}
                <div className="absolute inset-x-0 top-0 h-44 bg-gradient-to-b from-black/85 via-black/55 to-transparent pt-5 px-4 text-center">
                  <span
                    className="inline-block rounded-full px-3 py-0.5 text-[11px] font-black text-slate-950"
                    style={{ backgroundColor: accentColor }}
                  >
                    ⚡ {draft.channel_name}
                  </span>
                  <div className="mt-2 text-lg font-black text-white leading-tight shorts-text-stroke">
                    {draft.top_banner_line1}
                  </div>
                  <div
                    className="text-xl font-black leading-tight shorts-text-stroke"
                    style={{ color: accentColor }}
                  >
                    {draft.top_banner_line2}
                  </div>
                </div>

                {/* Bottom Subtitle Pill & Progress Bar */}
                <div className="absolute inset-x-0 bottom-0 h-48 bg-gradient-to-t from-black/90 via-black/55 to-transparent flex flex-col justify-end pb-6 px-4">
                  {currentScene && (
                    <div className="mx-auto rounded-2xl bg-black/65 border border-white/10 px-4 py-2.5 text-center backdrop-blur-sm">
                      {currentScene.subtitle.split('\n').map((ln, idx) => (
                        <div key={idx} className="text-base font-black leading-snug shorts-text-stroke">
                          {renderHighlightedPreview(ln, currentScene.highlight_words)}
                        </div>
                      ))}
                    </div>
                  )}
                  <div className="mt-4 flex gap-1">
                    {draft.scenes.map((_, i) => (
                      <div
                        key={i}
                        className="h-1 flex-1 rounded-full"
                        style={{
                          backgroundColor: i <= activeSceneIdx ? accentColor : 'rgba(255,255,255,0.2)',
                        }}
                      />
                    ))}
                  </div>
                </div>
              </div>
            )}
          </div>

          {/* Progress Status */}
          {isBusy && (
            <div className="rounded-xl border border-sky-500/30 bg-sky-500/10 p-3">
              <div className="flex items-center justify-between text-xs font-bold text-sky-300 mb-1.5">
                <span className="flex items-center gap-1.5">
                  <Loader2 className="h-3.5 w-3.5 animate-spin" /> {draft.progress_message}
                </span>
                <span>{draft.progress}%</span>
              </div>
              <div className="h-2 w-full overflow-hidden rounded-full bg-slate-900">
                <div
                  className="h-full bg-gradient-to-r from-yellow-400 to-sky-400 transition-all duration-300"
                  style={{ width: `${Math.max(8, draft.progress)}%` }}
                />
              </div>
            </div>
          )}

          {draft.error_message && (
            <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-200">
              오류: {draft.error_message}
            </div>
          )}

          {/* Render Controls */}
          <div className="space-y-2">
            <label className="flex items-center gap-2 text-xs text-slate-300 cursor-pointer">
              <input
                type="checkbox"
                checked={useAiImages}
                onChange={(e) => setUseAiImages(e.target.checked)}
                className="accent-yellow-400"
              />
              누락된 씬은 Gemini AI 이미지 생성 (끄면 초고속 그래픽 카드 사용)
            </label>
            <button
              type="button"
              disabled={rendering || isBusy}
              onClick={() => handleRender(true, false)}
              className="w-full flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-yellow-400 via-amber-400 to-orange-400 px-4 py-3 text-sm font-black text-slate-950 hover:brightness-110 disabled:opacity-50 transition cursor-pointer"
            >
              {rendering || isBusy ? <Loader2 className="h-4 w-4 animate-spin" /> : <Film className="h-4 w-4" />}
              🎬 1080×1920 쇼츠 MP4 렌더링
            </button>
          </div>

          {/* Download Pack */}
          {draft.video_url && (
            <div className="grid grid-cols-2 gap-2 pt-2 border-t border-slate-800">
              <a
                href={draft.video_url}
                download={`${draft.id}_shorts.mp4`}
                className="flex items-center justify-center gap-1.5 rounded-xl bg-emerald-500/20 border border-emerald-500/40 px-3 py-2 text-xs font-bold text-emerald-300 hover:bg-emerald-500/30 transition"
              >
                <Download className="h-3.5 w-3.5" /> MP4 다운로드
              </a>
              <a
                href={`/api/projects/${draft.id}/download-zip`}
                className="flex items-center justify-center gap-1.5 rounded-xl bg-sky-500/20 border border-sky-500/40 px-3 py-2 text-xs font-bold text-sky-300 hover:bg-sky-500/30 transition"
              >
                <Archive className="h-3.5 w-3.5" /> 전체 ZIP 패키지
              </a>
              {draft.thumbnail_url && (
                <a
                  href={draft.thumbnail_url}
                  download={`${draft.id}_thumbnail.png`}
                  className="flex items-center justify-center gap-1.5 rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-xs font-semibold text-slate-200 hover:border-slate-500"
                >
                  <ImageIcon className="h-3.5 w-3.5" /> 썸네일 PNG
                </a>
              )}
              {draft.srt_url && (
                <a
                  href={draft.srt_url}
                  download={`${draft.id}_subtitles.srt`}
                  className="flex items-center justify-center gap-1.5 rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-xs font-semibold text-slate-200 hover:border-slate-500"
                >
                  <FileText className="h-3.5 w-3.5" /> SRT 자막
                </a>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
