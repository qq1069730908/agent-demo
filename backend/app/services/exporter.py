from __future__ import annotations

import io
import json
import textwrap
from dataclasses import dataclass

from PIL import Image, ImageDraw, ImageFont

from app.schemas.report import ReportPayload
from app.services.agent import render_report_markdown


@dataclass
class ExportArtifact:
    file_name: str
    content_type: str
    data: bytes


class ReportExportService:
    def export(self, *, title: str, payload: ReportPayload, summary_markdown: str, format_name: str) -> ExportArtifact:
        format_name = format_name.lower()
        if format_name == 'json':
            return self._export_json(title, payload)
        if format_name == 'md':
            return self._export_markdown(title, summary_markdown or render_report_markdown(payload))
        if format_name == 'pdf':
            return self._export_pdf(title, payload)
        raise ValueError(f'Unsupported export format: {format_name}')

    def _export_json(self, title: str, payload: ReportPayload) -> ExportArtifact:
        body = json.dumps(
            {
                'title': title,
                'payload': payload.model_dump(mode='json'),
            },
            ensure_ascii=False,
            indent=2,
        ).encode('utf-8')
        return ExportArtifact(file_name=f'{self._safe_name(title)}.json', content_type='application/json', data=body)

    def _export_markdown(self, title: str, markdown: str) -> ExportArtifact:
        return ExportArtifact(
            file_name=f'{self._safe_name(title)}.md',
            content_type='text/markdown; charset=utf-8',
            data=markdown.encode('utf-8'),
        )

    def _export_pdf(self, title: str, payload: ReportPayload) -> ExportArtifact:
        lines = self._build_lines(title, payload)
        pages = self._render_pdf_pages(lines)
        buffer = io.BytesIO()
        pages[0].save(buffer, format='PDF', save_all=True, append_images=pages[1:])
        return ExportArtifact(file_name=f'{self._safe_name(title)}.pdf', content_type='application/pdf', data=buffer.getvalue())

    def _build_lines(self, title: str, payload: ReportPayload) -> list[str]:
        lines = [title, '', payload.summary, '', '\u4eba\u7fa4\u6d1e\u5bdf']
        lines.extend(f'- {item}' for item in payload.audience_insights)
        lines.extend(['', '\u6807\u9898\u5019\u9009'])
        lines.extend(f'- {item}' for item in payload.title_candidates)
        lines.extend(['', '\u7b14\u8bb0\u5361\u7247'])
        for card in payload.note_cards:
            lines.append(f'* {card.title}')
            lines.append(f'  Hook: {card.hook}')
            for item in card.outline:
                lines.append(f'  - {item}')
            lines.append(f'  CTA: {card.call_to_action}')
            lines.append('')
        lines.extend(['\u53d1\u5e03\u8282\u594f\u5efa\u8bae'])
        lines.extend(f'- {slot.phase} / {slot.timing}: {slot.focus}' for slot in payload.schedule_suggestions)
        lines.extend(['', '\u98ce\u9669\u63d0\u793a'])
        lines.extend(f'- {item}' for item in payload.risk_notes)
        return lines

    def _render_pdf_pages(self, lines: list[str]) -> list[Image.Image]:
        page_width, page_height = 1240, 1754
        margin_x, margin_y = 90, 90
        line_height = 34
        max_text_width = 54
        font = ImageFont.load_default()
        pages: list[Image.Image] = []
        current = Image.new('RGB', (page_width, page_height), 'white')
        draw = ImageDraw.Draw(current)
        y = margin_y

        for raw_line in lines:
            wrapped = textwrap.wrap(raw_line, width=max_text_width) or ['']
            for line in wrapped:
                if y > page_height - margin_y:
                    pages.append(current)
                    current = Image.new('RGB', (page_width, page_height), 'white')
                    draw = ImageDraw.Draw(current)
                    y = margin_y
                draw.text((margin_x, y), line, fill='black', font=font)
                y += line_height

        pages.append(current)
        return pages

    @staticmethod
    def _safe_name(value: str) -> str:
        cleaned = ''.join(char if char.isascii() and char.isalnum() else '-' for char in value.strip())
        cleaned = '-'.join(part for part in cleaned.split('-') if part)
        return cleaned[:64] or 'report'
