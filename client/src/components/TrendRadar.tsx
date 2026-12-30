import React, { useState } from 'react';
import { Flame, Loader2, PlusCircle, Rocket, Search, Sparkles, TrendingUp } from 'lucide-react';
import { api } from '../api';
import type { MetaOptions, StylePreset, TrendIdea } from '../types';

interface Props {
  options: MetaOptions;
  onUseIdea: (idea: TrendIdea) => void;
  onAddToBatch: (topic: string) => void;
}

export const TrendRadar: React.FC<Props> = ({ options, onUseIdea, onAddToBatch }) => {
  const [category, setCategory] = useState('일상꿀팁');
  const [keyword, setKeyword] = useState('');
  const [channelUrl, setChannelUrl] = useState('https://www.youtube.com/@jisikpangpang');
  const [count, setCount] = useState(8);
  const [loading, setLoading] = useState(false);
  const [ideas, setIdeas] = useState<TrendIdea[]>([]);
  const [sourceInfo, setSourceInfo] = useState('');
  const [error, setError] = useState<string | null>(null);

  const handleScan = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.discoverTrends({ category, keyword, channel_url: channelUrl, count });
      setIdeas(res.ideas);
      setSourceInfo(`${res.source} (${res.model})`);
    } catch (e) {
      setError(e instanceof Error ? e.message : '트렌드 스캔 실패');
    } finally {
      setLoading(false);
    }
  };

  const styleLabel = (s: StylePreset) => {
    const map: Record<StylePreset, string> = {
      knowledge: '생활꿀팁',
      affiliate: '제휴꿀템',
      trivia: '심리·팩트',
      story: '사연·재테크',
    };
    return map[s] || s;
  };

  return (
    <div className="space-y-6">
      <div className="rounded-2xl border border-slate-800 bg-[#0d1220]/90 p-6 shadow-2xl">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
          <div>
            <h2 className="text-xl font-black text-white flex items-center gap-2">
              <Flame className="h-5 w-5 text-orange-400" />
              실시간 바이럴 트렌드 레이더 (지식팡팡 벤치마크)
            </h2>
            <p className="text-xs text-slate-400 mt-1">
              Tavily 실시간 웹 검색 + Gemini로 지금 한국 쇼츠 알고리즘에서 조회수·수익화 전환율이 높은 주제를 자동 발굴합니다.
            </p>
          </div>
          {sourceInfo && (
            <span className="rounded-full border border-slate-700 bg-slate-900 px-3 py-1 text-[11px] text-sky-300">
              엔진: {sourceInfo}
            </span>
          )}
        </div>

        <div className="grid grid-cols-1 md:grid-cols-12 gap-3">
          <div className="md:col-span-3">
            <label className="block text-[11px] font-semibold text-slate-400 mb-1">타겟 카테고리</label>
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2.5 text-xs text-white"
            >
              {options.categories.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </div>
          <div className="md:col-span-3">
            <label className="block text-[11px] font-semibold text-slate-400 mb-1">세부 키워드 (선택)</label>
            <input
              value={keyword}
              onChange={(e) => setKeyword(e.target.value)}
              placeholder="예: 다이소, 겨울 난방비, 아이폰"
              className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2.5 text-xs text-white placeholder-slate-500"
            />
          </div>
          <div className="md:col-span-4">
            <label className="block text-[11px] font-semibold text-slate-400 mb-1">벤치마크 유튜브 채널</label>
            <input
              value={channelUrl}
              onChange={(e) => setChannelUrl(e.target.value)}
              className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2.5 text-xs text-slate-200"
            />
          </div>
          <div className="md:col-span-2 flex items-end">
            <button
              type="button"
              disabled={loading}
              onClick={handleScan}
              className="w-full flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-orange-500 to-yellow-400 px-4 py-2.5 text-xs font-black text-slate-950 hover:brightness-110 disabled:opacity-50 transition cursor-pointer"
            >
              {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Search className="h-4 w-4" />}
              주제 발굴 ({count}개)
            </button>
          </div>
        </div>

        <div className="mt-3 flex items-center gap-3 text-[11px] text-slate-400">
          <span>발굴 개수:</span>
          {[5, 8, 12].map((n) => (
            <button
              key={n}
              type="button"
              onClick={() => setCount(n)}
              className={`rounded-md px-2 py-0.5 font-bold ${
                count === n ? 'bg-yellow-400 text-slate-950' : 'bg-slate-900 text-slate-400'
              }`}
            >
              {n}개
            </button>
          ))}
        </div>

        {error && (
          <div className="mt-4 rounded-xl border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-200">
            {error}
          </div>
        )}
      </div>

      {ideas.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-slate-800 bg-slate-950/40 p-12 text-center">
          <TrendingUp className="h-10 w-10 text-slate-600 mx-auto mb-3" />
          <p className="text-sm font-bold text-slate-300">상단 '주제 발굴' 버튼을 눌러 바이럴 아이디어를 스캔하세요</p>
          <p className="text-xs text-slate-500 mt-1">
            발굴된 주제는 클릭 한 번으로 원클릭 제작실 또는 다중 일괄 생산 큐에 바로 투입할 수 있습니다.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {ideas.map((idea, i) => (
            <div
              key={`${idea.topic}-${i}`}
              className="rounded-2xl border border-slate-800 bg-[#0d1220]/90 p-5 flex flex-col justify-between hover:border-yellow-400/50 transition"
            >
              <div>
                <div className="flex items-center justify-between gap-2 mb-2.5">
                  <div className="flex items-center gap-2">
                    <span className="rounded-full bg-yellow-400/15 px-2.5 py-0.5 text-[11px] font-black text-yellow-300">
                      바이럴 {idea.viral_score}점
                    </span>
                    <span className="rounded-full bg-slate-800 px-2.5 py-0.5 text-[11px] font-semibold text-slate-300">
                      {styleLabel(idea.style)}
                    </span>
                  </div>
                  <span className="text-[11px] font-bold text-emerald-300">예상 CTR {idea.estimated_ctr}</span>
                </div>

                <h3 className="text-base font-extrabold text-white leading-snug">{idea.topic}</h3>

                <div className="mt-2.5 rounded-xl bg-slate-950/80 border border-slate-800/80 px-3 py-2 text-xs text-yellow-200/95">
                  <span className="font-bold text-yellow-400">2초 훅: </span>“{idea.hook_preview}”
                </div>

                <p className="mt-2.5 text-xs text-slate-400 leading-relaxed">{idea.why_it_works}</p>

                <div className="mt-3 flex flex-wrap gap-2 text-[11px]">
                  <span className="rounded-md bg-emerald-500/10 border border-emerald-500/20 px-2 py-1 text-emerald-300">
                    💰 {idea.monetization_fit}
                  </span>
                  {idea.suggested_product && (
                    <span className="rounded-md bg-sky-500/10 border border-sky-500/20 px-2 py-1 text-sky-300">
                      🛒 제휴 추천: {idea.suggested_product}
                    </span>
                  )}
                </div>
              </div>

              <div className="mt-4 pt-3 border-t border-slate-800/80 flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => onUseIdea(idea)}
                  className="flex-1 flex items-center justify-center gap-1.5 rounded-xl bg-yellow-400 px-3 py-2 text-xs font-black text-slate-950 hover:brightness-110 transition cursor-pointer"
                >
                  <Rocket className="h-3.5 w-3.5" /> 이 주제로 즉시 제작
                </button>
                <button
                  type="button"
                  onClick={() => onAddToBatch(idea.topic)}
                  className="flex items-center justify-center gap-1.5 rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-xs font-bold text-slate-200 hover:border-sky-400 hover:text-sky-300 transition cursor-pointer"
                >
                  <PlusCircle className="h-3.5 w-3.5" /> 배치 큐 추가
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      <div className="rounded-xl border border-slate-800/70 bg-slate-950/60 p-4 flex items-center gap-3 text-xs text-slate-400">
        <Sparkles className="h-4 w-4 text-yellow-400 shrink-0" />
        <span>
          <b>수익화 팁:</b> 쇼츠 조회수 수익(RPM)에 더해, <b>생활꿀템</b>이나 <b>일상꿀팁</b> 주제의 추천 상품을 쿠팡파트너스 고정 댓글로 연결하면 같은 조회수에서 수익을 2~4배 이상 끌어올릴 수 있습니다.
        </span>
      </div>
    </div>
  );
};
