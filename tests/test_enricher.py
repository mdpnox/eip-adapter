"""TV2 - test Content Enricher (test case #4, #5)"""
from decimal import Decimal

import pytest

from adapter.enricher import PriceRepository, enrich
from contracts.models import CanonicalEnrollment, EnrichmentError
from tests.helpers import load_json


def canonical(**override) -> CanonicalEnrollment:
    return CanonicalEnrollment(**{**load_json("canonical_ok.json"), **override})


def test_enrich_ok():
    out = enrich(canonical(), PriceRepository())
    assert out.unitPrice == Decimal("450000")
    assert out.tuitionAmount == Decimal("1350000")
    assert out.currency == "VND"


def test_unknown_course():
    with pytest.raises(EnrichmentError):
        enrich(canonical(courseId="XX9999"), PriceRepository())


def test_missing_pricing_file(tmp_path):
    with pytest.raises(EnrichmentError):
        enrich(canonical(), PriceRepository(tmp_path / "khong_ton_tai.json"))


def test_corrupt_pricing_file(tmp_path):
    bad = tmp_path / "pricing.json"
    bad.write_text("{hong", encoding="utf-8")
    with pytest.raises(EnrichmentError):
        enrich(canonical(), PriceRepository(bad))
