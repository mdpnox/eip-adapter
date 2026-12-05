"""
TV3 - Kiểm tra dữ liệu bắt buộc.

validate(msg) -> CanonicalEnrollment (trả lại chính msg nếu hợp lệ)
    Raises ValidationError, message nêu rõ tên trường bị thiếu / sai.
"""
import re

from contracts.models import CanonicalEnrollment, ValidationError

REQUIRED_FIELDS = ("studentId", "courseId", "credits", "semester")
MAX_ID_LENGTH = 20  # khớp với contracts/schemas (Validated, FinanceMessage)
_SEMESTER_RE = re.compile(r"^\d{4}\.[1-3]$")


def validate(msg: CanonicalEnrollment) -> CanonicalEnrollment:
    missing = [f for f in REQUIRED_FIELDS if getattr(msg, f) in (None, "")]
    if missing:
        raise ValidationError(f"Thiếu trường bắt buộc: {', '.join(missing)}")
    for field in ("studentId", "courseId"):
        value = getattr(msg, field)
        if len(value) > MAX_ID_LENGTH:
            raise ValidationError(f"{field} dài tối đa {MAX_ID_LENGTH} ký tự, nhận được {len(value)} ký tự")
    if msg.credits <= 0:
        raise ValidationError(f"credits phải là số nguyên dương, nhận được {msg.credits}")
    if not _SEMESTER_RE.match(msg.semester):
        raise ValidationError(f"semester phải có dạng YYYY.K với K từ 1 đến 3 (vd. 2025.1), nhận được {msg.semester!r}")
    return msg
