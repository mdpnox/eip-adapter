"""Test tích hợp end-to-end (test case #1 đầy đủ)"""
import json

import pytest

from adapter.enricher import PriceRepository
from adapter.pipeline import InvalidMessageChannel, process
from tests.helpers import load_json, read

EXPECTED = {
    "ACADEMIC": ("academic.json", "SV001", "IT4010", 3, 1350000),
    "REGISTRAR": ("registrar.xml", "SV002", "IT3020", 4, 1800000),
    "PORTAL": ("portal.csv", "SV003", "IT4040", 2, 960000),
}


@pytest.mark.parametrize("source", EXPECTED)
def test_three_sources_same_output_shape(source):
    file, sid, cid, credits, amount = EXPECTED[source]
    out = process(read(file), source, PriceRepository())
    data = out.to_json_dict()
    assert set(data) == set(load_json("finance_out.json"))
    assert (data["studentId"], data["courseId"], data["credits"], data["tuitionAmount"]) == (sid, cid, credits, amount)
    assert data["semester"] == "2025.1"


def test_errors_go_to_invalid_channel_by_stage():
    repo, ch = PriceRepository(), InvalidMessageChannel()
    base = load_json("academic.json")
    cases = [
        (json.dumps({**base, "maSV": ""}), "validate", "ValidationError"),
        (json.dumps({**base, "soTC": 0}), "validate", "ValidationError"),
        (json.dumps({**base, "maHP": "XX9999"}), "enrich", "EnrichmentError"),
        ("{not json", "normalize", "ParseError"),
    ]
    for raw, stage, err in cases:
        assert process(raw, "ACADEMIC", repo, ch) is None
        assert (ch.items[-1]["stage"], ch.items[-1]["errorType"]) == (stage, err)
    assert len(ch.items) == len(cases)
