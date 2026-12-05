"""TV3 - test Validator và Content Filter (test case #2, #3, #6)"""
import pytest

from adapter.filter_validator import to_finance, validate
from contracts.models import CanonicalEnrollment, ValidationError
from tests.helpers import load_json


def canonical(file="canonical_ok.json", **override) -> CanonicalEnrollment:
    return CanonicalEnrollment(**{**load_json(file), **override})


def test_valid():
    assert validate(canonical()).studentId == "SV001"


@pytest.mark.parametrize("field", ["studentId", "courseId", "credits", "semester"])
def test_missing_required_names_the_field(field):
    with pytest.raises(ValidationError, match=field):
        validate(canonical(**{field: None}))


@pytest.mark.parametrize("credits", [0, -2])
def test_non_positive_credits(credits):
    with pytest.raises(ValidationError, match="credits"):
        validate(canonical(credits=credits))


@pytest.mark.parametrize("semester", ["HK1", "2025.0", "2025.4", "2025.9", "2025.10", "2025/1"])
def test_bad_semester_format(semester):
    with pytest.raises(ValidationError, match="semester"):
        validate(canonical(semester=semester))


def test_filter_removes_extra_fields():
    out = to_finance(canonical("canonical_enriched.json"))
    data = out.to_json_dict()
    assert data == load_json("finance_out.json")
    for gone in ("email", "phone", "address", "grade", "className", "studentName"):
        assert gone not in data


def test_filter_requires_enriched():
    with pytest.raises(ValidationError):
        to_finance(canonical())


@pytest.mark.parametrize("field", ["studentId", "courseId"])
def test_id_longer_than_20_chars(field):
    with pytest.raises(ValidationError, match=field):
        validate(canonical(**{field: "X" * 21}))
    assert validate(canonical(**{field: "X" * 20}))
