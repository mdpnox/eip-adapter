"""TV1 - bảng mapping phải khớp với code thật (translators, models, Finance)."""
import pytest

from adapter.normalizer import normalize
from contracts.models import CanonicalEnrollment, FinanceMessage
from tests.helpers import SAMPLES, load_json, read
from tools.generate_mapping import MD_PATH, load_rows, render_markdown

FILES = {"ACADEMIC": "academic.json", "REGISTRAR": "registrar.xml", "PORTAL": "portal.csv"}


def test_mapping_covers_exactly_the_canonical_fields():
    model_fields = set(CanonicalEnrollment(**load_json("canonical_ok.json")).model_dump())
    assert {r["canonical"] for r in load_rows()} == model_fields


def test_finance_column_matches_finance_message():
    finance_fields = set(FinanceMessage(**load_json("finance_out.json")).model_dump())
    assert {r["canonical"] for r in load_rows() if r["finance"]} == finance_fields


@pytest.mark.parametrize("source", list(FILES))
def test_mapping_matches_translators(source):
    """Trường nguồn ghi trong mapping phải thật sự được đọc; trường '(không có)' phải ra null."""
    raw = read(FILES[source])
    msg = normalize(raw, source)
    key = source.lower()
    for row in (r for r in load_rows() if r["origin"] == "source"):
        value = getattr(msg, row["canonical"])
        if row[key]:
            assert value is not None, f"{source}: {row['canonical']} không được đọc từ {row[key]}"
            for part in row[key].split(" + "):
                assert part.split("/")[-1] in raw, f"{part} không có trong mẫu {FILES[source]}"
        else:
            assert value is None, f"{source}: {row['canonical']} lẽ ra không có trong nguồn"


def test_mapping_md_is_up_to_date():
    assert MD_PATH.read_text(encoding="utf-8") == render_markdown(load_rows()), \
        "mapping.md lỗi thời: chạy `python tools/generate_mapping.py`"
