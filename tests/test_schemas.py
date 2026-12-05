"""TV1 - test các schema của Canonical Data Model (JSON Schema + XSD).

Cần: pip install jsonschema lxml  (test tự bỏ qua nếu thiếu thư viện)
"""
import csv
import io
import json
from decimal import Decimal

import pytest

jsonschema = pytest.importorskip("jsonschema")

from adapter.enricher import PriceRepository, enrich
from adapter.filter_validator import to_finance, validate
from adapter.normalizer import normalize
from contracts import schema_utils as su
from contracts.models import CanonicalEnrollment, FinanceMessage
from tests.helpers import SAMPLES, load_json, read

DROP = object()  # đánh dấu: xóa trường khỏi message
FILES = {"ACADEMIC": "academic.json", "REGISTRAR": "registrar.xml", "PORTAL": "portal.csv"}


def mutate(base: dict, changes: dict) -> dict:
    data = dict(base)
    for key, value in changes.items():
        if value is DROP:
            data.pop(key, None)
        else:
            data[key] = value
    return data


# ---------- Mẫu hợp lệ ----------
def test_samples_match_their_stage():
    su.validate_canonical(load_json("canonical_ok.json"), "Canonical")
    su.validate_canonical(load_json("canonical_ok.json"), "Validated")
    su.validate_canonical(load_json("canonical_enriched.json"), "Enriched")
    su.validate_finance(load_json("finance_out.json"))


def test_canonical_ok_is_not_enriched_yet():
    with pytest.raises(jsonschema.ValidationError):
        su.validate_canonical(load_json("canonical_ok.json"), "Enriched")


def test_canonical_stage_is_lenient_so_validator_can_do_its_job():
    """Thiếu/sai trường nghiệp vụ vẫn hợp lệ ở Canonical, nhưng bị chặn ở Validated."""
    lenient = mutate(load_json("canonical_ok.json"),
                     {"studentId": None, "credits": 0, "semester": "HK1"})
    su.validate_canonical(lenient, "Canonical")
    with pytest.raises(jsonschema.ValidationError):
        su.validate_canonical(lenient, "Validated")


# ---------- Mẫu sai ----------
@pytest.mark.parametrize(
    "stage,changes",
    [
        ("Canonical", {"messageId": DROP}),
        ("Canonical", {"messageId": "not-a-uuid"}),
        ("Canonical", {"source": "FAX"}),
        ("Canonical", {"unknownField": 1}),
        ("Canonical", {"credits": "3"}),
        ("Validated", {"studentId": None}),
        ("Validated", {"courseId": DROP}),
        ("Validated", {"credits": 0}),
        ("Validated", {"semester": "HK1"}),
        ("Validated", {"semester": "2025.4"}),
        ("Enriched", {"unitPrice": None}),
        ("Enriched", {"tuitionAmount": -1}),
        ("Enriched", {"currency": DROP}),
    ],
)
def test_canonical_rejects(stage, changes):
    with pytest.raises(jsonschema.ValidationError):
        su.validate_canonical(mutate(load_json("canonical_enriched.json"), changes), stage)


@pytest.mark.parametrize(
    "changes",
    [
        {"email": "an.nv@univ.edu.vn"},      # trường thừa
        {"phone": "0912345678"},             # trường thừa
        {"tuitionAmount": DROP},
        {"credits": 0},
        {"unitPrice": 0},
        {"semester": "2025/1"},
        {"messageId": "123"},
        {"currency": "dong"},
    ],
)
def test_finance_rejects(changes):
    with pytest.raises(jsonschema.ValidationError):
        su.validate_finance(mutate(load_json("finance_out.json"), changes))


# ---------- Mỗi giai đoạn của pipeline khớp schema ----------
@pytest.mark.parametrize("source", list(FILES))
def test_every_pipeline_stage_matches_its_schema(source):
    msg = normalize(read(FILES[source]), source)
    su.validate_canonical(msg.to_json_dict(), "Canonical")
    msg = validate(msg)
    su.validate_canonical(msg.to_json_dict(), "Validated")
    msg = enrich(msg, PriceRepository())
    su.validate_canonical(msg.to_json_dict(), "Enriched")
    su.validate_finance(to_finance(msg).to_json_dict())


@pytest.mark.parametrize("source", list(FILES))
def test_tuition_equals_credits_times_unit_price(source):
    """Quy tắc nghiệp vụ mà JSON Schema không biểu diễn được."""
    msg = enrich(validate(normalize(read(FILES[source]), source)), PriceRepository())
    assert msg.tuitionAmount == msg.unitPrice * Decimal(msg.credits)


# ---------- Chống lệch giữa schema và models.py ----------
def test_schema_properties_match_models():
    canonical_props = su.load_schema("canonical_enrollment.schema.json")["$defs"]["Canonical"]["properties"]
    model_fields = CanonicalEnrollment(**load_json("canonical_ok.json")).model_dump().keys()
    assert set(canonical_props) == set(model_fields)

    finance = su.load_schema("finance_message.schema.json")
    finance_fields = FinanceMessage(**load_json("finance_out.json")).model_dump().keys()
    assert set(finance["properties"]) == set(finance_fields)
    assert set(finance["required"]) == set(finance_fields)


def test_schemas_are_valid_json_schema():
    for name in ("canonical_enrollment", "finance_message", "academic_input", "portal_input"):
        jsonschema.Draft202012Validator.check_schema(su.load_schema(f"{name}.schema.json"))


# ---------- Schema đầu vào ----------
def test_academic_input_schema():
    schema = su.load_schema("academic_input.schema.json")
    jsonschema.validate(load_json("academic.json"), schema)
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(mutate(load_json("academic.json"), {"soTC": 0}), schema)
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(mutate(load_json("academic.json"), {"maSV": DROP}), schema)
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(mutate(load_json("academic.json"), {"hocKy": "2025.9"}), schema)


def test_portal_input_schema():
    schema = su.load_schema("portal_input.schema.json")
    row = next(csv.DictReader(io.StringIO(read("portal.csv"))))
    jsonschema.validate(row, schema)
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate({**row, "term": "2025.1"}, schema)  # Portal phải dùng dấu "/"
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate({**row, "credit_hours": "0"}, schema)
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate({**row, "term": "2025/4"}, schema)


# ---------- XSD của Registrar ----------
def test_registrar_xsd():
    etree = pytest.importorskip("lxml.etree")
    xsd = etree.XMLSchema(etree.parse(str(SAMPLES.parent / "schemas" / "registrar_input.xsd")))

    good = etree.fromstring(read("registrar.xml").encode("utf-8"))
    assert xsd.validate(good), xsd.error_log

    missing_course = read("registrar.xml").replace("<MaHocPhan>IT3020</MaHocPhan>", "")
    assert not xsd.validate(etree.fromstring(missing_course.encode("utf-8")))

    bad_credit = read("registrar.xml").replace("<SoTinChi>4</SoTinChi>", "<SoTinChi>abc</SoTinChi>")
    assert not xsd.validate(etree.fromstring(bad_credit.encode("utf-8")))

    bad_year = read("registrar.xml").replace("2025-2026", "2025")
    assert not xsd.validate(etree.fromstring(bad_year.encode("utf-8")))


def test_canonical_stage_accepts_whatever_normalizer_produces():
    """Giai đoạn Canonical chỉ ràng buộc kiểu; giá trị quá dài/quá khoảng bị Validator chặn, không phải Normalizer."""
    raw = json.dumps({**load_json("academic.json"), "maSV": "S" * 25, "hoTen": "A" * 150, "diemQT": 11})
    data = normalize(raw, "ACADEMIC").to_json_dict()
    su.validate_canonical(data, "Canonical")
    with pytest.raises(jsonschema.ValidationError):
        su.validate_canonical(data, "Validated")
