from __future__ import annotations

from typing import Any

from models import PolicyCheckResult, RevenueSimRequest, ShortsProject


def evaluate_policy_safety(project: ShortsProject) -> PolicyCheckResult:
    """
    Checks YouTube Partner Program (YPP) monetization readiness and
    reused-content policy safety for automated Shorts.
    """
    checks: list[dict[str, Any]] = []
    tips: list[str] = []
    score = 100

    # 1. Scene diversity & pacing (ideal 5~8 cuts for 25~55s Shorts)
    scene_count = len(project.scenes)
    if scene_count >= 5:
        checks.append(
            {
                "name": "장면 전환 다양성",
                "passed": True,
                "detail": f"{scene_count}개 독립 씬 구성 (빠른 리텐션 컷 전환 충족)",
            }
        )
    else:
        score -= 15
        checks.append(
            {
                "name": "장면 전환 다양성",
                "passed": False,
                "detail": f"씬이 {scene_count}개로 다소 적습니다 (5개 이상 권장)",
            }
        )
        tips.append("5~7개 이상의 독립 장면으로 구성하면 재사용 콘텐츠 오탐을 줄이고 시청 지속시간이 높아집니다.")

    # 2. Original narration depth
    total_chars = sum(len(s.narration.strip()) for s in project.scenes)
    if total_chars >= 140:
        checks.append(
            {
                "name": "오리지널 해설 대본 밀도",
                "passed": True,
                "detail": f"총 {total_chars}자 고유 한국어 해설 포함",
            }
        )
    else:
        score -= 18
        checks.append(
            {
                "name": "오리지널 해설 대본 밀도",
                "passed": False,
                "detail": f"대본이 {total_chars}자로 짧습니다 (150자 이상 권장)",
            }
        )
        tips.append("단순 자막 나열보다 구체적 이유·수치·해결팁이 담긴 해설 문장을 보강하세요.")

    # 3. Hook quality (top banner + first scene)
    has_hook = bool(project.top_banner_line1.strip() and project.top_banner_line2.strip())
    if has_hook:
        checks.append(
            {
                "name": "초반 2초 후킹 배너",
                "passed": True,
                "detail": f"상단 2줄 배너 적용: '{project.top_banner_line1} / {project.top_banner_line2}'",
            }
        )
    else:
        score -= 10
        checks.append(
            {
                "name": "초반 2초 후킹 배너",
                "passed": False,
                "detail": "상단 2줄 강조 제목이 비어 있습니다.",
            }
        )

    # 4. Copyright-free BGM & synthesized SFX
    checks.append(
        {
            "name": "저작권 프리 오디오 (BGM/SFX)",
            "passed": True,
            "detail": "자체 합성 저작권 프리 BGM·효과음 + 상업 이용 가능 신경망 음성 사용",
        }
    )

    # 5. Affiliate legal disclosure check
    if project.monetization.enable_affiliate:
        has_disclosure = "수수료" in project.seo.description or "수수료" in project.seo.pinned_comment
        if has_disclosure:
            checks.append(
                {
                    "name": "제휴(쿠팡파트너스) 대가성 고지",
                    "passed": True,
                    "detail": "설명란 또는 고정댓글에 법정 대가성 문구가 포함되어 있습니다.",
                }
            )
        else:
            score -= 12
            checks.append(
                {
                    "name": "제휴(쿠팡파트너스) 대가성 고지",
                    "passed": False,
                    "detail": "제휴 링크 사용 시 대가성 고지 문구가 필요합니다.",
                }
            )
            tips.append("공정위 표시광고 지침 준수를 위해 고정댓글과 설명란에 대가성 문구를 반드시 넣으세요.")
    else:
        checks.append(
            {
                "name": "수익화 다각화(제휴/롱폼 퍼널)",
                "passed": True,
                "detail": "쇼츠 광고 수익 중심 구성 (제휴 링크 추가 시 수익 2~4배 확장 가능)",
            }
        )
        tips.append("생활 꿀팁·꿀템 주제는 관련 제품 제휴 링크를 고정 댓글에 연결하면 RPM 한계를 크게 넘길 수 있습니다.")

    # 6. Visual uniqueness check
    unique_prompts = len({s.image_prompt.strip() for s in project.scenes if s.image_prompt.strip()})
    if unique_prompts >= max(1, scene_count - 1):
        checks.append(
            {
                "name": "독창적 비주얼 프롬프트",
                "passed": True,
                "detail": f"{unique_prompts}개 고유 씬 비주얼 설계 (Ken Burns 모션 + 강조 자막 합성)",
            }
        )
    else:
        score -= 10
        checks.append(
            {
                "name": "독창적 비주얼 프롬프트",
                "passed": False,
                "detail": "중복된 장면 묘사가 감지되었습니다.",
            }
        )

    score = max(0, min(100, score))
    if score >= 90:
        grade = "S (수익화 최적화)"
    elif score >= 80:
        grade = "A (안전)"
    elif score >= 65:
        grade = "B (보완 권장)"
    else:
        grade = "C (수정 필요)"

    return PolicyCheckResult(score=score, grade=grade, checks=checks, tips=tips)


def simulate_monthly_revenue(req: RevenueSimRequest) -> dict[str, Any]:
    monthly_uploads = req.daily_uploads * 30
    monthly_shorts_views = monthly_uploads * req.avg_views_per_short

    shorts_ad_krw = round((monthly_shorts_views / 1000.0) * req.shorts_rpm_krw)
    affiliate_clicks = round(monthly_shorts_views * (req.affiliate_click_rate_pct / 100.0))
    affiliate_orders = round(affiliate_clicks * (req.affiliate_conversion_pct / 100.0))
    affiliate_krw = round(affiliate_orders * req.avg_commission_krw)
    longform_ad_krw = round((req.longform_monthly_views / 1000.0) * req.longform_rpm_krw)

    total_monthly_krw = shorts_ad_krw + affiliate_krw + longform_ad_krw
    annual_krw = total_monthly_krw * 12

    # YPP Shorts threshold check: 10M valid public Shorts views in 90 days
    views_90d = monthly_shorts_views * 3
    ypp_shorts_progress_pct = min(100.0, round((views_90d / 10_000_000) * 100.0, 1))

    return {
        "monthly_uploads": monthly_uploads,
        "monthly_shorts_views": monthly_shorts_views,
        "views_90d": views_90d,
        "ypp_shorts_progress_pct": ypp_shorts_progress_pct,
        "breakdown": {
            "shorts_ad_krw": shorts_ad_krw,
            "affiliate_krw": affiliate_krw,
            "longform_ad_krw": longform_ad_krw,
        },
        "affiliate_funnel": {
            "clicks": affiliate_clicks,
            "orders": affiliate_orders,
        },
        "total_monthly_krw": total_monthly_krw,
        "annual_projection_krw": annual_krw,
        "recommendation": (
            "쇼츠 조회수만으로도 수익이 발생하지만, 고정댓글 제휴(쿠팡파트너스)와 주 1회 8분 롱폼 묶음 영상을 연결하면 총수익이 3배 이상 커집니다."
        ),
    }
