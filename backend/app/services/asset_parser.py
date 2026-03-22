import io
from dataclasses import dataclass
from pathlib import Path

from docx import Document
from PIL import Image
from pypdf import PdfReader


@dataclass
class ParsedAsset:
    file_type: str
    parsing_status: str
    extracted_text: str


class AssetParser:
    def parse(self, file_name: str, content: bytes) -> ParsedAsset:
        suffix = Path(file_name).suffix.lower()
        if suffix in {'.txt', '.md'}:
            return ParsedAsset(
                file_type='text',
                parsing_status='parsed',
                extracted_text=content.decode('utf-8', 'ignore'),
            )
        if suffix == '.pdf':
            return self._parse_pdf(content)
        if suffix == '.docx':
            return self._parse_docx(content)
        if suffix in {'.png', '.jpg', '.jpeg', '.webp'}:
            return self._parse_image(content, suffix.removeprefix('.'))
        return ParsedAsset(
            file_type='binary',
            parsing_status='unsupported',
            extracted_text='\u5f53\u524d\u6587\u4ef6\u7c7b\u578b\u6682\u4e0d\u652f\u6301\u89e3\u6790\u3002',
        )

    def _parse_pdf(self, content: bytes) -> ParsedAsset:
        reader = PdfReader(io.BytesIO(content))
        pages = [page.extract_text() or '' for page in reader.pages[:10]]
        text = '\n'.join(pages).strip() or '\u0050\u0044\u0046 \u5df2\u4e0a\u4f20\uff0c\u4f46\u672a\u63d0\u53d6\u5230\u53ef\u8bfb\u6587\u672c\u3002'
        return ParsedAsset(file_type='pdf', parsing_status='parsed', extracted_text=text[:12000])

    def _parse_docx(self, content: bytes) -> ParsedAsset:
        document = Document(io.BytesIO(content))
        paragraphs = [paragraph.text.strip() for paragraph in document.paragraphs if paragraph.text.strip()]
        text = '\n'.join(paragraphs) or '\u0044\u004f\u0043\u0058 \u5df2\u4e0a\u4f20\uff0c\u4f46\u672a\u63d0\u53d6\u5230\u53ef\u8bfb\u6bb5\u843d\u3002'
        return ParsedAsset(file_type='docx', parsing_status='parsed', extracted_text=text[:12000])

    def _parse_image(self, content: bytes, image_type: str) -> ParsedAsset:
        image = Image.open(io.BytesIO(content))
        width, height = image.size
        extracted_text = (
            f'\u5df2\u63a5\u6536\u4e00\u5f20 {image_type.upper()} \u56fe\u7247\uff0c\u5c3a\u5bf8\u4e3a {width}x{height}\u3002'
            '\u672c\u5730\u5de5\u4f5c\u6d41\u9ed8\u8ba4\u4e0d\u505a OCR\uff0c\u5efa\u8bae\u540c\u65f6\u8865\u5145\u56fe\u7247\u4e2d\u7684\u6838\u5fc3\u6587\u6848\u6216\u5356\u70b9\u6458\u8981\u3002'
        )
        return ParsedAsset(file_type='image', parsing_status='parsed', extracted_text=extracted_text)