"""
TV2 - Content Enricher.

enrich(msg, repo) -> CanonicalEnrollment
    Tra đơn giá theo courseId rồi điền unitPrice, currency,
    tuitionAmount = credits * unitPrice. Raises EnrichmentError.
"""
from decimal import Decimal
from typing import Protocol

from contracts.models import CanonicalEnrollment, EnrichmentError
from .money import parse_unit_price


class PriceProvider(Protocol):
    @property
    def currency(self) -> str: ...

    def get_unit_price(self, course_id: str) -> Decimal: ...


def enrich(msg: CanonicalEnrollment, repo: PriceProvider) -> CanonicalEnrollment:
    if not msg.courseId or msg.credits is None:
        raise EnrichmentError("Không thể bổ sung dữ liệu: thiếu courseId hoặc credits")
    try:
        unit_price = parse_unit_price(repo.get_unit_price(msg.courseId))
    except ValueError as exc:
        raise EnrichmentError(f"Đơn giá không hợp lệ cho học phần {msg.courseId!r}: {exc}") from exc
    return msg.model_copy(
        update={
            "unitPrice": unit_price,
            "currency": repo.currency,
            "tuitionAmount": unit_price * msg.credits,
        }
    )
