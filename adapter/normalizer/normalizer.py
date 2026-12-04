"""
TV1 - Normalizer = Content-Based Router + Message Translator.

normalize(raw, source=None) -> CanonicalEnrollment
    source=None: Router tự nhận diện nguồn từ nội dung.
    source="ACADEMIC"|"REGISTRAR"|"PORTAL": ép dùng translator đó (sai định dạng -> ParseError).
    Raises ParseError.
"""
import uuid
from typing import Optional

from contracts.models import CanonicalEnrollment, ParseError
from .router import detect_source
from .translators import TRANSLATORS

SOURCES = tuple(TRANSLATORS)


def normalize(raw: str, source: Optional[str] = None) -> CanonicalEnrollment:
    raw = (raw or "").lstrip("\ufeff")  # bỏ BOM nếu file lưu UTF-8 with BOM
    source = source.upper() if source else detect_source(raw)
    translator = TRANSLATORS.get(source)
    if translator is None:
        raise ParseError(f"Nguồn không hỗ trợ: {source!r} (chỉ nhận {', '.join(SOURCES)})")
    return CanonicalEnrollment(messageId=str(uuid.uuid4()), source=source, **translator(raw))
