from __future__ import annotations

import json
import re
from typing import Any

from config import TEXT_MODELS, get_gemini_api_key, get_tavily_api_key
from models import TrendDiscoverRequest, TrendIdea

CURATED_FALLBACK_IDEAS: dict[str, list[dict[str, Any]]] = {
    "일상꿀팁": [
        {
            "topic": "냉장고 전기세 30% 줄이는 종이봉투와 A4용지 1초 점검법",
            "hook_preview": "냉장고 문에 A4용지 끼워봤더니 쑥 빠진다면 매달 전기세 새고 있습니다!",
            "category": "일상꿀팁",
            "style": "knowledge",
            "viral_score": 95,
            "estimated_ctr": "11.2%",
            "monetization_fit": "쇼츠 고리텐션 + 절전 멀티탭/냉장고 정리함 제휴",
            "why_it_works": "누구나 집에서 1초 만에 따라할 수 있는 즉각 검증형 생활비 절약 팁",
            "suggested_product": "냉장고 문틈 실리콘 패킹 / 투명 트레이 정리함",
        },
        {
            "topic": "전자레인지 찌든때 세제 없이 귤껍질과 물 한 컵으로 3분 완벽 세척",
            "hook_preview": "전자레인지 닦을 때 세제 쓰지 마세요, 딱 3분이면 기름때가 녹아내립니다!",
            "category": "일상꿀팁",
            "style": "knowledge",
            "viral_score": 93,
            "estimated_ctr": "10.4%",
            "monetization_fit": "주부·자취생 저장률 폭발 + 주방 청소 꿀템 제휴",
            "why_it_works": "시각적 비포/애프터 대비가 뚜렷하고 저장·공유 비율이 매우 높음",
            "suggested_product": "전자레인지 스팀 클리너 / 주방 다목적 클리너",
        },
        {
            "topic": "스마트폰 배터리 수명 2배 늘리는 충전 습관 80%의 비밀",
            "hook_preview": "밤새 100% 충전해 두면 배터리가 1년 만에 망가지는 진짜 이유!",
            "category": "일상꿀팁",
            "style": "knowledge",
            "viral_score": 94,
            "estimated_ctr": "10.8%",
            "monetization_fit": "전 연령 공통 관심사 + 고속충전기/보조배터리 제휴",
            "why_it_works": "모두가 매일 하는 행동의 통념을 깨는 강렬한 손실 회피 훅",
            "suggested_product": "GaN 과충전 방지 고속 멀티충전기",
        },
        {
            "topic": "세탁기 쉰내와 수건 꿉꿉한 냄새 한 방에 잡는 과탄산소다 황금비율",
            "hook_preview": "수건에서 걸레 냄새 난다면 섬유유연제부터 당장 멈추세요!",
            "category": "일상꿀팁",
            "style": "knowledge",
            "viral_score": 92,
            "estimated_ctr": "9.9%",
            "monetization_fit": "생활필수품 쿠팡파트너스 전환율 최상위",
            "why_it_works": "반전 상식(섬유유연제가 오히려 원인)으로 끝까지 시청 유도",
            "suggested_product": "대용량 과탄산소다 / 호텔식 40수 코마사 수건",
        },
    ],
    "생활꿀템": [
        {
            "topic": "자취생 삶의 질 수직 상승하는 1만원대 주방 아이디어 꿀템 TOP 3",
            "hook_preview": "진작 살 걸 후회하게 만드는 1만원대 천재 주방 꿀템 3가지!",
            "category": "생활꿀템",
            "style": "affiliate",
            "viral_score": 96,
            "estimated_ctr": "12.1%",
            "monetization_fit": "고정댓글 쿠팡파트너스 직결 고전환 포맷",
            "why_it_works": "가격 허들이 낮은 '1만원대' + 'TOP 3' 구조로 완시청과 구매 전환 동시 확보",
            "suggested_product": "자석 키친타올 홀더 / 자동 밀봉기 / 실리콘 배수구 트랩",
        },
        {
            "topic": "욕실 물때·곰팡이 닦지 말고 뿌려만 두는 5분 청소 신박템",
            "hook_preview": "화장실 솔질하다 허리 아프셨죠? 이제 뿌리고 5분만 기다리세요!",
            "category": "생활꿀템",
            "style": "affiliate",
            "viral_score": 93,
            "estimated_ctr": "10.6%",
            "monetization_fit": "청소용품 제휴 링크 전환율 우수",
            "why_it_works": "귀찮은 노동 해결 욕구 자극",
            "suggested_product": "젤타입 곰팡이 제거제 / 실리콘 스퀴지",
        },
    ],
    "건강상식": [
        {
            "topic": "아침 공복에 물보다 먼저 해야 할 입안 세균 99% 없애는 10초 습관",
            "hook_preview": "일어나자마자 물부터 마시면 밤새 쌓인 독소를 그대로 삼키게 됩니다!",
            "category": "건강상식",
            "style": "knowledge",
            "viral_score": 95,
            "estimated_ctr": "11.5%",
            "monetization_fit": "중장년+2030 공유율 최상 + 구강케어 제휴",
            "why_it_works": "건강 위협 인식 + 10초 만에 실천 가능한 명쾌한 솔루션",
            "suggested_product": "스테인리스 혀클리너 / 무불소 프로폴리스 치약",
        },
        {
            "topic": "잠들기 전 2분 만에 거북목과 어깨 뭉침 풀어주는 벽 스트레칭",
            "hook_preview": "목 뒤가 뻐근한데 마사지 받아도 소용없는 이유, 딱 2분만 따라해 보세요!",
            "category": "건강상식",
            "style": "knowledge",
            "viral_score": 91,
            "estimated_ctr": "9.7%",
            "monetization_fit": "직장인·학생 타겟 + 경추베개/마사지기 제휴",
            "why_it_works": "스마트폰 사용으로 인한 보편적 통증 즉시 해결",
            "suggested_product": "경추 C커브 스트레칭 베개",
        },
    ],
    "심리과학": [
        {
            "topic": "뇌과학이 밝힌 미루는 습관을 5초 만에 끊어내는 도파민 스위치",
            "hook_preview": "해야 할 일을 알면서도 폰만 보게 되는 건 의지력 문제가 아닙니다!",
            "category": "심리과학",
            "style": "trivia",
            "viral_score": 94,
            "estimated_ctr": "10.3%",
            "monetization_fit": "롱폼 자기계발 전환 + 전자책/타이머 제휴",
            "why_it_works": "자기 합리화 공감 + 과학적 근거 제시로 신뢰와 댓글 폭발",
            "suggested_product": "비주얼 타임타이머",
        },
        {
            "topic": "첫인상 3초 만에 호감을 얻는 하버드 심리학 대화의 비밀",
            "hook_preview": "말 잘하는 사람보다 인기 많은 사람들의 딱 한 가지 공통점!",
            "category": "심리과학",
            "style": "trivia",
            "viral_score": 92,
            "estimated_ctr": "9.8%",
            "monetization_fit": "도서 제휴 + 롱폼 심리 콘텐츠 퍼널",
            "why_it_works": "대인관계 욕구 + 즉시 적용 가능한 행동 팁",
            "suggested_product": "심리학 베스트셀러 도서",
        },
    ],
    "재테크절약": [
        {
            "topic": "모르면 매년 30만원 손해 보는 숨은 환급금과 통신비 1분 조회법",
            "hook_preview": "내 이름으로 쌓여 있는 숨은 돈, 5년 지나면 국가로 귀속됩니다!",
            "category": "재테크절약",
            "style": "knowledge",
            "viral_score": 96,
            "estimated_ctr": "12.4%",
            "monetization_fit": "금융/재테크 고단가 RPM 최상위 카테고리",
            "why_it_works": "손실 회피 + 금전적 이득이 즉각적으로 명확함",
            "suggested_product": "",
        },
    ],
}


def _extract_json_array(text: str) -> list[dict[str, Any]]:
    cleaned = text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\[[\s\S]*?\])\s*```", cleaned)
    if fence_match:
        cleaned = fence_match.group(1)
    else:
        start = cleaned.find("[")
        end = cleaned.rfind("]")
        if start != -1 and end != -1 and end > start:
            cleaned = cleaned[start : end + 1]
    data = json.loads(cleaned)
    return data if isinstance(data, list) else []


def _search_tavily_trends(category: str, keyword: str) -> list[dict[str, str]]:
    api_key = get_tavily_api_key()
    if not api_key:
        return []
    try:
        from tavily import TavilyClient

        client = TavilyClient(api_key=api_key)
        query = f"한국 유튜브 쇼츠 인기 {category} {keyword} 꿀팁 최신 트렌드".strip()
        resp = client.search(query=query, max_results=6, search_depth="basic")
        results = resp.get("results", []) if isinstance(resp, dict) else []
        snippets: list[dict[str, str]] = []
        for item in results:
            snippets.append(
                {
                    "title": str(item.get("title", ""))[:140],
                    "content": str(item.get("content", ""))[:320],
                    "url": str(item.get("url", "")),
                }
            )
        return snippets
    except Exception as exc:
        print(f"[TREND RADAR] Tavily search fallback: {exc}")
        return []


def discover_viral_trends(req: TrendDiscoverRequest) -> dict[str, Any]:
    web_snippets = _search_tavily_trends(req.category, req.keyword)
    gemini_key = get_gemini_api_key()

    if gemini_key:
        try:
            from google import genai

            client = genai.Client(api_key=gemini_key)
            web_context = (
                json.dumps(web_snippets, ensure_ascii=False, indent=2)
                if web_snippets
                else "웹 검색 결과 없음 — 최신 한국 유튜브 쇼츠 알고리즘 트렌드를 바탕으로 독창적 주제 제안"
            )
            prompt = f"""
당신은 한국 유튜브 쇼츠 수익화 전문 PD입니다. 벤치마크 채널은 '지식팡팡({req.channel_url})' 같은 고조회수 일상 꿀팁·지식·꿀템 쇼츠 채널입니다.

요청 카테고리: {req.category}
추가 키워드: {req.keyword or '없음 (대중성 최우선)'}
생성 개수: {req.count}개

참고 웹 트렌드 데이터:
{web_context}

아래 규칙으로 클릭률(CTR)과 완시청률, 수익화 전환율이 극대화되는 한국어 쇼츠 주제 {req.count}개를 JSON 배열로만 반환하세요.
규칙:
1. 각 주제는 구체적인 숫자/반전/생활밀착형 호기심을 담아야 합니다.
2. 'style'은 반드시 "knowledge", "affiliate", "trivia", "story" 중 하나를 선택합니다.
3. 'viral_score'는 80~99 사이 정수입니다.
4. 'suggested_product'는 쿠팡파트너스 등 제휴 링크를 달기 좋은 관련 생활용품이 있다면 구체적으로 적고, 없으면 빈 문자열("")로 둡니다.
5. JSON 배열 외의 설명 텍스트는 출력하지 마세요.

JSON 스키마:
[
  {{
    "topic": "구체적인 쇼츠 주제 제목",
    "hook_preview": "초반 2초 시선을 확 끄는 충격/공감 훅 한 문장",
    "category": "{req.category}",
    "style": "knowledge",
    "viral_score": 94,
    "estimated_ctr": "10.8%",
    "monetization_fit": "쇼츠 광고 + 쿠팡파트너스 생활꿀템 제휴",
    "why_it_works": "시청자가 끝까지 보고 저장·공유하게 만드는 심리적 이유",
    "suggested_product": "관련 제휴 추천 상품명 또는 빈 문자열",
    "source_url": "참고 URL이 있다면 기재, 없으면 빈 문자열"
  }}
]
""".strip()

            for model_name in TEXT_MODELS:
                try:
                    resp = client.models.generate_content(model=model_name, contents=prompt)
                    raw_text = getattr(resp, "text", "") or ""
                    items = _extract_json_array(raw_text)
                    ideas: list[TrendIdea] = []
                    for item in items[: req.count]:
                        style = item.get("style", "knowledge")
                        if style not in ("knowledge", "affiliate", "trivia", "story"):
                            style = "knowledge"
                        ideas.append(
                            TrendIdea(
                                topic=str(item.get("topic", "")).strip() or "일상 생활 꿀팁",
                                hook_preview=str(item.get("hook_preview", "")).strip(),
                                category=str(item.get("category", req.category)).strip(),
                                style=style,
                                viral_score=max(60, min(99, int(item.get("viral_score", 90)))),
                                estimated_ctr=str(item.get("estimated_ctr", "9.8%")),
                                monetization_fit=str(item.get("monetization_fit", "쇼츠 광고 + 제휴")),
                                why_it_works=str(item.get("why_it_works", "")),
                                suggested_product=str(item.get("suggested_product", "")),
                                source_url=str(item.get("source_url", "")),
                            )
                        )
                    if ideas:
                        return {
                            "ok": True,
                            "source": "tavily+gemini" if web_snippets else "gemini",
                            "model": model_name,
                            "benchmark_channel": req.channel_url,
                            "ideas": [i.model_dump() for i in ideas],
                        }
                except Exception as exc:
                    print(f"[TREND RADAR] Model {model_name} failed: {exc}")
                    continue
        except Exception as exc:
            print(f"[TREND RADAR] Gemini client error: {exc}")

    # Curated fallback pool
    pool = list(CURATED_FALLBACK_IDEAS.get(req.category, []))
    for cat_items in CURATED_FALLBACK_IDEAS.values():
        for it in cat_items:
            if it not in pool:
                pool.append(it)
    if req.keyword.strip():
        kw = req.keyword.strip()
        pool.insert(
            0,
            {
                "topic": f"99%가 잘못 알고 있는 '{kw}' 제대로 활용하는 3가지 꿀팁",
                "hook_preview": f"매일 쓰는 {kw}, 아직도 이렇게 쓰고 계셨다면 손해입니다!",
                "category": req.category,
                "style": "knowledge",
                "viral_score": 94,
                "estimated_ctr": "10.5%",
                "monetization_fit": "쇼츠 광고 + 관련 상품 제휴",
                "why_it_works": "키워드 특화 반전 훅으로 높은 완시청률 유도",
                "suggested_product": f"{kw} 인기 추천템",
                "source_url": "",
            },
        )
    ideas = [TrendIdea(**item) for item in pool[: req.count]]
    return {
        "ok": True,
        "source": "curated-blueprint",
        "model": "blueprint-v1",
        "benchmark_channel": req.channel_url,
        "ideas": [i.model_dump() for i in ideas],
    }
