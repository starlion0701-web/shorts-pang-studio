import React, { useEffect, useState } from 'react';
import {
  CheckCircle2,
  Clock,
  Film,
  Loader2,
  Play,
  Rocket,
  ShieldCheck,
  Sparkles,
  Trash2,
  Wand2,
} from 'lucide-react';
import { api } from '../api';
import type { BgmMood, MetaOptions, ShortsProject, StylePreset, SubtitleTheme } from '../types';

interface Props {
  options: MetaOptions;
  projects: ShortsProject[];
  prefillTopic?: { topic: string; category?: string; style?: StylePreset; product?: string } | null;
  onProjectCreated: (project: ShortsProject, openStudio: boolean) => void;
  onSelectProject: (project: ShortsProject) => void;
  onDeleteProject: (id: string) => void;
}

const QUICK_STARTERS = [
  { label: '냉장고 전기세 A4용지 1초 점검법', category: '일상꿀팁', style: 'knowledge' as StylePreset },
  { label: '스마트폰 배터리 수명 2배 늘리는 80% 충전 비밀', category: 'IT스마트폰', style: 'knowledge' as StylePreset },
  { label: '자취생 삶의 질 폭발하는 1만원대 주방 꿀템 TOP 3', category: '생활꿀템', style: 'affiliate' as StylePreset },
  { label: '아침 공복 물보다 먼저 해야 할 10초 건강 습관', category: '건강상식', style: 'knowledge' as StylePreset },
];

export const QuickFactory: React.FC<Props> = ({
  options,
  projects,
  prefillTopic,
  onProjectCreated,
  onSelectProject,
  onDeleteProject,
}) => {
  const [topic, setTopic] = useState('');
  const [category, setCategory] = useState('일상꿀팁');
  const [style, setStyle] = useState<StylePreset>('knowledge');
  const [sceneCount, setSceneCount] = useState(6);
  const [channelName, setChannelName] = useState('지식팡팡');
  const [voice, setVoice] = useState('ko-KR-SunHiNeural');
  const [ttsRate, setTtsRate] = useState('+14%');
  const [bgmMood, setBgmMood] = useState<BgmMood>('upbeat');
  const [subtitleTheme, setSubtitleTheme] = useState<SubtitleTheme>('pangpang_yellow');
  const [useAiImages, setUseAiImages] = useState(true);
  const [enableAffiliate, setEnableAffiliate] = useState(false);
  const [productName, setProductName] = useState('');
  const [affiliateUrl, setAffiliateUrl] = useState('');
  const [longformCta, setLongformCta] = useState('');
  const [loadingMode, setLoadingMode] = useState<'none' | 'script' | 'full'>('none');
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (prefillTopic) {
      setTopic(prefillTopic.topic);
      if (prefillTopic.category) setCategory(prefillTopic.category);
      if (prefillTopic.style) setStyle(prefillTopic.style);
      if (prefillTopic.product) {
        setEnableAffiliate(true);
        setProductName(prefillTopic.product);
      }
    }
  }, [prefillTopic]);

  const handleCreate = async (autoRender: boolean) => {
    if (!topic.trim()) {
      setError('쇼츠 주제를 입력하거나 아래 추천 주제를 클릭해 주세요.');
      return;
    }
    setError(null);
    setLoadingMode(autoRender ? 'full' : 'script');
    try {
      const res = await api.createProject({
        topic: topic.trim(),
        category,
        style,
        scene_count: sceneCount,
        channel_name: channelName.trim() || '지식팡팡',
        voice,
        tts_rate: ttsRate,
        bgm_mood: bgmMood,
        subtitle_theme: subtitleTheme,
        enable_affiliate: enableAffiliate,
        product_name: productName,
        affiliate_url: affiliateUrl,
        longform_funnel_cta: longformCta,
        auto_render: autoRender,
        use_ai_images: useAiImages,
      });
      setTopic('');
      onProjectCreated(res.project, true);
    } catch (e) {
      setError(e instanceof Error ? e.message : '제작 중 오류가 발생했습니다.');
    } finally {
      setLoadingMode('none');
    }
  };

  const statusBadge = (p: ShortsProject) => {
    if (p.status === 'uploaded') {
      return <span className="rounded-full bg-emerald-500/20 px-2.5 py-0.5 text-xs font-bold text-emerald-300">유튜브 업로드됨</span>;
    }
    if (p.status === 'rendered') {
      return <span className="rounded-full bg-yellow-400/20 px-2.5 py-0.5 text-xs font-bold text-yellow-300">MP4 완성</span>;
    }
    if (p.status === 'generating_media' || p.status === 'rendering') {
      return (
        <span className="inline-flex items-center gap-1 rounded-full bg-sky-500/20 px-2.5 py-0.5 text-xs font-bold text-sky-300">
          <Loader2 className="h-3 w-3 animate-spin" /> {p.progress}% 제작중
        </span>
      );
    }
    if (p.status === 'failed') {
      return <span className="rounded-full bg-rose-500/20 px-2.5 py-0.5 text-xs font-bold text-rose-300">오류</span>;
    }
    return <span className="rounded-full bg-slate-700/80 px-2.5 py-0.5 text-xs font-semibold text-slate-300">대본 완료</span>;
  };

  return (
    <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
      {/* Left: One-click Shorts Factory Form */}
      <div className="xl:col-span-7 space-y-5">
        <div className="rounded-2xl border border-slate-800/90 bg-[#0d1220]/90 p-6 shadow-2xl">
          <div className="flex items-center justify-between gap-3 mb-5">
            <div>
              <h2 className="text-xl font-black text-white flex items-center gap-2">
                <Sparkles className="h-5 w-5 text-yellow-400" />
                원클릭 지식팡팡 쇼츠 자동 제작
              </h2>
              <p className="text-xs text-slate-400 mt-1">
                주제만 입력하면 후킹 대본 · AI 이미지 · 한국어 신경망 TTS · 강조 자막 · 저작권 프리 BGM · 1080×1920 MP4 · SEO/고정댓글까지 자동 완성됩니다.
              </p>
            </div>
          </div>

          {/* Topic Input */}
          <div className="space-y-2.5">
            <label className="text-xs font-bold uppercase tracking-wider text-slate-300">
              쇼츠 주제 (키워드 또는 아이디어)
            </label>
            <textarea
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
              rows={2}
              placeholder="예: 냉장고 전기세 30% 줄이는 A4용지 1초 점검법, 자취생 필수 주방 꿀템 TOP 3..."
              className="w-full rounded-xl border border-slate-700/80 bg-slate-950/80 px-4 py-3 text-sm text-white placeholder-slate-500 focus:border-yellow-400 focus:outline-none focus:ring-2 focus:ring-yellow-400/20"
            />
            <div className="flex flex-wrap gap-1.5">
              {QUICK_STARTERS.map((q) => (
                <button
                  key={q.label}
                  type="button"
                  onClick={() => {
                    setTopic(q.label);
                    setCategory(q.category);
                    setStyle(q.style);
                    setEnableAffiliate(q.style === 'affiliate');
                  }}
                  className="rounded-lg border border-slate-800 bg-slate-900/90 px-2.5 py-1 text-[11px] text-slate-300 hover:border-yellow-400/60 hover:text-yellow-300 transition"
                >
                  + {q.label}
                </button>
              ))}
            </div>
          </div>

          {/* Style Presets */}
          <div className="mt-5 space-y-2">
            <label className="text-xs font-bold uppercase tracking-wider text-slate-300">
              콘텐츠 수익화 포맷
            </label>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
              {options.styles.map((st) => (
                <button
                  key={st.id}
                  type="button"
                  onClick={() => {
                    setStyle(st.id);
                    if (st.id === 'affiliate') setEnableAffiliate(true);
                  }}
                  className={`rounded-xl border p-3 text-left transition ${
                    style === st.id
                      ? 'border-yellow-400 bg-yellow-400/10 ring-1 ring-yellow-400/40'
                      : 'border-slate-800 bg-slate-950/50 hover:border-slate-700'
                  }`}
                >
                  <div className="text-sm font-bold text-white">{st.label}</div>
                  <div className="text-[11px] text-slate-400 mt-0.5">{st.desc}</div>
                </button>
              ))}
            </div>
          </div>

          {/* Grid Settings */}
          <div className="mt-5 grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div>
              <label className="block text-[11px] font-semibold text-slate-400 mb-1">카테고리</label>
              <select
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
              >
                {options.categories.map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-[11px] font-semibold text-slate-400 mb-1">상단 채널 배지명</label>
              <input
                value={channelName}
                onChange={(e) => setChannelName(e.target.value)}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
              />
            </div>
            <div>
              <label className="block text-[11px] font-semibold text-slate-400 mb-1">장면(씬) 수 · 길이</label>
              <select
                value={sceneCount}
                onChange={(e) => setSceneCount(Number(e.target.value))}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
              >
                <option value={5}>5씬 (약 25~30초 초고속)</option>
                <option value={6}>6씬 (약 30~40초 황금길이)</option>
                <option value={7}>7씬 (약 40~48초 심화형)</option>
                <option value={8}>8씬 (약 45~55초 꽉찬정보)</option>
              </select>
            </div>
          </div>

          <div className="mt-3 grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div>
              <label className="block text-[11px] font-semibold text-slate-400 mb-1">한국어 AI 성우 (무료)</label>
              <select
                value={voice}
                onChange={(e) => setVoice(e.target.value)}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
              >
                {options.voices.map((v) => (
                  <option key={v.id} value={v.id}>
                    {v.name}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-[11px] font-semibold text-slate-400 mb-1">말하기 템포</label>
              <select
                value={ttsRate}
                onChange={(e) => setTtsRate(e.target.value)}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
              >
                <option value="+0%">보통 속도 (1.0x)</option>
                <option value="+8%">약간 빠르게 (1.08x)</option>
                <option value="+14%">쇼츠 표준 텐션 (1.14x 추천)</option>
                <option value="+22%">초고속 숏폼 (1.22x)</option>
              </select>
            </div>
            <div>
              <label className="block text-[11px] font-semibold text-slate-400 mb-1">저작권 프리 BGM</label>
              <select
                value={bgmMood}
                onChange={(e) => setBgmMood(e.target.value as BgmMood)}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
              >
                {options.bgm_moods.map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.label}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {/* Subtitle Theme & AI Image Switch */}
          <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-800/80 bg-slate-950/60 p-3">
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-[11px] font-bold text-slate-400">자막 테마:</span>
              {options.subtitle_themes.map((th) => (
                <button
                  key={th.id}
                  type="button"
                  onClick={() => setSubtitleTheme(th.id)}
                  className={`flex items-center gap-1.5 rounded-lg px-2.5 py-1 text-[11px] font-semibold border transition ${
                    subtitleTheme === th.id
                      ? 'border-white bg-slate-800 text-white'
                      : 'border-slate-800 bg-slate-900 text-slate-400 hover:text-white'
                  }`}
                >
                  <span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: th.accent }} />
                  {th.label}
                </button>
              ))}
            </div>
            <label className="inline-flex items-center gap-2 text-xs text-slate-300 cursor-pointer">
              <input
                type="checkbox"
                checked={useAiImages}
                onChange={(e) => setUseAiImages(e.target.checked)}
                className="accent-yellow-400 h-4 w-4"
              />
              Gemini AI 씬 이미지 생성
            </label>
          </div>

          {/* Monetization Affiliate Accordion */}
          <div className="mt-4 rounded-xl border border-slate-800 bg-slate-950/60 p-3.5">
            <label className="flex items-center justify-between cursor-pointer">
              <span className="text-xs font-bold text-emerald-300 flex items-center gap-1.5">
                💰 쿠팡파트너스 · 제휴 링크 / 롱폼 퍼널 수익화 자동 삽입
              </span>
              <input
                type="checkbox"
                checked={enableAffiliate}
                onChange={(e) => setEnableAffiliate(e.target.checked)}
                className="accent-emerald-400 h-4 w-4"
              />
            </label>
            {enableAffiliate && (
              <div className="mt-3 grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                <input
                  value={productName}
                  onChange={(e) => setProductName(e.target.value)}
                  placeholder="추천 상품명 (예: 자석 키친타올 홀더)"
                  className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-white"
                />
                <input
                  value={affiliateUrl}
                  onChange={(e) => setAffiliateUrl(e.target.value)}
                  placeholder="제휴 단축 링크 (예: https://link.coupang.com/...)"
                  className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-white"
                />
                <input
                  value={longformCta}
                  onChange={(e) => setLongformCta(e.target.value)}
                  placeholder="연결할 롱폼 영상 URL 또는 전자책 링크 (선택)"
                  className="sm:col-span-2 rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-white"
                />
              </div>
            )}
          </div>

          {error && (
            <div className="mt-4 rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-2.5 text-xs text-rose-200">
              {error}
            </div>
          )}

          {/* Action Buttons */}
          <div className="mt-5 grid grid-cols-1 sm:grid-cols-2 gap-3">
            <button
              type="button"
              disabled={loadingMode !== 'none'}
              onClick={() => handleCreate(false)}
              className="flex items-center justify-center gap-2 rounded-xl border border-slate-700 bg-slate-900 px-4 py-3.5 text-sm font-bold text-slate-100 hover:border-sky-400 hover:bg-slate-800 disabled:opacity-50 transition cursor-pointer"
            >
              {loadingMode === 'script' ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Wand2 className="h-4 w-4 text-sky-400" />
              )}
              대본·SEO 먼저 생성 (씬 편집 후 렌더)
            </button>
            <button
              type="button"
              disabled={loadingMode !== 'none'}
              onClick={() => handleCreate(true)}
              className="flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-yellow-400 via-amber-400 to-orange-400 px-4 py-3.5 text-sm font-black text-slate-950 shadow-lg shadow-yellow-400/20 hover:brightness-110 disabled:opacity-50 transition cursor-pointer"
            >
              {loadingMode === 'full' ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Rocket className="h-4 w-4" />
              )}
              ⚡ 원클릭 풀자동 MP4 제작
            </button>
          </div>
        </div>
      </div>

      {/* Right: Production Library */}
      <div className="xl:col-span-5 space-y-4">
        <div className="rounded-2xl border border-slate-800/90 bg-[#0d1220]/90 p-5 shadow-2xl">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-base font-extrabold text-white flex items-center gap-2">
              <Film className="h-4 w-4 text-yellow-400" />
              제작된 쇼츠 프로젝트 ({projects.length})
            </h3>
            <span className="text-[11px] text-slate-400">클릭하여 씬 편집·다운로드·업로드</span>
          </div>

          {projects.length === 0 ? (
            <div className="rounded-xl border border-dashed border-slate-800 bg-slate-950/50 p-10 text-center">
              <Film className="h-9 w-9 text-slate-600 mx-auto mb-3" />
              <div className="text-sm font-bold text-slate-300">아직 생성된 쇼츠가 없습니다</div>
              <p className="text-xs text-slate-500 mt-1">
                왼쪽에서 주제를 입력하고 <b>원클릭 풀자동 MP4 제작</b>을 누르거나,
                <br />
                <b>트렌드 레이더</b> 탭에서 뜨는 주제를 발굴해 보세요.
              </p>
            </div>
          ) : (
            <div className="space-y-3 max-h-[680px] overflow-y-auto pr-1">
              {projects.map((p) => (
                <div
                  key={p.id}
                  onClick={() => onSelectProject(p)}
                  className="group relative flex gap-3.5 rounded-xl border border-slate-800/90 bg-slate-950/70 p-3 hover:border-yellow-400/60 hover:bg-slate-900/90 transition cursor-pointer"
                >
                  <div className="relative h-24 w-14 shrink-0 overflow-hidden rounded-lg bg-slate-900 border border-slate-800 flex items-center justify-center">
                    {p.thumbnail_url || p.scenes[0]?.image_url ? (
                      <img
                        src={p.thumbnail_url || p.scenes[0]?.image_url || ''}
                        alt={p.topic}
                        className="h-full w-full object-cover"
                      />
                    ) : (
                      <Play className="h-5 w-5 text-slate-600" />
                    )}
                    {p.video_url && (
                      <div className="absolute bottom-1 right-1 rounded bg-black/80 px-1 text-[9px] font-bold text-yellow-300">
                        {p.total_duration_sec.toFixed(0)}s
                      </div>
                    )}
                  </div>

                  <div className="min-w-0 flex-1">
                    <div className="flex items-start justify-between gap-2">
                      <h4 className="text-sm font-bold text-white truncate">{p.topic}</h4>
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          onDeleteProject(p.id);
                        }}
                        className="opacity-60 hover:opacity-100 text-slate-400 hover:text-rose-400 p-1"
                        title="삭제"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                    <div className="text-[11px] text-slate-400 truncate mt-0.5">
                      {p.top_banner_line1} · <span className="text-yellow-300">{p.top_banner_line2}</span>
                    </div>

                    <div className="mt-2 flex flex-wrap items-center gap-2">
                      {statusBadge(p)}
                      {p.policy_check && (
                        <span className="inline-flex items-center gap-1 text-[11px] text-emerald-300">
                          <ShieldCheck className="h-3 w-3" /> 안전 {p.policy_check.score}점
                        </span>
                      )}
                      <span className="inline-flex items-center gap-1 text-[11px] text-slate-500">
                        <Clock className="h-3 w-3" /> {p.scenes.length}씬
                      </span>
                    </div>

                    {(p.status === 'generating_media' || p.status === 'rendering') && (
                      <div className="mt-2">
                        <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-800">
                          <div
                            className="h-full bg-gradient-to-r from-yellow-400 to-sky-400 transition-all duration-300"
                            style={{ width: `${Math.max(8, p.progress)}%` }}
                          />
                        </div>
                        <div className="text-[10px] text-sky-300 mt-1 truncate">{p.progress_message}</div>
                      </div>
                    )}

                    {p.youtube_url && (
                      <div className="mt-1.5 inline-flex items-center gap-1 text-[11px] text-emerald-400">
                        <CheckCircle2 className="h-3 w-3" /> 업로드 완료
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
