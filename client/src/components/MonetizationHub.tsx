import React, { useEffect, useState } from 'react';
import {
  AlertTriangle,
  Calendar,
  Check,
  CheckCircle2,
  Copy,
  DollarSign,
  ExternalLink,
  Loader2,
  ShieldCheck,
  UploadCloud,
  Youtube,
} from 'lucide-react';
import { api } from '../api';
import type { PrivacyStatus, RevenueSimResult, ShortsProject, YouTubeAuthStatus } from '../types';

interface Props {
  project: ShortsProject | null;
  youtubeStatus: YouTubeAuthStatus | null;
  onProjectUpdated: (p: ShortsProject) => void;
  onOpenSettings: () => void;
}

export const MonetizationHub: React.FC<Props> = ({
  project,
  youtubeStatus,
  onProjectUpdated,
  onOpenSettings,
}) => {
  const [copiedKey, setCopiedKey] = useState<string | null>(null);
  const [privacy, setPrivacy] = useState<PrivacyStatus>('private');
  const [scheduleEnabled, setScheduleEnabled] = useState(false);
  const [publishAtLocal, setPublishAtLocal] = useState('');
  const [postPinned, setPostPinned] = useState(true);
  const [uploadCaptions, setUploadCaptions] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [uploadMsg, setUploadMsg] = useState<{ ok: boolean; text: string } | null>(null);

  // Revenue Simulator
  const [dailyUploads, setDailyUploads] = useState(2);
  const [avgViews, setAvgViews] = useState(35000);
  const [shortsRpm, setShortsRpm] = useState(110);
  const [clickRate, setClickRate] = useState(0.9);
  const [convRate, setConvRate] = useState(4.5);
  const [commission, setCommission] = useState(1800);
  const [longformViews, setLongformViews] = useState(40000);
  const [simResult, setSimResult] = useState<RevenueSimResult | null>(null);

  useEffect(() => {
    const timer = setTimeout(() => {
      api
        .simulateRevenue({
          daily_uploads: dailyUploads,
          avg_views_per_short: avgViews,
          shorts_rpm_krw: shortsRpm,
          affiliate_click_rate_pct: clickRate,
          affiliate_conversion_pct: convRate,
          avg_commission_krw: commission,
          longform_monthly_views: longformViews,
          longform_rpm_krw: 3500,
        })
        .then(setSimResult)
        .catch(() => {});
    }, 120);
    return () => clearTimeout(timer);
  }, [dailyUploads, avgViews, shortsRpm, clickRate, convRate, commission, longformViews]);

  const copyText = (key: string, text: string) => {
    navigator.clipboard.writeText(text);
    setCopiedKey(key);
    setTimeout(() => setCopiedKey(null), 1800);
  };

  const handleUpload = async () => {
    if (!project) return;
    setUploading(true);
    setUploadMsg(null);
    try {
      const iso = scheduleEnabled && publishAtLocal ? `${publishAtLocal}:00+09:00` : null;
      const res = await api.uploadToYoutube(project.id, {
        privacy_status: privacy,
        publish_at_iso: iso,
        post_pinned_comment: postPinned,
        upload_captions: uploadCaptions,
      });
      onProjectUpdated(res.project);
      setUploadMsg({
        ok: true,
        text: `업로드 완료! ${res.upload.youtube_url} (${res.upload.comment_posted ? '첫 댓글 등록됨' : '비공개/댓글 보류'})`,
      });
    } catch (e) {
      setUploadMsg({ ok: false, text: e instanceof Error ? e.message : '유튜브 업로드 실패' });
    } finally {
      setUploading(false);
    }
  };

  const fmtKrw = (n: number) => `${Math.round(n).toLocaleString('ko-KR')}원`;

  return (
    <div className="space-y-6">
      {/* Top Row: SEO/Monetization Copy & YouTube Upload */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        {/* SEO & Pinned Comment Panel */}
        <div className="xl:col-span-7 space-y-4">
          <div className="rounded-2xl border border-slate-800 bg-[#0d1220]/90 p-5 space-y-4">
            <h2 className="text-lg font-black text-white flex items-center gap-2">
              <DollarSign className="h-5 w-5 text-emerald-400" />
              유튜브 SEO · 고정댓글 · 제휴 수익화 패키지
            </h2>

            {!project ? (
              <div className="rounded-xl border border-dashed border-slate-800 p-8 text-center text-xs text-slate-400">
                상단 프로젝트 목록에서 쇼츠를 선택하면 제목 3안, 설명란, 고정 댓글, 태그, 정책 안전성 진단이 표시됩니다.
              </div>
            ) : (
              <>
                {/* Policy Safety Card */}
                {project.policy_check && (
                  <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/5 p-4 space-y-2.5">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-black text-emerald-300 flex items-center gap-1.5">
                        <ShieldCheck className="h-4 w-4" /> 유튜브 수익화 정책(재사용 콘텐츠 방지) 진단
                      </span>
                      <span className="rounded-full bg-emerald-500/20 px-3 py-0.5 text-xs font-black text-emerald-200">
                        {project.policy_check.score}점 · {project.policy_check.grade}
                      </span>
                    </div>
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-1.5">
                      {project.policy_check.checks.map((c, idx) => (
                        <div key={idx} className="flex items-start gap-1.5 text-[11px] text-slate-300">
                          {c.passed ? (
                            <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400 shrink-0 mt-0.5" />
                          ) : (
                            <AlertTriangle className="h-3.5 w-3.5 text-amber-400 shrink-0 mt-0.5" />
                          )}
                          <span>
                            <b>{c.name}:</b> {c.detail}
                          </span>
                        </div>
                      ))}
                    </div>
                    {project.policy_check.tips.length > 0 && (
                      <div className="pt-1.5 border-t border-emerald-500/20 text-[11px] text-amber-200">
                        💡 <b>수익 극대화 팁:</b> {project.policy_check.tips[0]}
                      </div>
                    )}
                  </div>
                )}

                {/* Titles */}
                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <label className="text-xs font-bold text-slate-300">고클릭률 메인 제목 & 대안</label>
                    <button
                      type="button"
                      onClick={() => copyText('title', project.seo.title)}
                      className="inline-flex items-center gap-1 text-[11px] text-yellow-300 hover:underline cursor-pointer"
                    >
                      {copiedKey === 'title' ? <Check className="h-3 w-3" /> : <Copy className="h-3 w-3" />}
                      메인 제목 복사
                    </button>
                  </div>
                  <div className="rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-sm font-bold text-white">
                    {project.seo.title}
                  </div>
                  {project.seo.alt_titles.length > 0 && (
                    <div className="flex flex-wrap gap-1.5">
                      {project.seo.alt_titles.map((alt, i) => (
                        <button
                          key={i}
                          type="button"
                          onClick={() => copyText(`alt-${i}`, alt)}
                          className="rounded-lg border border-slate-800 bg-slate-900 px-2.5 py-1 text-[11px] text-slate-300 hover:border-yellow-400/50 cursor-pointer"
                        >
                          대안 {i + 1}: {alt}
                        </button>
                      ))}
                    </div>
                  )}
                </div>

                {/* Description */}
                <div className="space-y-1.5">
                  <div className="flex items-center justify-between">
                    <label className="text-xs font-bold text-slate-300">유튜브 설명란 (제휴 고지·해시태그 자동 포함)</label>
                    <button
                      type="button"
                      onClick={() => copyText('desc', project.seo.description)}
                      className="inline-flex items-center gap-1 text-[11px] text-yellow-300 hover:underline cursor-pointer"
                    >
                      {copiedKey === 'desc' ? <Check className="h-3 w-3" /> : <Copy className="h-3 w-3" />}
                      설명 복사
                    </button>
                  </div>
                  <pre className="whitespace-pre-wrap rounded-xl border border-slate-800 bg-slate-950 p-3 text-xs text-slate-200 font-sans">
                    {project.seo.description}
                  </pre>
                </div>

                {/* Pinned Comment */}
                <div className="space-y-1.5">
                  <div className="flex items-center justify-between">
                    <label className="text-xs font-bold text-emerald-300">고정 댓글 (제휴 링크 / 전환 유도)</label>
                    <button
                      type="button"
                      onClick={() => copyText('pinned', project.seo.pinned_comment)}
                      className="inline-flex items-center gap-1 text-[11px] text-emerald-300 hover:underline cursor-pointer"
                    >
                      {copiedKey === 'pinned' ? <Check className="h-3 w-3" /> : <Copy className="h-3 w-3" />}
                      고정 댓글 복사
                    </button>
                  </div>
                  <pre className="whitespace-pre-wrap rounded-xl border border-emerald-500/25 bg-emerald-950/20 p-3 text-xs text-emerald-100 font-sans">
                    {project.seo.pinned_comment}
                  </pre>
                </div>

                {/* Tags */}
                <div className="space-y-1.5">
                  <div className="flex items-center justify-between">
                    <label className="text-xs font-bold text-slate-300">SEO 추천 태그</label>
                    <button
                      type="button"
                      onClick={() => copyText('tags', project.seo.tags.join(', '))}
                      className="inline-flex items-center gap-1 text-[11px] text-sky-300 hover:underline cursor-pointer"
                    >
                      {copiedKey === 'tags' ? <Check className="h-3 w-3" /> : <Copy className="h-3 w-3" />}
                      태그 전체 복사
                    </button>
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {project.seo.tags.map((tag, i) => (
                      <span
                        key={i}
                        className="rounded-md bg-slate-900 border border-slate-800 px-2 py-0.5 text-[11px] text-slate-300"
                      >
                        #{tag}
                      </span>
                    ))}
                  </div>
                </div>
              </>
            )}
          </div>
        </div>

        {/* Right: YouTube Direct Auto-Upload */}
        <div className="xl:col-span-5 space-y-4">
          <div className="rounded-2xl border border-slate-800 bg-[#0d1220]/90 p-5 space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-black text-white flex items-center gap-2">
                <Youtube className="h-5 w-5 text-rose-500" />
                유튜브 자동 업로드 & 예약 발행
              </h3>
              <span
                className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold ${
                  youtubeStatus?.connected
                    ? 'bg-emerald-500/20 text-emerald-300'
                    : 'bg-slate-800 text-slate-400'
                }`}
              >
                {youtubeStatus?.connected ? `연결됨: ${youtubeStatus.channel_title}` : '미연결'}
              </span>
            </div>

            {!youtubeStatus?.connected && (
              <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-3.5 text-xs text-amber-200 space-y-2">
                <div>유튜브 원클릭 자동 업로드를 쓰려면 먼저 OAuth 채널 연동이 필요합니다.</div>
                <button
                  type="button"
                  onClick={onOpenSettings}
                  className="rounded-lg bg-amber-400 px-3 py-1.5 text-xs font-black text-slate-950 hover:brightness-110 cursor-pointer"
                >
                  ⚙️ 설정 탭에서 유튜브 1분 연동하기
                </button>
              </div>
            )}

            <div className="space-y-3">
              <div>
                <label className="block text-[11px] font-semibold text-slate-400 mb-1">공개 범위</label>
                <div className="grid grid-cols-3 gap-2">
                  {(
                    [
                      ['private', '비공개 (안전)'],
                      ['unlisted', '일부공개'],
                      ['public', '즉시 공개'],
                    ] as [PrivacyStatus, string][]
                  ).map(([val, label]) => (
                    <button
                      key={val}
                      type="button"
                      onClick={() => setPrivacy(val)}
                      className={`rounded-xl border py-2 text-xs font-bold cursor-pointer ${
                        privacy === val
                          ? 'border-yellow-400 bg-yellow-400/15 text-yellow-300'
                          : 'border-slate-800 bg-slate-950 text-slate-400'
                      }`}
                    >
                      {label}
                    </button>
                  ))}
                </div>
              </div>

              <label className="flex items-center justify-between rounded-xl border border-slate-800 bg-slate-950 px-3 py-2.5 text-xs text-slate-200 cursor-pointer">
                <span className="flex items-center gap-1.5">
                  <Calendar className="h-3.5 w-3.5 text-sky-400" /> 특정 일시에 예약 공개 (KST)
                </span>
                <input
                  type="checkbox"
                  checked={scheduleEnabled}
                  onChange={(e) => setScheduleEnabled(e.target.checked)}
                  className="accent-sky-400"
                />
              </label>
              {scheduleEnabled && (
                <input
                  type="datetime-local"
                  value={publishAtLocal}
                  onChange={(e) => setPublishAtLocal(e.target.value)}
                  className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
                />
              )}

              <div className="space-y-1.5 text-xs text-slate-300">
                <label className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={postPinned}
                    onChange={(e) => setPostPinned(e.target.checked)}
                    className="accent-yellow-400"
                  />
                  업로드 직후 제휴/CTA 첫 댓글 자동 등록
                </label>
                <label className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={uploadCaptions}
                    onChange={(e) => setUploadCaptions(e.target.checked)}
                    className="accent-yellow-400"
                  />
                  한국어 SRT 자막 트랙 자동 업로드 (검색 SEO 강화)
                </label>
              </div>

              <button
                type="button"
                disabled={!project?.video_url || uploading}
                onClick={handleUpload}
                className="w-full flex items-center justify-center gap-2 rounded-xl bg-rose-600 px-4 py-3 text-sm font-black text-white hover:bg-rose-500 disabled:opacity-40 transition cursor-pointer"
              >
                {uploading ? <Loader2 className="h-4 w-4 animate-spin" /> : <UploadCloud className="h-4 w-4" />}
                {project?.video_url ? '유튜브에 쇼츠 업로드 실행' : '먼저 MP4 영상을 렌더링하세요'}
              </button>

              {uploadMsg && (
                <div
                  className={`rounded-xl border p-3 text-xs ${
                    uploadMsg.ok
                      ? 'border-emerald-500/40 bg-emerald-500/10 text-emerald-200'
                      : 'border-rose-500/40 bg-rose-500/10 text-rose-200'
                  }`}
                >
                  {uploadMsg.text}
                </div>
              )}

              {project?.youtube_url && (
                <a
                  href={project.youtube_url}
                  target="_blank"
                  rel="noreferrer"
                  className="flex items-center justify-center gap-1.5 rounded-xl border border-emerald-500/40 bg-emerald-500/10 py-2 text-xs font-bold text-emerald-300 hover:bg-emerald-500/20"
                >
                  <ExternalLink className="h-3.5 w-3.5" /> 업로드된 쇼츠 보러가기
                </a>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Bottom Row: Revenue Simulator */}
      <div className="rounded-2xl border border-slate-800 bg-[#0d1220]/90 p-6 space-y-5">
        <div>
          <h3 className="text-lg font-black text-white">📊 지식팡팡 스타일 월간 수익화 시뮬레이터</h3>
          <p className="text-xs text-slate-400 mt-0.5">
            쇼츠 광고(RPM) + 고정댓글 쿠팡파트너스 제휴 + 롱폼 묶음 영상 전환 수익을 현실적으로 시뮬레이션해 보세요.
          </p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <div className="lg:col-span-7 grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="space-y-1">
              <div className="flex justify-between text-xs">
                <span className="text-slate-300">하루 자동 업로드 편수</span>
                <b className="text-yellow-300">{dailyUploads}편/일 (월 {dailyUploads * 30}편)</b>
              </div>
              <input
                type="range"
                min={1}
                max={6}
                value={dailyUploads}
                onChange={(e) => setDailyUploads(Number(e.target.value))}
                className="w-full accent-yellow-400"
              />
            </div>

            <div className="space-y-1">
              <div className="flex justify-between text-xs">
                <span className="text-slate-300">쇼츠 편당 평균 조회수</span>
                <b className="text-yellow-300">{avgViews.toLocaleString()}회</b>
              </div>
              <input
                type="range"
                min={3000}
                max={300000}
                step={1000}
                value={avgViews}
                onChange={(e) => setAvgViews(Number(e.target.value))}
                className="w-full accent-yellow-400"
              />
            </div>

            <div className="space-y-1">
              <div className="flex justify-between text-xs">
                <span className="text-slate-300">쇼츠 1,000조회당 수익(RPM)</span>
                <b className="text-sky-300">{shortsRpm}원</b>
              </div>
              <input
                type="range"
                min={40}
                max={280}
                step={10}
                value={shortsRpm}
                onChange={(e) => setShortsRpm(Number(e.target.value))}
                className="w-full accent-sky-400"
              />
            </div>

            <div className="space-y-1">
              <div className="flex justify-between text-xs">
                <span className="text-slate-300">고정댓글 제휴 클릭률 / 전환율</span>
                <b className="text-emerald-300">
                  {clickRate}% / {convRate}%
                </b>
              </div>
              <div className="flex gap-2">
                <input
                  type="range"
                  min={0}
                  max={3}
                  step={0.1}
                  value={clickRate}
                  onChange={(e) => setClickRate(Number(e.target.value))}
                  className="w-full accent-emerald-400"
                />
                <input
                  type="range"
                  min={0}
                  max={12}
                  step={0.5}
                  value={convRate}
                  onChange={(e) => setConvRate(Number(e.target.value))}
                  className="w-full accent-emerald-400"
                />
              </div>
            </div>

            <div className="space-y-1">
              <div className="flex justify-between text-xs">
                <span className="text-slate-300">제휴 건당 평균 수수료</span>
                <b className="text-emerald-300">{commission.toLocaleString()}원</b>
              </div>
              <input
                type="range"
                min={0}
                max={8000}
                step={200}
                value={commission}
                onChange={(e) => setCommission(Number(e.target.value))}
                className="w-full accent-emerald-400"
              />
            </div>

            <div className="space-y-1">
              <div className="flex justify-between text-xs">
                <span className="text-slate-300">롱폼(묶음영상) 월 조회수</span>
                <b className="text-purple-300">{longformViews.toLocaleString()}회</b>
              </div>
              <input
                type="range"
                min={0}
                max={500000}
                step={5000}
                value={longformViews}
                onChange={(e) => setLongformViews(Number(e.target.value))}
                className="w-full accent-purple-400"
              />
            </div>
          </div>

          {simResult && (
            <div className="lg:col-span-5 rounded-2xl border border-yellow-400/30 bg-gradient-to-br from-yellow-400/10 via-slate-950 to-emerald-500/10 p-5 space-y-3">
              <div className="text-xs font-bold text-slate-300">예상 월간 총수익</div>
              <div className="text-3xl font-black text-yellow-300">{fmtKrw(simResult.total_monthly_krw)}</div>
              <div className="text-xs text-slate-400">
                연간 환산 약 <b className="text-white">{fmtKrw(simResult.annual_projection_krw)}</b> · 월 쇼츠 조회수{' '}
                {(simResult.monthly_shorts_views / 10000).toFixed(1)}만회
              </div>

              <div className="grid grid-cols-3 gap-2 pt-2 text-center">
                <div className="rounded-xl bg-slate-950/80 p-2.5 border border-slate-800">
                  <div className="text-[10px] text-slate-400">쇼츠 광고</div>
                  <div className="text-xs font-black text-sky-300 mt-0.5">{fmtKrw(simResult.breakdown.shorts_ad_krw)}</div>
                </div>
                <div className="rounded-xl bg-slate-950/80 p-2.5 border border-slate-800">
                  <div className="text-[10px] text-slate-400">제휴 수수료</div>
                  <div className="text-xs font-black text-emerald-300 mt-0.5">{fmtKrw(simResult.breakdown.affiliate_krw)}</div>
                </div>
                <div className="rounded-xl bg-slate-950/80 p-2.5 border border-slate-800">
                  <div className="text-[10px] text-slate-400">롱폼 광고</div>
                  <div className="text-xs font-black text-purple-300 mt-0.5">{fmtKrw(simResult.breakdown.longform_ad_krw)}</div>
                </div>
              </div>

              <div className="pt-1">
                <div className="flex justify-between text-[11px] mb-1">
                  <span className="text-slate-300">유튜브 수익창출 조건 (90일 쇼츠 1,000만뷰)</span>
                  <b className="text-yellow-300">{simResult.ypp_shorts_progress_pct}%</b>
                </div>
                <div className="h-2 rounded-full bg-slate-900 overflow-hidden">
                  <div
                    className="h-full bg-gradient-to-r from-yellow-400 to-emerald-400"
                    style={{ width: `${simResult.ypp_shorts_progress_pct}%` }}
                  />
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
