"""
TV2 - Content Enricher.

enrich(msg, repo) -> CanonicalEnrollment
    Tra đơn giá theo courseId rồi điền unitPrice, currency,
    tuitionAmount = credits * unitPrice. Raises EnrichmentError.
"""
from contracts.models import CanonicalEnrollment, EnrichmentError
from .price_repository import PriceRepository


def enrich(msg: CanonicalEnrollment, repo: PriceRepository) -> CanonicalEnrollment:
    if not msg.courseId or msg.credits is None:
        raise EnrichmentError("Không thể bổ sung dữ liệu: thiếu courseId hoặc credits")
    unit_price = repo.get_unit_price(msg.courseId)
    return msg.model_copy(
        update={
            "unitPrice": unit_price,
            "currency": repo.currency,
            "tuitionAmount": unit_price * msg.credits,
        }
    )
