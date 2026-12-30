import React, { useCallback, useEffect, useState } from 'react';
import {
  Clock,
  DollarSign,
  Film,
  Flame,
  Rocket,
  Settings,
  Zap,
} from 'lucide-react';
import { api } from './api';
import { AutopilotQueue } from './components/AutopilotQueue';
import { MonetizationHub } from './components/MonetizationHub';
import { QuickFactory } from './components/QuickFactory';
import { SceneStudio } from './components/SceneStudio';
import { SettingsPanel } from './components/SettingsPanel';
import { TrendRadar } from './components/TrendRadar';
import type { HealthResponse, MetaOptions, ShortsProject, StylePreset, TrendIdea } from './types';

type TabKey = 'factory' | 'trends' | 'studio' | 'monetize' | 'autopilot' | 'settings';

const DEFAULT_OPTIONS: MetaOptions = {
  voices: [
    { id: 'ko-KR-SunHiNeural', name: '선희 (밝고 또렷한 쇼츠 여성 — 추천)', gender: 'Female' },
    { id: 'ko-KR-InJoonNeural', name: '인준 (신뢰감 있는 해설 남성 — 추천)', gender: 'Male' },
  ],
  categories: ['일상꿀팁', '생활꿀템', '건강상식', '심리과학', '재테크절약', 'IT스마트폰', '요리살림'],
  styles: [
    { id: 'knowledge', label: '지식팡팡 생활꿀팁형', desc: '초반 2초 반전 훅 + 3~4단계 즉각 실천 팁' },
    { id: 'affiliate', label: '생활꿀템·제휴(쿠팡)형', desc: '불편함 공감 → 꿀템 해결 → 고정댓글 제휴 전환' },
    { id: 'trivia', label: '심리·과학·역사 팩트형', desc: '99%가 모르는 흥미 팩트 + 댓글 유도 결말' },
    { id: 'story', label: '사연·재테크 스토리형', desc: '몰입형 실생활 상황 → 교훈/절약 노하우' },
  ],
  bgm_moods: [
    { id: 'upbeat', label: '경쾌한 지식팡팡 팝 (추천)' },
    { id: 'curious', label: '호기심 미스터리 비트' },
    { id: 'warm', label: '따뜻한 일상 로파이' },
    { id: 'tech', label: '트렌디 테크 펄스' },
    { id: 'none', label: 'BGM 없음' },
  ],
  subtitle_themes: [
    { id: 'pangpang_yellow', label: '지식팡팡 옐로우', accent: '#FFE830' },
    { id: 'neon_cyan', label: '네온 시안', accent: '#38EFFF' },
    { id: 'crimson_impact', label: '크림슨 레드', accent: '#FF5C76' },
    { id: 'clean_white', label: '클린 라임', accent: '#A3E635' },
  ],
};

export default function App() {
  const [tab, setTab] = useState<TabKey>('factory');
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [options, setOptions] = useState<MetaOptions>(DEFAULT_OPTIONS);
  const [projects, setProjects] = useState<ShortsProject[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [prefill, setPrefill] = useState<{
    topic: string;
    category?: string;
    style?: StylePreset;
    product?: string;
  } | null>(null);
  const [batchInbox, setBatchInbox] = useState<string[]>([]);

  const selectedProject = projects.find((p) => p.id === selectedId) || projects[0] || null;

  const refreshProjects = useCallback(async () => {
    try {
      const res = await api.listProjects();
      setProjects(res.projects);
    } catch {
      // ignore
    }
  }, []);

  const refreshHealth = useCallback(async () => {
    try {
      const [h, opts] = await Promise.all([api.health(), api.metaOptions()]);
      setHealth(h);
      setOptions(opts);
    } catch {
      setHealth(null);
    }
  }, []);

  useEffect(() => {
    refreshHealth();
    refreshProjects();
  }, [refreshHealth, refreshProjects]);

  // Poll automatically whenever any project is actively generating/rendering
  useEffect(() => {
    const hasBusy = projects.some((p) => p.status === 'generating_media' || p.status === 'rendering');
    if (!hasBusy) return;
    const t = setInterval(refreshProjects, 2000);
    return () => clearInterval(t);
  }, [projects, refreshProjects]);

  const handleProjectCreated = (project: ShortsProject, openStudio: boolean) => {
    setProjects((prev) => [project, ...prev.filter((p) => p.id !== project.id)]);
    setSelectedId(project.id);
    if (openStudio) setTab('studio');
  };

  const handleProjectUpdated = (updated: ShortsProject) => {
    setProjects((prev) => prev.map((p) => (p.id === updated.id ? updated : p)));
    setSelectedId(updated.id);
  };

  const handleDeleteProject = async (id: string) => {
    await api.deleteProject(id);
    setProjects((prev) => prev.filter((p) => p.id !== id));
    if (selectedId === id) setSelectedId(null);
  };

  const handleUseIdea = (idea: TrendIdea) => {
    setPrefill({
      topic: idea.topic,
      category: idea.category,
      style: idea.style,
      product: idea.suggested_product,
    });
    setTab('factory');
  };

  const navItems: { key: TabKey; label: string; icon: React.ReactNode }[] = [
    { key: 'factory', label: '원클릭 팩토리', icon: <Rocket className="h-4 w-4" /> },
    { key: 'trends', label: '트렌드 레이더', icon: <Flame className="h-4 w-4" /> },
    { key: 'studio', label: '씬 에디터 · 미리보기', icon: <Film className="h-4 w-4" /> },
    { key: 'monetize', label: '수익화 · 업로드', icon: <DollarSign className="h-4 w-4" /> },
    { key: 'autopilot', label: '배치 · 오토파일럿', icon: <Clock className="h-4 w-4" /> },
    { key: 'settings', label: 'API · 유튜브 설정', icon: <Settings className="h-4 w-4" /> },
  ];

  return (
    <div className="min-h-screen flex flex-col">
      {/* Top Studio Header */}
      <header className="sticky top-0 z-30 border-b border-slate-800/80 bg-[#070a12]/90 backdrop-blur-md">
        <div className="mx-auto max-w-[1440px] px-4 sm:px-6 py-3 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-yellow-400 to-orange-500 text-slate-950 shadow-lg shadow-yellow-400/20">
              <Zap className="h-6 w-6 fill-current" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-base sm:text-lg font-black tracking-tight text-white">
                  지식팡팡 쇼츠 팩토리
                </h1>
                <span className="rounded-md bg-yellow-400/15 border border-yellow-400/30 px-2 py-0.5 text-[10px] font-black text-yellow-300">
                  PRO AI STUDIO
                </span>
              </div>
              <p className="text-[11px] text-slate-400">
                트렌드 발굴 · 후킹 대본 · AI 비주얼 · 한국어 TTS · 1080×1920 MP4 · 유튜브 수익화 자동화
              </p>
            </div>
          </div>

          {/* Live Health Indicators */}
          <div className="flex flex-wrap items-center gap-2 text-[11px]">
            <span
              className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 font-bold ${
                health
                  ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300'
                  : 'border-rose-500/30 bg-rose-500/10 text-rose-300'
              }`}
            >
              <span className={`h-2 w-2 rounded-full ${health ? 'bg-emerald-400 animate-pulse' : 'bg-rose-500'}`} />
              {health ? `서버 연결됨 (${health.model})` : '서버 연결 대기중'}
            </span>
            {health?.ffmpeg_ready && (
              <span className="rounded-full border border-slate-700 bg-slate-900 px-2.5 py-1 text-slate-300 font-semibold">
                FFmpeg 1080p OK
              </span>
            )}
            {health?.youtube?.connected && (
              <span className="rounded-full border border-rose-500/30 bg-rose-500/10 px-2.5 py-1 text-rose-300 font-bold">
                YT: {health.youtube.channel_title}
              </span>
            )}
          </div>
        </div>

        {/* Navigation Tabs */}
        <div className="mx-auto max-w-[1440px] px-4 sm:px-6 pb-2.5 flex items-center gap-1.5 overflow-x-auto">
          {navItems.map((item) => (
            <button
              key={item.key}
              type="button"
              onClick={() => setTab(item.key)}
              className={`shrink-0 inline-flex items-center gap-2 rounded-xl px-3.5 py-2 text-xs font-extrabold transition cursor-pointer ${
                tab === item.key
                  ? 'bg-yellow-400 text-slate-950 shadow-md shadow-yellow-400/15'
                  : 'bg-slate-900/60 text-slate-300 hover:bg-slate-800 hover:text-white'
              }`}
            >
              {item.icon}
              {item.label}
              {item.key === 'studio' && selectedProject && (
                <span
                  className={`rounded-full px-1.5 py-0.5 text-[10px] ${
                    tab === 'studio' ? 'bg-slate-950/20 text-slate-950' : 'bg-slate-800 text-yellow-300'
                  }`}
                >
                  {selectedProject.status === 'rendered' ? 'MP4' : '편집'}
                </span>
              )}
            </button>
          ))}
        </div>
      </header>

      {/* Main Content */}
      <main className="mx-auto w-full max-w-[1440px] flex-1 px-4 sm:px-6 py-6">
        {tab === 'factory' && (
          <QuickFactory
            options={options}
            projects={projects}
            prefillTopic={prefill}
            onProjectCreated={handleProjectCreated}
            onSelectProject={(p) => {
              setSelectedId(p.id);
              setTab('studio');
            }}
            onDeleteProject={handleDeleteProject}
          />
        )}
        {tab === 'trends' && (
          <TrendRadar
            options={options}
            onUseIdea={handleUseIdea}
            onAddToBatch={(topic) => {
              setBatchInbox((prev) => [...prev, topic]);
              setTab('autopilot');
            }}
          />
        )}
        {tab === 'studio' && (
          <SceneStudio
            project={selectedProject}
            options={options}
            onProjectUpdated={handleProjectUpdated}
          />
        )}
        {tab === 'monetize' && (
          <MonetizationHub
            project={selectedProject}
            youtubeStatus={health?.youtube || null}
            onProjectUpdated={handleProjectUpdated}
            onOpenSettings={() => setTab('settings')}
          />
        )}
        {tab === 'autopilot' && (
          <AutopilotQueue
            options={options}
            queuedTopics={batchInbox}
            onClearQueuedTopics={() => setBatchInbox([])}
            onRefreshProjects={refreshProjects}
          />
        )}
        {tab === 'settings' && <SettingsPanel onStatusChanged={refreshHealth} />}
      </main>
    </div>
  );
}
