from __future__ import annotations

import io
import json
from dataclasses import dataclass
from html import escape
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from app.schemas.report import NoteCard, ReportPayload
from app.services.agent import render_report_markdown


SECTION_SUMMARY = "\u4e00\u53e5\u8bdd\u7ed3\u8bba"
SECTION_AUDIENCE = "\u4eba\u7fa4\u6d1e\u5bdf"
SECTION_ANGLES = "\u5185\u5bb9\u5207\u53e3"
SECTION_TITLES = "\u6807\u9898\u5019\u9009"
SECTION_CARDS = "\u7b14\u8bb0\u5361"
SECTION_SCHEDULE = "\u53d1\u5e03\u8282\u594f"
SECTION_RISKS = "\u98ce\u9669\u63d0\u9192"
SECTION_EXECUTION = "\u7ed9\u8fd0\u8425\u7684\u6267\u884c\u5efa\u8bae"
SECTION_SCORE = "\u7efc\u5408\u5206"
SECTION_VERSION = "\u7248\u672c"
LABEL_BRAND = "\u54c1\u724c"
LABEL_PRODUCT = "\u4ea7\u54c1"
LABEL_HOOK = "\u5f00\u573a\u94a9\u5b50"
LABEL_CTA = "CTA"
EMPTY_FALLBACK = "\u6682\u65e0\u5185\u5bb9"
RISK_FALLBACK = "\u6682\u65e0\u8865\u5145\u98ce\u9669\u63d0\u9192\u3002"
EXECUTION_SUGGESTIONS = (
    "\u5148\u9009 1-2 \u5f20\u5206\u6570\u6700\u9ad8\u7684\u7b14\u8bb0\u5361\u8fdb\u884c\u6295\u653e\u9a8c\u8bc1\u3002",
    "\u6807\u9898\u5efa\u8bae\u642d\u914d A/B \u7248\u672c\uff0c\u5bf9\u6bd4\u70b9\u51fb\u548c\u6536\u85cf\u8868\u73b0\u3002",
    "\u8bc1\u636e\u6bb5\u843d\u4f18\u5148\u4fdd\u7559\u5728\u5907\u6ce8\u533a\uff0c\u65b9\u4fbf\u590d\u6838\u548c\u4e8c\u6b21\u6539\u5199\u3002",
)


@dataclass
class ExportArtifact:
    file_name: str
    content_type: str
    data: bytes


class ReportExportService:
    def export(
        self,
        *,
        title: str,
        payload: ReportPayload,
        summary_markdown: str,
        format_name: str,
        brand_name: str | None = None,
        product_name: str | None = None,
    ) -> ExportArtifact:
        format_key = format_name.lower()
        if format_key == "json":
            return self._export_json(title, payload)
        if format_key in {"md", "markdown"}:
            markdown = summary_markdown or render_report_markdown(payload)
            return self._export_markdown(title, markdown)
        if format_key == "pdf":
            return self._export_pdf(title, payload, brand_name=brand_name, product_name=product_name)
        if format_key in {"brief", "onepage"}:
            return self._export_brief(title, payload, brand_name=brand_name, product_name=product_name)
        raise ValueError(f"Unsupported export format: {format_name}")

    def _export_json(self, title: str, payload: ReportPayload) -> ExportArtifact:
        body = json.dumps(
            {
                "title": title,
                "payload": payload.model_dump(mode="json"),
            },
            ensure_ascii=False,
            indent=2,
        ).encode("utf-8")
        return ExportArtifact(
            file_name=f"{self._safe_name(title)}.json",
            content_type="application/json",
            data=body,
        )

    def _export_markdown(self, title: str, markdown: str) -> ExportArtifact:
        body = (markdown or "").strip()
        if title not in body:
            body = f"# {title}\n\n{body or EMPTY_FALLBACK}"
        elif not body.lstrip().startswith("#"):
            body = f"# {title}\n\n{body}"
        body = body.rstrip() + "\n"
        return ExportArtifact(
            file_name=f"{self._safe_name(title)}.md",
            content_type="text/markdown; charset=utf-8",
            data=body.encode("utf-8"),
        )

    def _export_pdf(
        self,
        title: str,
        payload: ReportPayload,
        *,
        brand_name: str | None,
        product_name: str | None,
    ) -> ExportArtifact:
        blocks = self._build_pdf_blocks(title, payload, brand_name=brand_name, product_name=product_name)
        pages = self._render_pdf_pages(blocks)
        buffer = io.BytesIO()
        pages[0].save(buffer, format="PDF", save_all=True, append_images=pages[1:])
        return ExportArtifact(
            file_name=f"{self._safe_name(title)}.pdf",
            content_type="application/pdf",
            data=buffer.getvalue(),
        )

    def _export_brief(
        self,
        title: str,
        payload: ReportPayload,
        *,
        brand_name: str | None,
        product_name: str | None,
    ) -> ExportArtifact:
        html = self._build_brief_html(title, payload, brand_name=brand_name, product_name=product_name)
        return ExportArtifact(
            file_name=f"{self._safe_name(title)}-one-page.html",
            content_type="text/html; charset=utf-8",
            data=html.encode("utf-8"),
        )

    def _build_pdf_blocks(
        self,
        title: str,
        payload: ReportPayload,
        *,
        brand_name: str | None,
        product_name: str | None,
    ) -> list[tuple[str, str]]:
        blocks: list[tuple[str, str]] = [("title", title)]
        meta_parts = []
        if brand_name:
            meta_parts.append(f"{LABEL_BRAND}: {brand_name}")
        if product_name:
            meta_parts.append(f"{LABEL_PRODUCT}: {product_name}")
        meta_parts.append(f"{SECTION_VERSION}: V{payload.version}")
        blocks.append(("meta", "  |  ".join(meta_parts)))

        blocks.extend(
            [
                ("section", SECTION_SUMMARY),
                ("body", payload.summary or EMPTY_FALLBACK),
                ("section", SECTION_AUDIENCE),
            ]
        )
        audience_items = payload.audience_insights[:4] or [EMPTY_FALLBACK]
        blocks.extend(("bullet", item) for item in audience_items)

        blocks.append(("section", SECTION_ANGLES))
        if payload.content_angles:
            for angle in payload.content_angles[:3]:
                blocks.append(("body", f"{angle.angle}: {angle.rationale}"))
                talking_points = angle.talking_points[:3] or [EMPTY_FALLBACK]
                blocks.extend(("bullet", item) for item in talking_points)
        else:
            blocks.append(("body", EMPTY_FALLBACK))

        blocks.append(("section", SECTION_TITLES))
        title_items = payload.title_candidates[:5] or [EMPTY_FALLBACK]
        blocks.extend(("bullet", item) for item in title_items)

        blocks.append(("section", SECTION_CARDS))
        top_cards = self._top_note_cards(payload.note_cards, limit=3)
        if top_cards:
            for card in top_cards:
                score = self._card_score(card)
                blocks.append(("body", f"{card.title} ({score:.0f})"))
                blocks.append(("bullet", f"{LABEL_HOOK}: {card.hook}"))
                outline_items = card.outline[:3] or [EMPTY_FALLBACK]
                blocks.extend(("bullet", item) for item in outline_items)
                blocks.append(("bullet", f"{LABEL_CTA}: {card.call_to_action}"))
        else:
            blocks.append(("body", EMPTY_FALLBACK))

        blocks.append(("section", SECTION_SCHEDULE))
        schedule_items = payload.schedule_suggestions[:4]
        if schedule_items:
            blocks.extend(
                ("bullet", f"{slot.phase} / {slot.timing}: {slot.focus}")
                for slot in schedule_items
            )
        else:
            blocks.append(("body", EMPTY_FALLBACK))

        blocks.append(("section", SECTION_RISKS))
        risk_items = payload.risk_notes[:4] or payload.low_score_reasons[:4] or payload.review_notes[:4] or [RISK_FALLBACK]
        blocks.extend(("bullet", item) for item in risk_items)
        return blocks

    def _render_pdf_pages(self, blocks: list[tuple[str, str]]) -> list[Image.Image]:
        page_width, page_height = 1240, 1754
        margin_x, margin_y = 88, 88
        content_width = page_width - margin_x * 2

        title_font = self._load_font(30, bold=True)
        section_font = self._load_font(20, bold=True)
        body_font = self._load_font(16)
        meta_font = self._load_font(15)

        styles = {
            "title": {"font": title_font, "fill": "#111827", "before": 0, "after": 18, "line_height": 44},
            "meta": {"font": meta_font, "fill": "#6b7280", "before": 0, "after": 24, "line_height": 28},
            "section": {"font": section_font, "fill": "#111827", "before": 16, "after": 12, "line_height": 32},
            "body": {"font": body_font, "fill": "#1f2937", "before": 0, "after": 10, "line_height": 26},
            "bullet": {"font": body_font, "fill": "#1f2937", "before": 0, "after": 6, "line_height": 24},
        }

        pages: list[Image.Image] = []
        current = Image.new("RGB", (page_width, page_height), "white")
        draw = ImageDraw.Draw(current)
        y = margin_y

        def add_page() -> tuple[Image.Image, ImageDraw.ImageDraw, int]:
            page = Image.new("RGB", (page_width, page_height), "white")
            return page, ImageDraw.Draw(page), margin_y

        for kind, raw_text in blocks:
            style = styles[kind]
            text = str(raw_text or "").strip()
            if not text:
                continue
            y += style["before"]
            prefixed = text if kind != "bullet" else f"- {text}"
            lines = self._wrap_text(draw, prefixed, style["font"], content_width)
            for line in lines:
                if y + style["line_height"] > page_height - margin_y:
                    pages.append(current)
                    current, draw, y = add_page()
                draw.text((margin_x, y), line, fill=style["fill"], font=style["font"])
                y += style["line_height"]
            y += style["after"]

        pages.append(current)
        return pages

    def _build_brief_html(
        self,
        title: str,
        payload: ReportPayload,
        *,
        brand_name: str | None,
        product_name: str | None,
    ) -> str:
        score = round(payload.score_summary.overall_score or 0)
        meta_parts = []
        if brand_name:
            meta_parts.append(f"{LABEL_BRAND}: {brand_name}")
        if product_name:
            meta_parts.append(f"{LABEL_PRODUCT}: {product_name}")
        meta_parts.append(f"{SECTION_VERSION}: V{payload.version}")
        meta = "  |  ".join(meta_parts)

        hotspots = "".join(f'<span class="tag">{escape(item)}</span>' for item in (payload.hotspots[:4] or [EMPTY_FALLBACK]))
        insight_items = "".join(f"<li>{escape(item)}</li>" for item in (payload.audience_insights[:3] or [EMPTY_FALLBACK]))
        angle_items = "".join(
            f"<li><strong>{escape(item.angle)}</strong><span>{escape(item.rationale)}</span></li>"
            for item in payload.content_angles[:3]
        ) or f"<li>{escape(EMPTY_FALLBACK)}</li>"
        title_items = "".join(f"<li>{escape(item)}</li>" for item in (payload.title_candidates[:4] or [EMPTY_FALLBACK]))
        schedule_items = "".join(
            f"<li><strong>{escape(slot.phase)}</strong><span>{escape(slot.timing)} | {escape(slot.focus)}</span></li>"
            for slot in payload.schedule_suggestions[:3]
        ) or f"<li>{escape(EMPTY_FALLBACK)}</li>"
        risk_items_source = payload.risk_notes[:3] or payload.low_score_reasons[:3] or payload.review_notes[:3] or [RISK_FALLBACK]
        risk_items = "".join(f"<li>{escape(item)}</li>" for item in risk_items_source)
        note_cards = "".join(self._render_brief_note_card(card) for card in self._top_note_cards(payload.note_cards, limit=2))
        if not note_cards:
            note_cards = f'<article class="note-card"><div class="hook">{escape(EMPTY_FALLBACK)}</div></article>'
        reasoning_items = payload.score_summary.reasoning[:3] or [EMPTY_FALLBACK]
        reasoning = "".join(f"<li>{escape(item)}</li>" for item in reasoning_items)
        execution_items = "".join(f"<li>{escape(item)}</li>" for item in EXECUTION_SUGGESTIONS)

        return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{escape(title)}</title>
  <style>
    :root {{
      --ink: #172033;
      --muted: #667085;
      --line: rgba(23, 32, 51, 0.12);
      --paper: #fffdf8;
      --accent: #d97706;
      --accent-soft: rgba(217, 119, 6, 0.12);
      --chip: #f3eadb;
    }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; background: linear-gradient(180deg, #f5efe4 0%, #f8f4ec 100%); color: var(--ink); font: 14px/1.6 "Microsoft YaHei", "PingFang SC", "Segoe UI", sans-serif; }}
    .page {{ width: 210mm; min-height: 297mm; margin: 0 auto; padding: 16mm; background: var(--paper); }}
    .hero {{ display: grid; grid-template-columns: 1.8fr .8fr; gap: 20px; align-items: start; }}
    .eyebrow {{ color: var(--accent); font-weight: 700; letter-spacing: .08em; text-transform: uppercase; font-size: 12px; }}
    h1 {{ margin: 8px 0 12px; font-size: 30px; line-height: 1.18; }}
    .meta {{ color: var(--muted); margin-bottom: 10px; }}
    .summary {{ margin: 0; padding: 14px 16px; border-radius: 18px; background: #fff7e8; border: 1px solid rgba(217, 119, 6, .16); }}
    .score-card {{ padding: 18px; border-radius: 24px; background: linear-gradient(180deg, #fff7e8 0%, #ffffff 100%); border: 1px solid rgba(217, 119, 6, .18); }}
    .score-label {{ color: var(--muted); font-size: 12px; letter-spacing: .04em; text-transform: uppercase; }}
    .score-value {{ font-size: 46px; line-height: 1; margin: 10px 0 8px; font-weight: 800; }}
    .score-reasoning {{ margin: 0; padding-left: 18px; color: var(--muted); }}
    .tag-row {{ display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }}
    .tag {{ padding: 6px 10px; border-radius: 999px; background: var(--chip); color: #7c5b1b; font-size: 12px; }}
    .grid {{ display: grid; gap: 16px; margin-top: 18px; }}
    .grid.two {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
    .panel {{ border: 1px solid var(--line); border-radius: 22px; padding: 16px; background: rgba(255, 255, 255, 0.72); }}
    .panel h2 {{ margin: 0 0 10px; font-size: 15px; }}
    .panel ul {{ margin: 0; padding-left: 18px; }}
    .panel li + li {{ margin-top: 8px; }}
    .panel li strong {{ display: block; font-size: 13px; }}
    .panel li span {{ color: var(--muted); display: block; }}
    .note-grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; margin-top: 18px; }}
    .note-card {{ border: 1px solid rgba(23, 32, 51, .1); border-radius: 22px; padding: 16px; background: #ffffff; }}
    .note-head {{ display: flex; gap: 12px; align-items: flex-start; justify-content: space-between; }}
    .note-head h3 {{ margin: 0; font-size: 16px; line-height: 1.35; }}
    .note-score {{ min-width: 52px; text-align: center; padding: 6px 8px; border-radius: 14px; background: var(--accent-soft); color: var(--accent); font-weight: 700; }}
    .hook {{ margin: 10px 0 12px; color: var(--muted); }}
    .cta {{ margin-top: 12px; padding-top: 12px; border-top: 1px dashed var(--line); color: #7c2d12; font-weight: 600; }}
    @page {{ size: A4; margin: 10mm; }}
  </style>
</head>
<body>
  <main class="page">
    <section class="hero">
      <div>
        <div class="eyebrow">ONE PAGE PLAN</div>
        <h1>{escape(title)}</h1>
        <div class="meta">{escape(meta)}</div>
        <p class="summary">{escape(payload.summary or EMPTY_FALLBACK)}</p>
        <div class="tag-row">{hotspots}</div>
      </div>
      <aside class="score-card">
        <div class="score-label">{escape(SECTION_SCORE)}</div>
        <div class="score-value">{score}</div>
        <ul class="score-reasoning">{reasoning}</ul>
      </aside>
    </section>

    <section class="grid two">
      <article class="panel">
        <h2>{escape(SECTION_AUDIENCE)}</h2>
        <ul>{insight_items}</ul>
      </article>
      <article class="panel">
        <h2>{escape(SECTION_ANGLES)}</h2>
        <ul>{angle_items}</ul>
      </article>
      <article class="panel">
        <h2>{escape(SECTION_TITLES)}</h2>
        <ul>{title_items}</ul>
      </article>
      <article class="panel">
        <h2>{escape(SECTION_SCHEDULE)}</h2>
        <ul>{schedule_items}</ul>
      </article>
    </section>

    <section class="note-grid">{note_cards}</section>

    <section class="grid two">
      <article class="panel">
        <h2>{escape(SECTION_RISKS)}</h2>
        <ul>{risk_items}</ul>
      </article>
      <article class="panel">
        <h2>{escape(SECTION_EXECUTION)}</h2>
        <ul>{execution_items}</ul>
      </article>
    </section>
  </main>
</body>
</html>
"""

    def _render_brief_note_card(self, card: NoteCard) -> str:
        outline = "".join(f"<li>{escape(item)}</li>" for item in (card.outline[:3] or [EMPTY_FALLBACK]))
        score = self._card_score(card)
        return f"""
<article class="note-card">
  <div class="note-head">
    <h3>{escape(card.title)}</h3>
    <div class="note-score">{score:.0f}</div>
  </div>
  <p class="hook">{escape(card.hook)}</p>
  <ul>{outline}</ul>
  <div class="cta">{LABEL_CTA}: {escape(card.call_to_action)}</div>
</article>
"""

    def _top_note_cards(self, note_cards: list[NoteCard], *, limit: int) -> list[NoteCard]:
        return sorted(note_cards, key=self._card_score, reverse=True)[:limit]

    @staticmethod
    def _card_score(card: NoteCard) -> float:
        breakdown = getattr(card, "score_breakdown", None)
        if breakdown and getattr(breakdown, "final_score", None) is not None:
            return float(breakdown.final_score)
        return float(card.score or 0)

    def _wrap_text(
        self,
        draw: ImageDraw.ImageDraw,
        text: str,
        font: ImageFont.ImageFont,
        max_width: int,
    ) -> list[str]:
        if not text:
            return [""]

        lines: list[str] = []
        for paragraph in str(text).splitlines() or [""]:
            if not paragraph:
                lines.append("")
                continue
            current = ""
            for char in paragraph:
                candidate = current + char
                bbox = draw.textbbox((0, 0), candidate, font=font)
                width = bbox[2] - bbox[0]
                if width <= max_width or not current:
                    current = candidate
                else:
                    lines.append(current)
                    current = char
            if current:
                lines.append(current)
        return lines

    def _load_font(self, size: int, *, bold: bool = False) -> ImageFont.ImageFont:
        candidates = [
            Path("C:/Windows/Fonts/msyhbd.ttc") if bold else Path("C:/Windows/Fonts/msyh.ttc"),
            Path("C:/Windows/Fonts/simhei.ttf"),
            Path("C:/Windows/Fonts/arial.ttf"),
        ]
        for font_path in candidates:
            if not font_path.exists():
                continue
            try:
                return ImageFont.truetype(str(font_path), size=size)
            except OSError:
                continue
        return ImageFont.load_default()

    @staticmethod
    def _safe_name(value: str) -> str:
        cleaned = "".join(
            char if (char.isascii() and (char.isalnum() or char in {"-", "_"})) else "-"
            for char in value.strip()
        )
        cleaned = "-".join(part for part in cleaned.split("-") if part)
        return cleaned[:64] or "report"
