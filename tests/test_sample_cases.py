"""TV1 - chạy toàn bộ ca mẫu trong contracts/samples/manifest.json qua pipeline (Router tự nhận diện)."""
import json
from decimal import Decimal

import pytest

from adapter.enricher import PriceRepository
from adapter.pipeline import InvalidMessageChannel, process
from tests.helpers import read

CASES = json.loads(read("manifest.json"))["cases"]


def test_manifest_covers_all_three_sources_and_all_error_stages():
    sources_ok = {c["file"].rsplit(".", 1)[-1] for c in CASES if c["expect"]["status"] == "ok"}
    assert {"json", "xml", "csv"} <= sources_ok
    stages = {c["expect"].get("stage") for c in CASES if c["expect"]["status"] == "error"}
    assert stages == {"normalize", "validate", "enrich"}


@pytest.mark.parametrize("case", CASES)
def test_case(case):
    invalid = InvalidMessageChannel()
    out = process(read(case["file"]), None, PriceRepository(), invalid)
    expect = case["expect"]
    if expect["status"] == "ok":
        assert out is not None, invalid.items
        data = out.to_json_dict()
        for key in ("studentId", "courseId", "credits", "semester"):
            assert data[key] == expect[key], case["id"]
        assert Decimal(str(data["tuitionAmount"])) == Decimal(expect["tuitionAmount"])
        assert not invalid.items
    else:
        assert out is None, case["id"]
        record = invalid.items[-1]
        assert record["stage"] == expect["stage"], case["id"]
        assert record["errorType"] == expect["errorType"], case["id"]
        assert expect["contains"] in record["error"], case["id"]
