import React, { useEffect, useState } from 'react';
import { Clock, Layers, Loader2, Play, RefreshCw, Rocket, Terminal } from 'lucide-react';
import { api } from '../api';
import type { AutopilotLog, BgmMood, MetaOptions, PrivacyStatus, ScheduleRule, StylePreset, SubtitleTheme } from '../types';

interface Props {
  options: MetaOptions;
  queuedTopics: string[];
  onClearQueuedTopics: () => void;
  onRefreshProjects: () => void;
}

export const AutopilotQueue: React.FC<Props> = ({
  options,
  queuedTopics,
  onClearQueuedTopics,
  onRefreshProjects,
}) => {
  // Batch Factory
  const [batchText, setBatchText] = useState('');
  const [batchCategory, setBatchCategory] = useState('일상꿀팁');
  const [batchStyle, setBatchStyle] = useState<StylePreset>('knowledge');
  const [batchVoice, setBatchVoice] = useState('ko-KR-SunHiNeural');
  const [batchBgm, setBatchBgm] = useState<BgmMood>('upbeat');
  const [batchTheme, setBatchTheme] = useState<SubtitleTheme>('pangpang_yellow');
  const [batchAiImg, setBatchAiImg] = useState(true);
  const [batchAffiliate, setBatchAffiliate] = useState(false);
  const [batchAffUrl, setBatchAffUrl] = useState('');
  const [batchAutoUpload, setBatchAutoUpload] = useState(false);
  const [batchPrivacy, setBatchPrivacy] = useState<PrivacyStatus>('private');
  const [batchRunning, setBatchRunning] = useState(false);
  const [batchNotice, setBatchNotice] = useState<string | null>(null);

  // Daily Scheduler
  const [rule, setRule] = useState<ScheduleRule>({
    enabled: false,
    cron_hour: 9,
    cron_minute: 0,
    videos_per_run: 1,
    category: '일상꿀팁',
    style: 'knowledge',
    voice: 'ko-KR-SunHiNeural',
    bgm_mood: 'upbeat',
    subtitle_theme: 'pangpang_yellow',
    use_ai_images: true,
    auto_upload_youtube: false,
    privacy_status: 'private',
    enable_affiliate: false,
    affiliate_url: '',
  });
  const [nextRunAt, setNextRunAt] = useState<string | null>(null);
  const [logs, setLogs] = useState<AutopilotLog[]>([]);
  const [savingRule, setSavingRule] = useState(false);
  const [runningNow, setRunningNow] = useState(false);

  const loadScheduler = async () => {
    try {
      const res = await api.getScheduler();
      setRule(res.scheduler.rule);
      setNextRunAt(res.scheduler.next_run_at);
      setLogs(res.logs);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    loadScheduler();
    const interval = setInterval(loadScheduler, 5000);
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    if (queuedTopics.length > 0) {
      setBatchText((prev) => {
        const existing = prev
          .split('\n')
          .map((s) => s.trim())
          .filter(Boolean);
        const merged = Array.from(new Set([...existing, ...queuedTopics]));
        return merged.join('\n');
      });
      onClearQueuedTopics();
    }
  }, [queuedTopics, onClearQueuedTopics]);

  const handleBatchSubmit = async () => {
    const topics = batchText
      .split('\n')
      .map((s) => s.trim())
      .filter(Boolean);
    if (topics.length === 0) {
      setBatchNotice('한 줄에 하나씩 주제를 입력해 주세요.');
      return;
    }
    setBatchRunning(true);
    setBatchNotice(null);
    try {
      const res = await api.batchCreate({
        topics,
        category: batchCategory,
        style: batchStyle,
        voice: batchVoice,
        tts_rate: '+14%',
        bgm_mood: batchBgm,
        subtitle_theme: batchTheme,
        use_ai_images: batchAiImg,
        enable_affiliate: batchAffiliate,
        affiliate_url: batchAffUrl,
        auto_upload: batchAutoUpload,
        privacy_status: batchPrivacy,
      });
      setBatchNotice(res.message);
      setBatchText('');
      onRefreshProjects();
      setTimeout(loadScheduler, 1200);
    } catch (e) {
      setBatchNotice(e instanceof Error ? e.message : '배치 시작 실패');
    } finally {
      setBatchRunning(false);
    }
  };

  const handleSaveSchedule = async () => {
    setSavingRule(true);
    try {
      const res = await api.updateScheduler(rule);
      setRule(res.scheduler.rule);
      setNextRunAt(res.scheduler.next_run_at);
      setLogs(res.logs);
    } finally {
      setSavingRule(false);
    }
  };

  const handleRunNow = async () => {
    setRunningNow(true);
    try {
      const res = await api.runSchedulerNow();
      setBatchNotice(res.message);
      setTimeout(() => {
        loadScheduler();
        onRefreshProjects();
      }, 1500);
    } finally {
      setRunningNow(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        {/* Left: Batch Multi-Shorts Factory */}
        <div className="xl:col-span-6 rounded-2xl border border-slate-800 bg-[#0d1220]/90 p-6 space-y-4">
          <div>
            <h2 className="text-lg font-black text-white flex items-center gap-2">
              <Layers className="h-5 w-5 text-sky-400" />
              대량 쇼츠 일괄 자동 생산 (Batch Factory)
            </h2>
            <p className="text-xs text-slate-400 mt-1">
              한 줄에 하나씩 최대 15개 주제를 넣으면 대본·AI 이미지·TTS·1080×1920 MP4·유튜브 업로드까지 백그라운드에서 연속 생산합니다.
            </p>
          </div>

          <textarea
            rows={6}
            value={batchText}
            onChange={(e) => setBatchText(e.target.value)}
            placeholder={`예시 (한 줄에 한 주제):\n냉장고 전기세 줄이는 A4용지 1초 점검법\n전자레인지 기름때 귤껍질 3분 청소법\n스마트폰 배터리 수명 2배 늘리는 충전 습관`}
            className="w-full rounded-xl border border-slate-700 bg-slate-950 p-3.5 text-xs text-white placeholder-slate-500"
          />

          <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
            <select
              value={batchCategory}
              onChange={(e) => setBatchCategory(e.target.value)}
              className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-xs text-white"
            >
              {options.categories.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
            <select
              value={batchStyle}
              onChange={(e) => setBatchStyle(e.target.value as StylePreset)}
              className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-xs text-white"
            >
              {options.styles.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.label}
                </option>
              ))}
            </select>
            <select
              value={batchVoice}
              onChange={(e) => setBatchVoice(e.target.value)}
              className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-xs text-white"
            >
              {options.voices.map((v) => (
                <option key={v.id} value={v.id}>
                  {v.name}
                </option>
              ))}
            </select>
            <select
              value={batchBgm}
              onChange={(e) => setBatchBgm(e.target.value as BgmMood)}
              className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-xs text-white"
            >
              {options.bgm_moods.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.label}
                </option>
              ))}
            </select>
            <select
              value={batchTheme}
              onChange={(e) => setBatchTheme(e.target.value as SubtitleTheme)}
              className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-xs text-white"
            >
              {options.subtitle_themes.map((t) => (
                <option key={t.id} value={t.id}>
                  {t.label}
                </option>
              ))}
            </select>
            <select
              value={batchPrivacy}
              onChange={(e) => setBatchPrivacy(e.target.value as PrivacyStatus)}
              className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-xs text-white"
            >
              <option value="private">업로드: 비공개</option>
              <option value="unlisted">업로드: 일부공개</option>
              <option value="public">업로드: 즉시공개</option>
            </select>
          </div>

          <div className="flex flex-wrap gap-4 text-xs text-slate-300">
            <label className="flex items-center gap-1.5 cursor-pointer">
              <input type="checkbox" checked={batchAiImg} onChange={(e) => setBatchAiImg(e.target.checked)} className="accent-yellow-400" />
              Gemini AI 이미지
            </label>
            <label className="flex items-center gap-1.5 cursor-pointer">
              <input type="checkbox" checked={batchAffiliate} onChange={(e) => setBatchAffiliate(e.target.checked)} className="accent-emerald-400" />
              제휴 링크 포함
            </label>
            <label className="flex items-center gap-1.5 cursor-pointer">
              <input type="checkbox" checked={batchAutoUpload} onChange={(e) => setBatchAutoUpload(e.target.checked)} className="accent-rose-400" />
              렌더 후 유튜브 자동 업로드
            </label>
          </div>

          {batchAffiliate && (
            <input
              value={batchAffUrl}
              onChange={(e) => setBatchAffUrl(e.target.value)}
              placeholder="공통 제휴 링크 URL (선택)"
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
            />
          )}

          {batchNotice && (
            <div className="rounded-xl border border-sky-500/40 bg-sky-500/10 p-3 text-xs text-sky-200">{batchNotice}</div>
          )}

          <button
            type="button"
            disabled={batchRunning}
            onClick={handleBatchSubmit}
            className="w-full flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-sky-400 to-cyan-300 px-4 py-3 text-sm font-black text-slate-950 hover:brightness-110 disabled:opacity-50 cursor-pointer"
          >
            {batchRunning ? <Loader2 className="h-4 w-4 animate-spin" /> : <Rocket className="h-4 w-4" />}
            일괄 자동 생산 시작
          </button>
        </div>

        {/* Right: Daily Autopilot Scheduler */}
        <div className="xl:col-span-6 rounded-2xl border border-slate-800 bg-[#0d1220]/90 p-6 space-y-4">
          <div className="flex items-center justify-between gap-2">
            <div>
              <h2 className="text-lg font-black text-white flex items-center gap-2">
                <Clock className="h-5 w-5 text-yellow-400" />
                매일 완전 자동화 오토파일럿 (KST)
              </h2>
              <p className="text-xs text-slate-400 mt-1">
                지정한 시간에 매일 스스로 핫한 주제를 찾고 → 쇼츠 제작 → (선택) 유튜브 비공개/공개 자동 업로드까지 실행합니다.
              </p>
            </div>
            <label className="inline-flex items-center gap-2 rounded-full border border-slate-700 bg-slate-950 px-3 py-1.5 cursor-pointer">
              <input
                type="checkbox"
                checked={rule.enabled}
                onChange={(e) => setRule({ ...rule, enabled: e.target.checked })}
                className="accent-yellow-400 h-4 w-4"
              />
              <span className={`text-xs font-black ${rule.enabled ? 'text-yellow-300' : 'text-slate-400'}`}>
                {rule.enabled ? '자동 실행 ON' : '일시 중지'}
              </span>
            </label>
          </div>

          <div className="grid grid-cols-3 gap-2.5">
            <div>
              <label className="block text-[11px] text-slate-400 mb-1">매일 실행 시(KST)</label>
              <input
                type="number"
                min={0}
                max={23}
                value={rule.cron_hour}
                onChange={(e) => setRule({ ...rule, cron_hour: Number(e.target.value) })}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
              />
            </div>
            <div>
              <label className="block text-[11px] text-slate-400 mb-1">분</label>
              <input
                type="number"
                min={0}
                max={59}
                value={rule.cron_minute}
                onChange={(e) => setRule({ ...rule, cron_minute: Number(e.target.value) })}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
              />
            </div>
            <div>
              <label className="block text-[11px] text-slate-400 mb-1">회당 생성 편수</label>
              <select
                value={rule.videos_per_run}
                onChange={(e) => setRule({ ...rule, videos_per_run: Number(e.target.value) })}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
              >
                {[1, 2, 3, 5].map((n) => (
                  <option key={n} value={n}>
                    {n}편
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-2.5">
            <div>
              <label className="block text-[11px] text-slate-400 mb-1">자동 발굴 카테고리</label>
              <select
                value={rule.category}
                onChange={(e) => setRule({ ...rule, category: e.target.value })}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-xs text-white"
              >
                {options.categories.map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-[11px] text-slate-400 mb-1">콘텐츠 포맷</label>
              <select
                value={rule.style}
                onChange={(e) => setRule({ ...rule, style: e.target.value as StylePreset })}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-xs text-white"
              >
                {options.styles.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.label}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="flex flex-wrap gap-4 text-xs text-slate-300">
            <label className="flex items-center gap-1.5 cursor-pointer">
              <input
                type="checkbox"
                checked={rule.use_ai_images}
                onChange={(e) => setRule({ ...rule, use_ai_images: e.target.checked })}
                className="accent-yellow-400"
              />
              AI 이미지 사용
            </label>
            <label className="flex items-center gap-1.5 cursor-pointer">
              <input
                type="checkbox"
                checked={rule.auto_upload_youtube}
                onChange={(e) => setRule({ ...rule, auto_upload_youtube: e.target.checked })}
                className="accent-rose-400"
              />
              유튜브 자동 업로드 ({rule.privacy_status})
            </label>
          </div>

          {nextRunAt && (
            <div className="rounded-xl border border-yellow-400/30 bg-yellow-400/10 px-3.5 py-2 text-xs text-yellow-200">
              ⏰ 다음 예정 실행 시각: <b>{nextRunAt}</b>
            </div>
          )}

          <div className="grid grid-cols-2 gap-3 pt-1">
            <button
              type="button"
              disabled={savingRule}
              onClick={handleSaveSchedule}
              className="flex items-center justify-center gap-2 rounded-xl bg-yellow-400 px-4 py-3 text-xs font-black text-slate-950 hover:brightness-110 cursor-pointer"
            >
              {savingRule ? <Loader2 className="h-4 w-4 animate-spin" /> : <Clock className="h-4 w-4" />}
              스케줄 설정 저장
            </button>
            <button
              type="button"
              disabled={runningNow}
              onClick={handleRunNow}
              className="flex items-center justify-center gap-2 rounded-xl border border-slate-700 bg-slate-900 px-4 py-3 text-xs font-bold text-white hover:border-yellow-400 cursor-pointer"
            >
              {runningNow ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4 text-yellow-400" />}
              지금 1회 즉시 테스트
            </button>
          </div>
        </div>
      </div>

      {/* Live Autopilot Logs */}
      <div className="rounded-2xl border border-slate-800 bg-[#0d1220]/90 p-5 space-y-3">
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-black text-white flex items-center gap-2">
            <Terminal className="h-4 w-4 text-emerald-400" />
            배치 · 오토파일럿 실시간 실행 로그
          </h3>
          <button
            type="button"
            onClick={loadScheduler}
            className="inline-flex items-center gap-1 text-xs text-slate-400 hover:text-white cursor-pointer"
          >
            <RefreshCw className="h-3.5 w-3.5" /> 새로고침
          </button>
        </div>

        <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 max-h-60 overflow-y-auto font-mono text-[11px] space-y-1.5">
          {logs.length === 0 ? (
            <div className="text-slate-500">아직 배치 또는 오토파일럿 실행 기록이 없습니다.</div>
          ) : (
            logs.map((lg) => (
              <div key={lg.id} className="flex gap-2">
                <span className="text-slate-500 shrink-0">{lg.timestamp.replace('T', ' ').slice(0, 19)}</span>
                <span
                  className={
                    lg.level === 'error'
                      ? 'text-rose-400'
                      : lg.level === 'warn'
                      ? 'text-amber-300'
                      : 'text-emerald-300'
                  }
                >
                  [{lg.level.toUpperCase()}]
                </span>
                <span className="text-slate-200">{lg.message}</span>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
};
