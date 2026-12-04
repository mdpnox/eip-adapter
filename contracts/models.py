"""
HỢP ĐỒNG CHUNG CỦA NHÓM - CHỈ SỬA KHI CẢ 3 NGƯỜI ĐỒNG Ý (qua pull request).

Chứa: exception dùng chung, Canonical Data Model, thông điệp gửi Finance.
"""
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel


def _json_safe(data: dict) -> dict:
    """Decimal nguyên -> int, Decimal lẻ -> float để json.dumps / kiểm tra JSON Schema."""
    for key, value in data.items():
        if isinstance(value, Decimal):
            data[key] = int(value) if value == value.to_integral_value() else float(value)
    return data


# ---------- Exception dùng chung ----------
class IntegrationError(Exception):
    """Lỗi gốc. Pipeline bắt lỗi này và đưa message vào Invalid Message Channel."""


class ParseError(IntegrationError):
    """TV1: không đọc được định dạng đầu vào."""


class ValidationError(IntegrationError):
    """TV3: thiếu / sai trường bắt buộc."""


class EnrichmentError(IntegrationError):
    """TV2: tra cứu dữ liệu bổ sung thất bại."""


# ---------- Canonical model (đầu ra của Normalizer) ----------
class CanonicalEnrollment(BaseModel):
    messageId: str                      # uuid, Normalizer sinh ra
    source: str                         # "ACADEMIC" | "REGISTRAR" | "PORTAL"

    # 4 trường BẮT BUỘC (để Optional để Validator mới là nơi phát hiện lỗi)
    studentId: Optional[str] = None
    courseId: Optional[str] = None
    credits: Optional[int] = None       # > 0
    semester: Optional[str] = None      # dạng "YYYY.K", ví dụ "2025.1"

    studentName: Optional[str] = None

    # Trường thừa, sẽ bị Content Filter loại bỏ
    email: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    className: Optional[str] = None
    grade: Optional[float] = None

    # Do Enricher (TV2) điền
    unitPrice: Optional[Decimal] = None
    currency: Optional[str] = None      # "VND"
    tuitionAmount: Optional[Decimal] = None

    def to_json_dict(self) -> dict:
        """Dict thuần (đúng với canonical_enrollment.schema.json)."""
        return _json_safe(self.model_dump())


# ---------- Thông điệp gửi sang Finance (đầu ra của Content Filter) ----------
class FinanceMessage(BaseModel):
    messageId: str
    studentId: str
    courseId: str
    credits: int
    semester: str
    unitPrice: Decimal
    tuitionAmount: Decimal
    currency: str = "VND"

    def to_json_dict(self) -> dict:
        """Dict thuần để json.dumps (đúng với finance_message.schema.json)."""
        return _json_safe(self.model_dump())
