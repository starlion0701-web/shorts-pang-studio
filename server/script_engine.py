from __future__ import annotations

import json
import re
import uuid
from typing import Any

from config import TEXT_MODELS, get_gemini_api_key, load_runtime_settings
from models import (
    CreateScriptRequest,
    MonetizationConfig,
    SceneItem,
    SeoMetadata,
    ShortsProject,
)
from monetization import evaluate_policy_safety

STYLE_PROMPTS: dict[str, str] = {
    "knowledge": (
        "지식팡팡(@jisikpangpang) 스타일의 초고효율 일상 생활 꿀팁/상식 쇼츠: "
        "첫 2초에 충격적 반전이나 손실 회피 훅으로 시선을 고정하고, 누구나 즉시 써먹을 수 있는 3~4단계 핵심 비법을 경쾌하고 명확한 구어체(~하세요, ~합니다!)로 전달한 뒤, 저장·구독을 자연스럽게 유도합니다."
    ),
    "affiliate": (
        "고전환 생활 꿀템·쿠팡파트너스 제휴 쇼츠: "
        "일상 속 짜증나는 불편함을 첫 2초에 강하게 공감시키고, 이 꿀템이 어떻게 3초 만에 해결하는지 시각적으로 보여준 뒤, '제품 정보는 고정 댓글에서 확인하세요!'로 자연스럽게 전환을 유도합니다."
    ),
    "trivia": (
        "호기심 폭발 심리·과학·역사 팩트 쇼츠: "
        "질문형 또는 '99%가 모르는~' 훅으로 시작해 반전 팩트들을 빠른 호흡으로 전개하고, 마지막에 댓글 토론을 부르는 여운 있는 질문으로 마무리합니다."
    ),
    "story": (
        "몰입형 생활 사연·재테크 교훈 쇼츠: "
        "실제 겪을 법한 생생한 상황으로 시작해 위기→해결→핵심 교훈 순으로 짧고 강렬하게 전개합니다."
    ),
}


def _extract_json_object(text: str) -> dict[str, Any]:
    cleaned = text.strip()
    fence = re.search(r"```(?:json)?\s*(\{[\s\S]*?\})\s*```", cleaned)
    if fence:
        cleaned = fence.group(1)
    else:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end != -1 and end > start:
            cleaned = cleaned[start : end + 1]
    return json.loads(cleaned)


def _normalize_motion(val: str) -> str:
    return val if val in ("zoom_in", "zoom_out", "pan_left", "pan_right", "pulse") else "zoom_in"


def _normalize_sfx(val: str) -> str:
    return val if val in ("none", "pop", "ding", "whoosh", "boom") else "pop"


def _build_affiliate_description(base_desc: str, monetization: MonetizationConfig, hashtags: list[str]) -> str:
    parts = [base_desc.strip()]
    if monetization.enable_affiliate:
        parts.append("")
        if monetization.product_name:
            parts.append(f"🛒 영상 속 추천템: {monetization.product_name}")
        if monetization.affiliate_url:
            parts.append(f"👉 최저가 확인하기: {monetization.affiliate_url}")
        else:
            parts.append("👉 추천템 링크는 고정 댓글을 확인해 주세요!")
        parts.append(f"※ {monetization.disclosure_text}")
    if monetization.longform_funnel_cta:
        parts.append("")
        parts.append(f"📺 더 자세한 풀영상 보기: {monetization.longform_funnel_cta}")
    tag_line = " ".join(h if h.startswith("#") else f"#{h}" for h in hashtags)
    if "#Shorts" not in tag_line and "#쇼츠" not in tag_line:
        tag_line = f"#Shorts #쇼츠 {tag_line}".strip()
    parts.append("")
    parts.append(tag_line)
    return "\n".join(parts).strip()


def _build_fallback_project(
    project_id: str,
    req: CreateScriptRequest,
    settings: dict[str, Any],
    monetization: MonetizationConfig,
) -> ShortsProject:
    channel = req.channel_name or settings["channel_name"]
    topic = req.topic.strip()
    short_title = topic[:16] + ("..." if len(topic) > 16 else "")
    scenes_data = [
        {
            "role": "hook",
            "narration": f"아직도 {topic}, 그냥 넘기고 계셨나요? 지금 바로 확인 안 하면 진짜 손해입니다!",
            "subtitle": f"아직도 모르는\n{short_title} 비밀!",
            "highlight_words": ["진짜 손해", "비밀"],
            "image_prompt": f"Dramatic vibrant 3D editorial illustration about {topic}, glowing spotlight, surprise emotion, clean modern Korean lifestyle aesthetic, vertical 9:16 composition, no text",
            "motion_effect": "zoom_in",
            "sfx_cue": "boom",
        },
        {
            "role": "body",
            "narration": "대부분의 사람들이 습관처럼 잘못 알고 있는 첫 번째 핵심부터 바로 짚어드릴게요.",
            "subtitle": "99%가 실수하는\n첫 번째 습관!",
            "highlight_words": ["99%", "첫 번째"],
            "image_prompt": f"Clean crisp close-up lifestyle scene illustrating common mistake related to {topic}, bright studio lighting, high contrast, vertical 9:16, no text",
            "motion_effect": "pan_left",
            "sfx_cue": "whoosh",
        },
        {
            "role": "body",
            "narration": "해결 방법은 놀라울 정도로 간단합니다. 집에 있는 것만으로 딱 10초면 완전히 달라져요.",
            "subtitle": "딱 10초면 끝!\n초간단 해결 비법",
            "highlight_words": ["10초", "해결 비법"],
            "image_prompt": f"Clever step-by-step demonstration of smart life hack for {topic}, crisp bright Korean apartment background, cinematic lighting, vertical 9:16, no text",
            "motion_effect": "zoom_out",
            "sfx_cue": "ding",
        },
        {
            "role": "body",
            "narration": "특히 이 포인트를 기억해 두시면 시간도 아끼고 매달 나가는 생활비까지 확 줄일 수 있습니다.",
            "subtitle": "시간·생활비\n한 번에 아끼는 꿀팁!",
            "highlight_words": ["생활비", "꿀팁"],
            "image_prompt": f"Sparkling clean finished result showing time and money saved from {topic}, warm optimistic golden lighting, sleek editorial photo style, vertical 9:16, no text",
            "motion_effect": "pan_right",
            "sfx_cue": "pop",
        },
        {
            "role": "twist",
            "narration": "전문가들도 실제로 매일 실천하는 방법이라 한 번만 써보면 절대 예전으로 못 돌아갑니다.",
            "subtitle": "한 번 쓰면\n평생 써먹는 노하우!",
            "highlight_words": ["평생", "노하우"],
            "image_prompt": f"Satisfying before and after visual metaphor of {topic}, ultra sharp 3D render style, lively accent colors, vertical 9:16, no text",
            "motion_effect": "zoom_in",
            "sfx_cue": "ding",
        },
        {
            "role": "cta",
            "narration": (
                "관련 꿀템 정보는 고정 댓글에 정리해 두었으니 꼭 확인하시고, 좋아요와 구독으로 매일 유용한 지식 받아가세요!"
                if monetization.enable_affiliate
                else "까먹기 전에 지금 저장해 두시고, 구독 누르시면 매일 1분 생활 꿀팁이 팡팡 터집니다!"
            ),
            "subtitle": (
                "꿀템 정보는 고정댓글!\n구독하고 꿀팁 받아가세요"
                if monetization.enable_affiliate
                else "지금 저장 필수!\n구독하고 매일 꿀팁 받기"
            ),
            "highlight_words": ["고정댓글", "저장 필수", "구독"],
            "image_prompt": "Vibrant celebratory studio background with glowing golden lightbulb and sparkles, modern Korean YouTube creator aesthetic, vertical 9:16, no text",
            "motion_effect": "pulse",
            "sfx_cue": "pop",
        },
    ]

    scenes = [
        SceneItem(
            index=idx,
            role=item["role"],
            narration=item["narration"],
            subtitle=item["subtitle"],
            highlight_words=item["highlight_words"],
            image_prompt=item["image_prompt"],
            motion_effect=item["motion_effect"],
            sfx_cue=item["sfx_cue"],
            duration_sec=4.5,
        )
        for idx, item in enumerate(scenes_data[: req.scene_count])
    ]

    hashtags = ["#Shorts", "#쇼츠", "#지식팡팡", f"#{req.category.replace(' ', '')}", "#생활꿀팁", "#유용한정보"]
    pinned = (
        f"🔥 영상 속 추천템 확인하기 👉 {monetization.affiliate_url or '(여기에 제휴 링크 입력)'}\n"
        f"※ {monetization.disclosure_text}"
        if monetization.enable_affiliate
        else f"💡 오늘 '{topic}' 꿀팁, 이미 알고 계셨나요? 여러분만의 생활 꿀팁도 댓글로 공유해 주세요!"
    )
    seo = SeoMetadata(
        title=f"99%가 모르는 {topic} 10초 해결법 #Shorts",
        alt_titles=[
            f"지금 당장 따라해야 하는 {topic} 꿀팁!",
            f"알아두면 평생 써먹는 {topic}의 비밀",
        ],
        description=_build_affiliate_description(
            f"일상에서 바로 써먹는 '{topic}' 핵심 노하우를 30초 만에 정리해 드립니다.\n도움이 되셨다면 좋아요와 구독 부탁드려요!",
            monetization,
            hashtags,
        ),
        hashtags=hashtags,
        tags=[req.category, "생활꿀팁", "지식팡팡", "쇼츠", "일상정보", "생활노하우", topic[:25]],
        pinned_comment=pinned,
        engagement_comment="여러분은 이 방법 알고 계셨나요? 1번 알고 있었다 / 2번 처음 알았다 댓글로 남겨주세요!",
        thumbnail_hook="모르면 진짜 손해!",
        category_id="26" if req.style == "affiliate" else "27",
    )

    project = ShortsProject(
        id=project_id,
        topic=topic,
        category=req.category,
        style=req.style,
        channel_name=channel,
        top_banner_line1="99%가 몰랐던 생활 비밀",
        top_banner_line2=short_title,
        voice=req.voice or settings["default_voice"],
        tts_rate=req.tts_rate or settings["default_tts_rate"],
        bgm_mood=req.bgm_mood or settings["default_bgm_mood"],
        subtitle_theme=req.subtitle_theme or settings["default_subtitle_theme"],
        scenes=scenes,
        seo=seo,
        monetization=monetization,
        status="script_ready",
        progress=20,
        progress_message="대본 및 수익화 메타데이터 생성 완료",
    )
    project.policy_check = evaluate_policy_safety(project)
    return project


def generate_viral_script(req: CreateScriptRequest) -> ShortsProject:
    settings = load_runtime_settings()
    project_id = f"sp_{uuid.uuid4().hex[:10]}"
    channel = req.channel_name or settings["channel_name"]
    monetization = MonetizationConfig(
        enable_affiliate=req.enable_affiliate,
        product_name=req.product_name.strip(),
        affiliate_url=(req.affiliate_url or settings.get("default_affiliate_url", "")).strip(),
        disclosure_text=settings.get(
            "affiliate_disclosure",
            "이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.",
        ),
        longform_funnel_cta=req.longform_funnel_cta.strip(),
    )

    api_key = get_gemini_api_key()
    if not api_key:
        return _build_fallback_project(project_id, req, settings, monetization)

    style_guide = STYLE_PROMPTS.get(req.style, STYLE_PROMPTS["knowledge"])
    affiliate_instruction = (
        f"제휴 마케팅 활성화됨! 추천 상품: '{monetization.product_name or req.topic + ' 관련 꿀템'}'. "
        f"마지막 씬 나레이션과 고정 댓글에 자연스럽게 '고정 댓글에서 확인하세요' CTA를 포함하세요."
        if monetization.enable_affiliate
        else "일반 지식/정보 수익화 모드입니다. 마지막 씬에서 '저장·구독·댓글 참여'를 자연스럽게 유도하세요."
    )

    prompt = f"""
당신은 구독자 50만 명을 키운 한국 유튜브 쇼츠(Shorts) 전문 작가 겸 수익화 PD입니다.
채널명: {channel}
주제: {req.topic}
카테고리: {req.category}
제작 스타일: {style_guide}
장면(씬) 개수: 정확히 {req.scene_count}개 (전체 30~45초 쇼츠 분량)
수익화 지침: {affiliate_instruction}

다음 규칙을 반드시 지켜 순수 JSON 객체 하나만 출력하세요:
1. top_banner_line1 (최대 14자): 상단 고정 배너 첫째 줄 (강렬한 호기심 문구, 흰색 표시)
2. top_banner_line2 (최대 14자): 상단 고정 배너 둘째 줄 (핵심 키워드/임팩트, 노란색 강조 표시)
3. 각 씬의 narration은 실제 한국어 TTS가 읽었을 때 자연스럽고 생동감 넘치는 구어체 1~2문장(35~65자)으로 작성하세요. 구체적 수치·이유·실천법을 꼭 넣으세요.
4. 각 씬의 subtitle은 화면 하단에 띄울 간결한 2줄 자막('\\n'으로 줄바꿈, 각 줄 12자 이내)으로 작성하세요.
5. highlight_words는 해당 subtitle 안에서 노란색/형광색으로 강조할 핵심 단어 1~2개 리스트입니다.
6. image_prompt는 AI 이미지 생성기가 9:16 세로형 고퀄리티 일러스트/실사풍 장면을 그릴 수 있도록 영어로 구체적으로 작성하되, 반드시 "vertical 9:16, ultra detailed, vibrant cinematic lighting, no text, no letters, no watermark"를 포함하세요.
7. motion_effect는 "zoom_in", "zoom_out", "pan_left", "pan_right", "pulse" 중 다양하게 배분하세요.
8. sfx_cue는 "boom", "whoosh", "ding", "pop", "none" 중 장면에 맞게 선택하세요 (첫 씬은 boom 또는 whoosh 추천).
9. JSON 외의 마크다운 해설이나 인사말을 절대 붙이지 마세요.

JSON 스키마:
{{
  "top_banner_line1": "냉장고 전기세 줄이는",
  "top_banner_line2": "A4용지 1초 점검법!",
  "scenes": [
    {{
      "role": "hook",
      "narration": "...",
      "subtitle": "첫째줄\\n둘째줄",
      "highlight_words": ["강조단어"],
      "image_prompt": "English detailed visual prompt, vertical 9:16, vibrant cinematic lighting, no text, no letters, no watermark",
      "motion_effect": "zoom_in",
      "sfx_cue": "boom"
    }}
  ],
  "seo": {{
    "title": "클릭률 높은 메인 제목 (55자 이내, #Shorts 포함)",
    "alt_titles": ["대안 제목 1", "대안 제목 2"],
    "description": "핵심 요약 3줄 설명",
    "hashtags": ["#Shorts", "#지식팡팡", "#생활꿀팁", "#꿀팁", "#상식"],
    "tags": ["태그1", "태그2", "태그3", "태그4", "태그5", "태그6", "태그7", "태그8"],
    "pinned_comment": "고정 댓글 문구 (제휴 활성화 시 링크 자리와 CTA 포함)",
    "engagement_comment": "댓글 참여 유도 질문",
    "thumbnail_hook": "썸네일 굵은 짧은 문구 (8자 이내)"
  }}
}}
""".strip()

    try:
        from google import genai

        client = genai.Client(api_key=api_key)
        for model_name in TEXT_MODELS:
            try:
                resp = client.models.generate_content(model=model_name, contents=prompt)
                raw = getattr(resp, "text", "") or ""
                parsed = _extract_json_object(raw)

                raw_scenes = parsed.get("scenes", [])
                if not raw_scenes:
                    continue

                scenes: list[SceneItem] = []
                for idx, sc in enumerate(raw_scenes[: req.scene_count]):
                    role = str(sc.get("role", "hook" if idx == 0 else "cta" if idx == len(raw_scenes) - 1 else "body"))
                    scenes.append(
                        SceneItem(
                            index=idx,
                            role=role,
                            narration=str(sc.get("narration", "")).strip(),
                            subtitle=str(sc.get("subtitle", "")).strip() or str(sc.get("narration", ""))[:24],
                            highlight_words=[str(w) for w in sc.get("highlight_words", []) if str(w).strip()][:3],
                            image_prompt=str(sc.get("image_prompt", "")).strip(),
                            motion_effect=_normalize_motion(str(sc.get("motion_effect", "zoom_in"))),
                            sfx_cue=_normalize_sfx(str(sc.get("sfx_cue", "pop"))),
                            duration_sec=4.5,
                        )
                    )

                seo_raw = parsed.get("seo", {})
                hashtags = [str(h).strip() for h in seo_raw.get("hashtags", []) if str(h).strip()] or [
                    "#Shorts",
                    "#지식팡팡",
                    "#생활꿀팁",
                ]
                pinned = str(seo_raw.get("pinned_comment", "")).strip()
                if monetization.enable_affiliate:
                    if monetization.affiliate_url and monetization.affiliate_url not in pinned:
                        pinned = f"{pinned}\n👉 바로 확인하기: {monetization.affiliate_url}".strip()
                    if "수수료" not in pinned:
                        pinned = f"{pinned}\n※ {monetization.disclosure_text}".strip()

                seo = SeoMetadata(
                    title=str(seo_raw.get("title", f"{req.topic} #Shorts")).strip()[:95],
                    alt_titles=[str(t).strip() for t in seo_raw.get("alt_titles", []) if str(t).strip()][:3],
                    description=_build_affiliate_description(
                        str(seo_raw.get("description", req.topic)),
                        monetization,
                        hashtags,
                    ),
                    hashtags=hashtags[:10],
                    tags=[str(t).strip() for t in seo_raw.get("tags", []) if str(t).strip()][:15],
                    pinned_comment=pinned,
                    engagement_comment=str(seo_raw.get("engagement_comment", "")).strip(),
                    thumbnail_hook=str(seo_raw.get("thumbnail_hook", "모르면 손해!")).strip()[:16],
                    category_id="26" if req.style == "affiliate" else "27",
                )

                project = ShortsProject(
                    id=project_id,
                    topic=req.topic.strip(),
                    category=req.category,
                    style=req.style,
                    channel_name=channel,
                    top_banner_line1=str(parsed.get("top_banner_line1", req.category)).strip()[:22],
                    top_banner_line2=str(parsed.get("top_banner_line2", req.topic[:16])).strip()[:22],
                    voice=req.voice or settings["default_voice"],
                    tts_rate=req.tts_rate or settings["default_tts_rate"],
                    bgm_mood=req.bgm_mood or settings["default_bgm_mood"],
                    subtitle_theme=req.subtitle_theme or settings["default_subtitle_theme"],
                    scenes=scenes,
                    seo=seo,
                    monetization=monetization,
                    status="script_ready",
                    progress=20,
                    progress_message=f"Gemini ({model_name}) 대본·SEO·수익화 패키지 생성 완료",
                )
                project.policy_check = evaluate_policy_safety(project)
                return project
            except Exception as exc:
                print(f"[SCRIPT ENGINE] Model {model_name} failed: {exc}")
                continue
    except Exception as exc:
        print(f"[SCRIPT ENGINE] Gemini client error: {exc}")

    return _build_fallback_project(project_id, req, settings, monetization)
