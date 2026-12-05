"""TV2 - test Content Enricher (test case #4, #5)"""
import json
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


@pytest.mark.parametrize("price", [0, -1, "NaN", "Infinity", True, "not-a-number"])
def test_invalid_json_price_rejected(tmp_path, price):
    path = tmp_path / "pricing.json"
    path.write_text(json.dumps({"currency": "VND", "prices": {"IT4010": price}}), encoding="utf-8")
    with pytest.raises(EnrichmentError):
        enrich(canonical(), PriceRepository(path))


def test_invalid_json_currency_rejected(tmp_path):
    path = tmp_path / "pricing.json"
    path.write_text('{"currency":"dong","prices":{"IT4010":450000}}', encoding="utf-8")
    with pytest.raises(EnrichmentError):
        enrich(canonical(), PriceRepository(path))


@pytest.mark.parametrize("price", ["450000", 450000.0])
def test_json_source_accepts_integer_numeric_values(price, tmp_path):
    path = tmp_path / "pricing.json"
    path.write_text(json.dumps({"currency": "VND", "prices": {"IT4010": price}}), encoding="utf-8")
    assert PriceRepository(path).get_unit_price("IT4010") == Decimal("450000")


def test_enricher_checks_price_from_custom_provider():
    class ZeroPriceProvider:
        currency = "VND"

        def get_unit_price(self, course_id):
            return Decimal("0")

    with pytest.raises(EnrichmentError, match="Đơn giá không hợp lệ"):
        enrich(canonical(), ZeroPriceProvider())


def test_fractional_vnd_price_rejected(tmp_path):
    path = tmp_path / "pricing.json"
    path.write_text('{"currency":"VND","prices":{"IT4010":0.5}}', encoding="utf-8")
    with pytest.raises(EnrichmentError, match="hợp lệ"):
        PriceRepository(path).get_unit_price("IT4010")
