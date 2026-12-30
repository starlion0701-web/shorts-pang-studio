import React, { useEffect, useState } from 'react';
import { CheckCircle2, KeyRound, Link2, Loader2, Save, Unlink, Upload, Youtube } from 'lucide-react';
import { api } from '../api';
import type { YouTubeAuthStatus } from '../types';

interface Props {
  onStatusChanged: () => void;
}

export const SettingsPanel: React.FC<Props> = ({ onStatusChanged }) => {
  const [settings, setSettings] = useState<Record<string, string>>({});
  const [engines, setEngines] = useState<{
    gemini: boolean;
    tavily: boolean;
    edge_tts: boolean;
    ffmpeg: boolean;
    youtube: YouTubeAuthStatus;
  } | null>(null);
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);

  const load = async () => {
    const res = await api.getSettings();
    const strMap: Record<string, string> = {};
    Object.entries(res.settings).forEach(([k, v]) => {
      if (typeof v === 'string') strMap[k] = v;
    });
    setSettings(strMap);
    setEngines(res.engines);
  };

  useEffect(() => {
    load().catch(() => {});
  }, []);

  const handleSave = async () => {
    setSaving(true);
    setMsg(null);
    try {
      await api.updateSettings(settings);
      await load();
      onStatusChanged();
      setMsg('설정이 저장되었습니다.');
    } catch (e) {
      setMsg(e instanceof Error ? e.message : '저장 실패');
    } finally {
      setSaving(false);
    }
  };

  const handleUploadSecrets = async (file: File) => {
    setMsg(null);
    try {
      const res = await api.uploadClientSecrets(file);
      setMsg(res.message);
      await load();
      onStatusChanged();
    } catch (e) {
      setMsg(e instanceof Error ? e.message : '파일 업로드 실패');
    }
  };

  const handleConnectYoutube = async () => {
    try {
      const res = await api.youtubeAuthUrl();
      window.open(res.auth_url, '_blank', 'width=560,height=720');
      setMsg('새 창에서 Google 계정 로그인을 완료한 뒤 새로고침해 주세요.');
    } catch (e) {
      setMsg(e instanceof Error ? e.message : '유튜브 인증 URL 생성 실패');
    }
  };

  const handleDisconnect = async () => {
    await api.youtubeDisconnect();
    await load();
    onStatusChanged();
    setMsg('유튜브 연결을 해제했습니다.');
  };

  return (
    <div className="space-y-6">
      {msg && (
        <div className="rounded-xl border border-yellow-400/40 bg-yellow-400/10 px-4 py-2.5 text-xs font-bold text-yellow-200">
          {msg}
        </div>
      )}

      {/* Engine Status Strip */}
      {engines && (
        <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
          {[
            ['Gemini AI (대본/이미지)', engines.gemini],
            ['Tavily (실시간 트렌드)', engines.tavily],
            ['Edge-TTS (무료 한국어 성우)', engines.edge_tts],
            ['FFmpeg (1080p MP4 렌더)', engines.ffmpeg],
            ['YouTube 자동 업로드', engines.youtube.connected],
          ].map(([label, ok]) => (
            <div
              key={String(label)}
              className="rounded-2xl border border-slate-800 bg-[#0d1220]/90 p-3.5 flex items-center justify-between"
            >
              <span className="text-xs font-bold text-slate-300">{String(label)}</span>
              <span
                className={`rounded-full px-2 py-0.5 text-[10px] font-black ${
                  ok ? 'bg-emerald-500/20 text-emerald-300' : 'bg-slate-800 text-slate-400'
                }`}
              >
                {ok ? 'READY' : '미설정'}
              </span>
            </div>
          ))}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Channel & API Keys */}
        <div className="rounded-2xl border border-slate-800 bg-[#0d1220]/90 p-6 space-y-4">
          <h3 className="text-base font-black text-white flex items-center gap-2">
            <KeyRound className="h-4 w-4 text-yellow-400" />
            채널 기본값 & 확장 API 키 (선택)
          </h3>
          <p className="text-xs text-slate-400">
            루트 <code className="text-yellow-300">.env</code>의 <code>GEMINI_API_KEY</code>·<code>TAVILY_API_KEY</code>는 이미 자동 연결됩니다. 아래는 추가 옵션입니다.
          </p>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-[11px] text-slate-400 mb-1">기본 채널명</label>
              <input
                value={settings.channel_name || ''}
                onChange={(e) => setSettings({ ...settings, channel_name: e.target.value })}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
              />
            </div>
            <div>
              <label className="block text-[11px] text-slate-400 mb-1">채널 핸들</label>
              <input
                value={settings.channel_handle || ''}
                onChange={(e) => setSettings({ ...settings, channel_handle: e.target.value })}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
              />
            </div>
          </div>

          <div>
            <label className="block text-[11px] text-slate-400 mb-1">기본 제휴 대가성 고지 문구 (공정위 필수)</label>
            <input
              value={settings.affiliate_disclosure || ''}
              onChange={(e) => setSettings({ ...settings, affiliate_disclosure: e.target.value })}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
            />
          </div>

          <div>
            <label className="block text-[11px] text-slate-400 mb-1">기본 제휴(쿠팡파트너스/링크트리) URL</label>
            <input
              value={settings.default_affiliate_url || ''}
              onChange={(e) => setSettings({ ...settings, default_affiliate_url: e.target.value })}
              placeholder="https://link.coupang.com/..."
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
            />
          </div>

          <div className="pt-2 border-t border-slate-800 space-y-2.5">
            <div className="text-[11px] font-bold text-slate-400">프리미엄 엔진 선택 확장 (비워두면 무료 엔진 자동 사용)</div>
            <input
              value={settings.pexels_api_key || ''}
              onChange={(e) => setSettings({ ...settings, pexels_api_key: e.target.value })}
              placeholder="Pexels API Key (스톡 사진 보조 소스용, 무료 발급)"
              className="w-full rounded-lg border border-slate-800 bg-slate-950 px-3 py-2 text-xs text-white"
            />
            <div className="grid grid-cols-2 gap-2">
              <input
                value={settings.elevenlabs_api_key || ''}
                onChange={(e) => setSettings({ ...settings, elevenlabs_api_key: e.target.value })}
                placeholder="ElevenLabs API Key (선택)"
                className="w-full rounded-lg border border-slate-800 bg-slate-950 px-3 py-2 text-xs text-white"
              />
              <input
                value={settings.elevenlabs_voice_id || ''}
                onChange={(e) => setSettings({ ...settings, elevenlabs_voice_id: e.target.value })}
                placeholder="ElevenLabs Voice ID"
                className="w-full rounded-lg border border-slate-800 bg-slate-950 px-3 py-2 text-xs text-white"
              />
            </div>
          </div>

          <button
            type="button"
            disabled={saving}
            onClick={handleSave}
            className="w-full flex items-center justify-center gap-2 rounded-xl bg-yellow-400 px-4 py-2.5 text-xs font-black text-slate-950 hover:brightness-110 cursor-pointer"
          >
            {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
            설정 저장
          </button>
        </div>

        {/* YouTube OAuth 3-Step Guide */}
        <div className="rounded-2xl border border-slate-800 bg-[#0d1220]/90 p-6 space-y-4">
          <h3 className="text-base font-black text-white flex items-center gap-2">
            <Youtube className="h-5 w-5 text-rose-500" />
            YouTube Data API v3 자동 업로드 연동 (3단계)
          </h3>

          <ol className="space-y-2 text-xs text-slate-300 list-decimal list-inside">
            <li>
              <b>Google Cloud Console</b>에서 <b>YouTube Data API v3</b>를 사용 설정합니다.
            </li>
            <li>
              OAuth 2.0 클라이언트 ID(웹 애플리케이션) 생성 시 승인된 리디렉션 URI에{' '}
              <code className="rounded bg-slate-900 px-1.5 py-0.5 text-yellow-300">
                http://127.0.0.1:8018/api/youtube/callback
              </code>{' '}
              을 추가하고 JSON 파일을 다운로드합니다.
            </li>
            <li>아래 버튼으로 JSON 파일을 업로드한 뒤 '유튜브 계정 연결'을 누르면 끝납니다.</li>
          </ol>

          <div className="rounded-xl border border-slate-800 bg-slate-950 p-4 space-y-3">
            <div className="flex items-center justify-between text-xs">
              <span className="text-slate-400">1. OAuth JSON 파일</span>
              <span className={engines?.youtube.client_secrets_uploaded ? 'text-emerald-300 font-bold' : 'text-slate-500'}>
                {engines?.youtube.client_secrets_uploaded ? '✅ 업로드 완료' : '미등록'}
              </span>
            </div>

            <label className="w-full flex items-center justify-center gap-2 rounded-xl border border-dashed border-slate-700 bg-slate-900 py-3 text-xs font-bold text-slate-200 hover:border-yellow-400 cursor-pointer">
              <Upload className="h-4 w-4 text-yellow-400" />
              client_secrets.json 파일 선택 및 업로드
              <input
                type="file"
                accept=".json,application/json"
                className="hidden"
                onChange={(e) => {
                  const f = e.target.files?.[0];
                  if (f) handleUploadSecrets(f);
                }}
              />
            </label>

            <div className="flex items-center justify-between text-xs pt-2 border-t border-slate-800">
              <span className="text-slate-400">2. 연결된 채널</span>
              <span className={engines?.youtube.connected ? 'text-emerald-300 font-bold flex items-center gap-1' : 'text-slate-500'}>
                {engines?.youtube.connected ? (
                  <>
                    <CheckCircle2 className="h-3.5 w-3.5" /> {engines.youtube.channel_title}
                  </>
                ) : (
                  '미연결'
                )}
              </span>
            </div>

            <div className="grid grid-cols-2 gap-2">
              <button
                type="button"
                disabled={!engines?.youtube.client_secrets_uploaded}
                onClick={handleConnectYoutube}
                className="flex items-center justify-center gap-1.5 rounded-xl bg-rose-600 px-3 py-2.5 text-xs font-black text-white hover:bg-rose-500 disabled:opacity-40 cursor-pointer"
              >
                <Link2 className="h-3.5 w-3.5" /> 유튜브 계정 연결
              </button>
              <button
                type="button"
                disabled={!engines?.youtube.connected}
                onClick={handleDisconnect}
                className="flex items-center justify-center gap-1.5 rounded-xl border border-slate-700 bg-slate-900 px-3 py-2.5 text-xs font-bold text-slate-300 hover:text-rose-300 disabled:opacity-40 cursor-pointer"
              >
                <Unlink className="h-3.5 w-3.5" /> 연결 해제
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
