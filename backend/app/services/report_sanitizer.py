from __future__ import annotations

import re
from collections.abc import Sequence

from app.schemas.report import NoteCard, ReportPayload
from app.services.text_utils import contains_cjk, dedupe_list, normalize_text, safe_truncate

FOLLOWUP_NOISE_PATTERNS = (
    re.compile(r'(?:本轮追问重点补强|同时补足|已根据追问补强)\s*[:：]\s*.*$', flags=re.IGNORECASE),
    re.compile(r'优先补充与[“"].+?[”"]直接相关的使用场景和判断点[。.!?]?', flags=re.IGNORECASE),
    re.compile(r'优先补充与.+?直接相关的使用场景和判断点[。.!?]?', flags=re.IGNORECASE),
)
PIPE_SPLIT_PATTERN = re.compile(r'\s*[|｜丨]+\s*')
INSTRUCTION_STARTERS = (
    '改成',
    '改为',
    '改下',
    '改一下',
    '修改',
    '修改后',
    '给我',
    '帮我',
    '补一下',
    '补充',
    '输出',
    '重写',
    '改写',
    '优先',
    '请给',
    '请补',
    '再给',
)
INSTRUCTION_PHRASES = (
    '本轮追问重点补强',
    '同时补足',
    '已根据追问补强',
    '直接相关的使用场景和判断点',
    '修改后的符合',
    '适合抖音带货视频的标题',
    '符合抖音场景的标题',
)


def sanitize_report_payload(report: ReportPayload, campaign: dict[str, str], hotspots: Sequence[str]) -> ReportPayload:
    summary = _clean_sentence(report.summary)
    if not summary:
        summary = f"{campaign.get('product_name', '这款产品')} 更适合从具体痛点和真实场景切入，再逐步展开成可执行的小红书种草方案。"

    content_angles = _dedupe_angles(report.content_angles)
    note_cards = [_repair_note_card(card, campaign, hotspots, index) for index, card in enumerate(report.note_cards)]

    risk_notes = dedupe_list(_clean_sentence(item) for item in report.risk_notes if _clean_sentence(item))
    if not risk_notes:
        risk_notes = [
            '避免绝对化功效表述和医疗化暗示。',
            '优先使用真实场景和肤感证据，而不是泛泛口号。',
        ]
    else:
        for extra in (
            '避免绝对化功效表述和医疗化暗示。',
            '内容表达持续对准目标人群和营销目标，不要写成泛人群广告。',
        ):
            if extra not in risk_notes:
                risk_notes.append(extra)

    title_candidates = dedupe_list(_clean_title_candidate(item) for item in report.title_candidates if _clean_title_candidate(item))
    if not title_candidates:
        title_candidates = [card.title for card in note_cards]

    hotspots_clean = dedupe_list(list(report.hotspots) or list(hotspots))
    audience_insights = dedupe_list(_clean_sentence(item) for item in report.audience_insights if _clean_sentence(item))[:5]
    review_notes = dedupe_list(_clean_sentence(item) for item in report.review_notes if _clean_sentence(item))[:6]
    low_score_reasons = dedupe_list(_clean_sentence(item) for item in report.low_score_reasons if _clean_sentence(item))[:6]
    context_snapshot = _clean_sentence(report.context_snapshot)
    if not context_snapshot:
        context_snapshot = (
            f"品牌：{campaign.get('brand_name', '-')}。产品：{campaign.get('product_name', '-')}。"
            f"人群：{campaign.get('target_audience', '-')}。目标：{campaign.get('marketing_goal', '-')}。"
        )
    context_snapshot = safe_truncate(context_snapshot, 220)

    return report.model_copy(
        update={
            'summary': summary,
            'audience_insights': audience_insights,
            'content_angles': content_angles[:4],
            'title_candidates': title_candidates[:8],
            'note_cards': note_cards[:4],
            'risk_notes': risk_notes[:5],
            'hotspots': hotspots_clean[:6],
            'review_notes': review_notes,
            'low_score_reasons': low_score_reasons,
            'context_snapshot': context_snapshot,
        }
    )


def _repair_note_card(card: NoteCard, campaign: dict[str, str], hotspots: Sequence[str], index: int) -> NoteCard:
    title = _strengthen_title(_clean_title_candidate(card.title), campaign, index)
    hook = _strengthen_hook(_clean_hook(card.hook), campaign, hotspots)
    outline = _repair_outline(card.outline, campaign)
    call_to_action = _clean_sentence(card.call_to_action) or _default_call_to_action(campaign)
    return card.model_copy(
        update={
            'title': title,
            'hook': hook,
            'outline': outline,
            'call_to_action': call_to_action,
        }
    )


def _repair_outline(outline: Sequence[str], campaign: dict[str, str]) -> list[str]:
    cleaned = dedupe_list(_clean_outline_item(item) for item in outline if _clean_outline_item(item))
    fallback_points = [
        f"先讲 {campaign.get('target_audience', '目标人群')} 当下最在意的具体问题。",
        f"再把 {campaign.get('core_selling_points', campaign.get('product_name', '核心卖点'))} 放进可感知的场景里。",
        '补一个对比点或体验点，让理由更可信。',
        '结尾用更轻的收藏、评论或私信动作收口。',
    ]
    for item in fallback_points:
        if len(cleaned) >= 4:
            break
        if item not in cleaned:
            cleaned.append(item)
    return cleaned[:5]


def _dedupe_angles(angles: Sequence) -> list:
    unique = []
    seen: set[str] = set()
    for angle in angles:
        angle_text = _clean_sentence(getattr(angle, 'angle', ''))
        key = angle_text.lower()
        if not key or key in seen:
            continue
        seen.add(key)
        rationale = _clean_sentence(getattr(angle, 'rationale', ''))
        talking_points = dedupe_list(_clean_outline_item(item) for item in getattr(angle, 'talking_points', []) if _clean_outline_item(item))
        if len(talking_points) < 3:
            for extra in (
                '明确这一角度对应的具体痛点。',
                '补一个可被感知的使用场景和信任理由。',
                '说明用户为什么会在这个时间点被打动。',
            ):
                if len(talking_points) >= 3:
                    break
                if extra not in talking_points:
                    talking_points.append(extra)
        unique.append(angle.model_copy(update={'angle': angle_text, 'rationale': rationale, 'talking_points': talking_points[:4]}))
    return unique


def _clean_title_candidate(value: str) -> str:
    cleaned = _strip_followup_noise(value)
    if not cleaned:
        return ''
    segments = [normalize_text(item) for item in PIPE_SPLIT_PATTERN.split(cleaned) if normalize_text(item)]
    if segments:
        kept = [item for item in segments if not _is_instruction_like(item)]
        if kept:
            cleaned = '｜'.join(kept)
        elif not _is_instruction_like(segments[-1]):
            cleaned = segments[-1]
        else:
            cleaned = ''
    return normalize_text(cleaned)


def _clean_hook(value: str) -> str:
    cleaned = _strip_followup_noise(value)
    if not cleaned:
        return ''
    segments = [normalize_text(item) for item in PIPE_SPLIT_PATTERN.split(cleaned) if normalize_text(item)]
    if len(segments) > 1:
        kept = [item for item in segments if not _is_instruction_like(item)]
        if kept:
            cleaned = '，'.join(kept)
    return '' if _is_instruction_like(cleaned) else normalize_text(cleaned)


def _clean_outline_item(value: str) -> str:
    cleaned = _strip_followup_noise(value)
    if not cleaned or _is_instruction_like(cleaned):
        return ''
    return normalize_text(cleaned)


def _clean_sentence(value: str) -> str:
    cleaned = _strip_followup_noise(value)
    if not cleaned:
        return ''
    segments = [normalize_text(item) for item in PIPE_SPLIT_PATTERN.split(cleaned) if normalize_text(item)]
    if len(segments) > 1:
        kept = [item for item in segments if not _is_instruction_like(item)]
        if kept:
            cleaned = '，'.join(kept)
    return '' if _is_instruction_like(cleaned) else normalize_text(cleaned)


def _strip_followup_noise(value: str) -> str:
    cleaned = normalize_text(value)
    if not cleaned:
        return ''
    previous = None
    while cleaned and cleaned != previous:
        previous = cleaned
        for pattern in FOLLOWUP_NOISE_PATTERNS:
            cleaned = pattern.sub('', cleaned).strip(' ，,；;|｜')
    return normalize_text(cleaned)


def _is_instruction_like(value: str) -> bool:
    text = normalize_text(value)
    if not text:
        return False
    lower = text.lower()
    if any(lower.startswith(prefix) for prefix in INSTRUCTION_STARTERS):
        return True
    if any(phrase in text for phrase in INSTRUCTION_PHRASES):
        return True
    if '标题' in text and any(token in text for token in ('给我', '补', '改', '输出', '修改后', '符合', '带货视频')):
        return True
    if '输出' in text and any(token in text for token in ('场景', '标题', '改成', '修改', '补一下')):
        return True
    if '使用场景和判断点' in text and ('优先补充' in text or '直接相关' in text):
        return True
    return False


def _strengthen_title(title: str, campaign: dict[str, str], index: int) -> str:
    base = normalize_text(title) or campaign.get('product_name', '选题角度')
    product_name = campaign.get('product_name', '').strip()
    if product_name and product_name not in base and len(base) < 42:
        base = f'{product_name}｜{base}'
    if len(base) < 10:
        base = f'{base} · 角度 {index + 1}'
    return base


def _strengthen_hook(hook: str, campaign: dict[str, str], hotspots: Sequence[str]) -> str:
    base = normalize_text(hook)
    audience = campaign.get('target_audience', '目标人群').strip()
    scene_hint = next((item for item in hotspots if item), '') or campaign.get('notes', '').strip()
    if not base:
        base = f'先回答 {audience} 在尝试这款产品前最真实的那个问题。'
    if len(base) < 18:
        suffix = f' 记得把场景拉回到“{scene_hint}”。' if scene_hint else ' 记得把场景和痛点说具体。'
        base = f'{base}{suffix}'
    return base


def _default_call_to_action(campaign: dict[str, str]) -> str:
    if contains_cjk(' '.join(campaign.values())):
        return '引导用户留言自己的肤质、通勤环境或当前困扰，再进一步给出更适配的建议。'
    return 'Invite the audience to comment with skin type, routine, or concern for a more tailored suggestion.'
