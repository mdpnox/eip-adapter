"""
TV3 - Bộ test case cho Content Filter, Validator và tích hợp end-to-end.

Bám sát 4 nhóm test case trong đề bài (Chủ đề 11, Thành viên 3):
    G1. Thông điệp hợp lệ
    G2. Thiếu trường bắt buộc
    G3. Tra cứu bổ sung thất bại
    G4. Định dạng sai
Thêm 3 nhóm cho phần Content Filter, Finance receiver và phần tích hợp:
    G5. Content Filter loại bỏ trường không cần thiết
    G6. Tích hợp end-to-end (toàn bộ ca mẫu trong manifest.json)
    G7. Finance receiver giả lập (nhận, lưu file JSONL, tổng kết)

Quy tắc:
    - Test độc lập nhau, chạy được một mình, không cần mạng hay server.
    - Không ghi vào contracts/samples/ (dữ liệu dùng chung của cả nhóm).
    - File tạm luôn nằm trong tmp_path của pytest.
"""
import json
from decimal import Decimal

import pytest

from adapter.enricher import PriceRepository
from adapter.filter_validator import to_finance, validate
from adapter.pipeline import InvalidMessageChannel, process
from contracts.models import CanonicalEnrollment, ValidationError
from tests.helpers import SAMPLES, load_json, read

# ---------- dữ liệu dùng chung cho các test ----------

#: Ba nguồn đầu vào và kết quả mong đợi sau khi chuẩn hoá + bổ sung giá.
#: (file, studentId, courseId, credits, semester, unitPrice, tuitionAmount)
VALID_CASES = [
    ("academic.json", "SV001", "IT4010", 3, "2025.1", 450000, 1350000),
    ("registrar.xml", "SV002", "IT3020", 4, "2025.1", 450000, 1800000),
    ("portal.csv", "SV003", "IT4040", 2, "2025.1", 480000, 960000),
]

#: 4 trường bắt buộc mà Validator phải kiểm tra.
REQUIRED_FIELDS = ("studentId", "courseId", "credits", "semester")

#: Trường canonical -> tên trường trong academic.json, để dựng ca thiếu từng trường.
ACADEMIC_SOURCE_KEY = {
    "studentId": "maSV",
    "courseId": "maHP",
    "credits": "soTC",
    "semester": "hocKy",
}

#: Các file mẫu sai định dạng trong contracts/samples/cases/.
#: (file, errorType, stage, chuỗi con kỳ vọng có trong thông báo lỗi)
MALFORMED_CASES = [
    ("cases/academic_malformed.json", "ParseError", "normalize", "JSON"),
    ("cases/registrar_malformed.xml", "ParseError", "normalize", "XML"),
    ("cases/portal_header_only.csv", "ParseError", "normalize", "CSV"),
    ("cases/unknown_format.txt", "ParseError", "normalize", "Router"),
]


def canonical(**override) -> CanonicalEnrollment:
    """Một thông điệp canonical hợp lệ, ghi đè tuỳ ý."""
    return CanonicalEnrollment(**{**load_json("canonical_ok.json"), **override})


def enriched(**override) -> CanonicalEnrollment:
    """Một thông điệp canonical đã được Enricher bổ sung giá."""
    return canonical(unitPrice=Decimal("450000"), currency="VND",
                     tuitionAmount=Decimal("1350000"), **override)


# =========================================================================
# G1. Thông điệp hợp lệ
# =========================================================================

@pytest.mark.parametrize("file,sid,cid,credits,semester,price,amount", VALID_CASES)
def test_valid_message_reaches_finance(file, sid, cid, credits, semester, price, amount):
    """G1: thông điệp hợp lệ ở cả 3 nguồn đều đi hết pipeline tới Finance."""
    invalid = InvalidMessageChannel()
    out = process(read(file), None, PriceRepository(), invalid)

    assert out is not None, invalid.items
    assert not invalid.items

    data = out.to_json_dict()
    assert data["studentId"] == sid
    assert data["courseId"] == cid
    assert data["credits"] == credits
    assert data["semester"] == semester
    assert data["unitPrice"] == price
    assert data["tuitionAmount"] == amount
    assert data["currency"] == "VND"


@pytest.mark.parametrize("file,sid,cid,credits,semester,price,amount", VALID_CASES)
def test_valid_message_passes_validator(file, sid, cid, credits, semester, price, amount):
    """G1: Validator trả về chính thông điệp khi mọi trường bắt buộc đều hợp lệ."""
    msg = validate(canonical(studentId=sid, courseId=cid,
                             credits=credits, semester=semester))
    assert msg.studentId == sid
    assert msg.courseId == cid


def test_hoc_phi_bang_credits_nhan_unit_price():
    """G1: quy tắc nghiệp vụ tuitionAmount = credits x unitPrice."""
    from adapter.enricher import enrich

    msg = enrich(validate(canonical(credits=3)), PriceRepository())
    assert msg.unitPrice == Decimal("450000")
    assert msg.tuitionAmount == msg.credits * msg.unitPrice
    assert msg.tuitionAmount == Decimal("1350000")


def test_message_id_duy_nhat_moi_lan_chuan_hoa():
    """G1: mỗi lần chuẩn hoá sinh một messageId khác nhau."""
    first = process(read("academic.json"), None, PriceRepository())
    second = process(read("academic.json"), None, PriceRepository())
    assert first.messageId != second.messageId


# =========================================================================
# G2. Thiếu trường bắt buộc
# =========================================================================

@pytest.mark.parametrize("field", REQUIRED_FIELDS)
def test_missing_required_field_is_rejected(field):
    """G2: thiếu trường bắt buộc -> ValidationError nêu đúng tên trường."""
    with pytest.raises(ValidationError, match=field):
        validate(canonical(**{field: None}))


@pytest.mark.parametrize("field", REQUIRED_FIELDS)
def test_missing_required_field_goes_to_invalid_channel(field):
    """G2: thiếu trường bắt buộc ở bước validate -> Invalid Message Channel."""
    payload = load_json("academic.json")
    payload[ACADEMIC_SOURCE_KEY[field]] = None
    raw = json.dumps(payload)

    invalid = InvalidMessageChannel()
    assert process(raw, "ACADEMIC", PriceRepository(), invalid) is None

    record = invalid.items[-1]
    assert record["stage"] == "validate"
    assert record["errorType"] == "ValidationError"
    assert field in record["error"]


def test_empty_string_counts_as_missing():
    """G2: chuỗi rỗng cũng được coi là thiếu trường bắt buộc."""
    with pytest.raises(ValidationError, match="studentId"):
        validate(canonical(studentId=""))


def test_credits_not_positive_is_rejected():
    """G2: credits phải là số nguyên dương."""
    for bad in (0, -2):
        with pytest.raises(ValidationError, match="credits"):
            validate(canonical(credits=bad))


def test_semester_wrong_format_is_rejected():
    """G2: semester phải đúng dạng YYYY.K với K từ 1 đến 3."""
    for bad in ("HK1", "2025.0", "2025.4", "2025.9", "2025.10", "2025/1"):
        with pytest.raises(ValidationError, match="semester"):
            validate(canonical(semester=bad))


@pytest.mark.parametrize("field", ("studentId", "courseId"))
def test_id_longer_than_limit_is_rejected(field):
    """G2: studentId / courseId tối đa 20 ký tự."""
    with pytest.raises(ValidationError, match=field):
        validate(canonical(**{field: "X" * 21}))
    assert validate(canonical(**{field: "X" * 20}))


# =========================================================================
# G3. Tra cứu bổ sung thất bại
# =========================================================================

def test_unknown_course_raises_enrichment_error():
    """G3: học phần không có trong bảng đơn giá -> EnrichmentError."""
    from adapter.enricher import enrich
    from contracts.models import EnrichmentError

    with pytest.raises(EnrichmentError, match="XX9999"):
        enrich(validate(canonical(courseId="XX9999")), PriceRepository())


def test_unknown_course_goes_to_invalid_channel_at_enrich_stage():
    """G3: lỗi tra cứu xảy ra ở bước enrich, không phải validate."""
    invalid = InvalidMessageChannel()
    raw = read("academic.json").replace("IT4010", "XX9999")
    assert process(raw, "ACADEMIC", PriceRepository(), invalid) is None

    record = invalid.items[-1]
    assert record["stage"] == "enrich"
    assert record["errorType"] == "EnrichmentError"
    assert "XX9999" in record["error"]


def test_broken_price_source_raises_enrichment_error(tmp_path):
    """G3: nguồn đơn giá hỏng -> EnrichmentError, chương trình không sập."""
    from adapter.enricher import enrich
    from contracts.models import EnrichmentError

    bad = tmp_path / "pricing.json"
    bad.write_text("{hong", encoding="utf-8")
    with pytest.raises(EnrichmentError):
        enrich(validate(canonical()), PriceRepository(bad))


def test_enrichment_failure_does_not_stop_pipeline():
    """G3: một ca lỗi không được làm hỏng các ca sau đó."""
    invalid = InvalidMessageChannel()
    repo = PriceRepository()

    assert process(read("academic.json"), "ACADEMIC", repo, invalid) is not None
    assert process(read("academic.json").replace("IT4010", "XX9999"),
                   "ACADEMIC", repo, invalid) is None
    assert process(read("registrar.xml"), "REGISTRAR", repo, invalid) is not None

    assert len(invalid.items) == 1
    assert invalid.items[0]["stage"] == "enrich"


# =========================================================================
# G4. Định dạng sai
# =========================================================================

@pytest.mark.parametrize("file,error_type,stage,contains", MALFORMED_CASES)
def test_malformed_input_raises_parse_error(file, error_type, stage, contains):
    """G4: định dạng sai -> ParseError, không phải ValidationError."""
    from adapter.normalizer import normalize
    from contracts.models import ParseError

    with pytest.raises(ParseError, match=contains):
        normalize(read(file))


@pytest.mark.parametrize("file,error_type,stage,contains", MALFORMED_CASES)
def test_malformed_input_goes_to_invalid_channel_at_normalize_stage(
        file, error_type, stage, contains):
    """G4: lỗi định dạng bị chặn ngay ở bước normalize."""
    invalid = InvalidMessageChannel()
    assert process(read(file), None, PriceRepository(), invalid) is None

    record = invalid.items[-1]
    assert record["stage"] == stage
    assert record["errorType"] == error_type
    assert contains in record["error"]


def test_unknown_source_is_rejected():
    """G4: nguồn không hỗ trợ -> ParseError."""
    from adapter.normalizer import normalize
    from contracts.models import ParseError

    with pytest.raises(ParseError):
        normalize(read("academic.json"), "KHONG_CO")


# =========================================================================
# G5. Content Filter - loại bỏ trường không cần thiết
# =========================================================================

def test_filter_output_matches_finance_sample():
    """G5: thông điệp gửi Finance phải khớp với file mẫu finance_out.json."""
    out = to_finance(enriched())
    assert out.to_json_dict() == load_json("finance_out.json")


def test_filter_removes_personal_and_unneeded_fields():
    """G5: các trường không cần thiết phải bị loại bỏ trước khi gửi Finance."""
    msg = enriched(
        studentName="Nguyen Van An",
        email="an.nv@univ.edu.vn",
        phone="0912345678",
        address="Ha Noi",
        className="KHMT-K67",
        grade=8.5,
    )
    data = to_finance(msg).to_json_dict()

    for gone in ("email", "phone", "address", "className", "grade",
                 "studentName", "source"):
        assert gone not in data, f"trường '{gone}' chưa bị Content Filter loại bỏ"


def test_filter_keeps_exactly_the_fields_finance_needs():
    """G5: đầu ra gửi Finance đúng 8 trường theo hợp đồng."""
    data = to_finance(enriched()).to_json_dict()
    assert set(data) == {
        "messageId", "studentId", "courseId", "credits", "semester",
        "unitPrice", "tuitionAmount", "currency",
    }


def test_filter_requires_enriched_data():
    """G5: chưa có đơn giá thì không được gửi Finance."""
    with pytest.raises(ValidationError):
        to_finance(canonical())


@pytest.mark.parametrize("field", ("unitPrice", "tuitionAmount"))
def test_filter_reports_missing_enriched_field(field):
    """G5: thiếu trường đã bổ sung thì lỗi phải nêu đúng tên trường."""
    msg = enriched()
    setattr(msg, field, None)
    with pytest.raises(ValidationError, match=field):
        to_finance(msg)


def test_filter_output_validates_against_finance_schema():
    """G5: thông điệp cuối cùng phải hợp lệ theo finance_message.schema.json."""
    jsonschema = pytest.importorskip("jsonschema")
    from contracts.schema_utils import validate_finance

    out = to_finance(enriched())
    validate_finance(out.to_json_dict())
    jsonschema.validate(out.to_json_dict(),
                        json.loads((SAMPLES.parent / "schemas" /
                                    "finance_message.schema.json")
                                   .read_text(encoding="utf-8")))


def test_filter_keeps_message_id_for_reconciliation():
    """G5: giữ messageId để Finance đối soát."""
    msg = enriched(messageId="b3f1c0de-0000-4000-8000-000000000001")
    assert to_finance(msg).messageId == msg.messageId


# =========================================================================
# G6. Tích hợp end-to-end
# =========================================================================

def _manifest():
    return json.loads(read("manifest.json"))["cases"]


@pytest.mark.parametrize("case", _manifest(), ids=lambda c: c["id"])
def test_manifest_case_end_to_end(case):
    """G6: mọi ca trong manifest.json chạy đúng kết quả mong đợi."""
    invalid = InvalidMessageChannel()
    out = process(read(case["file"]), None, PriceRepository(), invalid)
    expect = case["expect"]

    if expect["status"] == "ok":
        assert out is not None, invalid.items
        assert not invalid.items
        data = out.to_json_dict()
        for key in ("studentId", "courseId", "credits", "semester"):
            assert data[key] == expect[key], case["id"]
        assert Decimal(str(data["tuitionAmount"])) == Decimal(expect["tuitionAmount"])
    else:
        assert out is None, case["id"]
        record = invalid.items[-1]
        assert record["stage"] == expect["stage"], case["id"]
        assert record["errorType"] == expect["errorType"], case["id"]
        assert expect["contains"] in record["error"], case["id"]


def test_manifest_covers_the_four_required_test_categories():
    """G6: bộ ca mẫu phải phủ đủ 4 nhóm tình huống của đề bài."""
    cases = _manifest()
    stages = {c["expect"].get("stage") for c in cases if c["expect"]["status"] == "error"}
    assert stages == {"normalize", "validate", "enrich"}
    assert any(c["expect"]["status"] == "ok" for c in cases)


def test_pipeline_never_crashes_on_bad_input():
    """G6: mọi lỗi đều được đưa vào Invalid Message Channel thay vì làm sập chương trình."""
    invalid = InvalidMessageChannel()
    repo = PriceRepository()

    bad_inputs = [
        ("{not json", "ACADEMIC"),
        ("<not xml", "REGISTRAR"),
        ("student_id,course_code\n", "PORTAL"),
        ("", None),
        ("null", None),
    ]
    for raw, source in bad_inputs:
        assert process(raw, source, repo, invalid) is None

    assert len(invalid.items) == len(bad_inputs)
    for record in invalid.items:
        assert record["stage"] in ("normalize", "validate", "enrich")
        assert record["errorType"] in ("ParseError", "ValidationError", "EnrichmentError")


def test_invalid_channel_records_context():
    """G6: Invalid Message Channel phải lưu đủ ngữ cảnh để tra cứu."""
    invalid = InvalidMessageChannel()
    raw = read("academic.json").replace("IT4010", "XX9999")
    process(raw, "ACADEMIC", PriceRepository(), invalid)

    record = invalid.items[-1]
    assert record["source"] == "ACADEMIC"
    assert record["stage"] == "enrich"
    assert record["errorType"] == "EnrichmentError"
    assert record["error"]
    assert record["raw"] == raw


# =========================================================================
# G7. Finance receiver giả lập
# =========================================================================

def test_finance_receiver_collects_messages():
    """G7: Finance receiver nhận và lưu lại thông điệp đầu ra."""
    from finance_receiver.receiver import FinanceReceiver

    receiver = FinanceReceiver(verbose=False)
    out = process(read("academic.json"), None, PriceRepository())
    receiver.receive(out)

    assert len(receiver.received) == 1
    assert receiver.received[0]["studentId"] == "SV001"
    assert receiver.received[0]["tuitionAmount"] == 1350000


def test_finance_receiver_writes_jsonl_file(tmp_path):
    """G7: Finance receiver ghi ra file JSONL để làm bằng chứng cho báo cáo."""
    from finance_receiver.receiver import FinanceReceiver

    out_file = tmp_path / "finance_received.jsonl"
    receiver = FinanceReceiver(verbose=False, out_path=out_file)

    for file in ("academic.json", "registrar.xml", "portal.csv"):
        receiver.receive(process(read(file), None, PriceRepository()))

    lines = out_file.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 3

    payloads = [json.loads(line) for line in lines]
    assert [p["studentId"] for p in payloads] == ["SV001", "SV002", "SV003"]
    for payload in payloads:
        assert set(payload) == {
            "messageId", "studentId", "courseId", "credits", "semester",
            "unitPrice", "tuitionAmount", "currency",
        }


def test_finance_receiver_summary():
    """G7: summary() cho biết số tin đã nhận và tổng học phí."""
    from finance_receiver.receiver import FinanceReceiver

    receiver = FinanceReceiver(verbose=False)
    for file in ("academic.json", "registrar.xml", "portal.csv"):
        receiver.receive(process(read(file), None, PriceRepository()))

    summary = receiver.summary()
    assert summary["count"] == 3
    assert summary["totalTuition"] == Decimal("1350000") + Decimal("1800000") + Decimal("960000")
    assert len(summary["messageIds"]) == 3
    assert len(set(summary["messageIds"])) == 3


def test_finance_receiver_prints_when_verbose(capsys):
    """G7: chế độ verbose (mặc định) vẫn in ra console như trước."""
    from finance_receiver.receiver import FinanceReceiver

    receiver = FinanceReceiver()
    receiver.receive(process(read("academic.json"), None, PriceRepository()))

    captured = capsys.readouterr()
    assert "[Finance] nhận:" in captured.out
    assert "SV001" in captured.out


def test_demo_script_runs_end_to_end(tmp_path, monkeypatch, capsys):
    """G7: script demo chạy được và ghi ra đủ 2 file bằng chứng."""
    import tools.demo_tv3 as demo

    monkeypatch.setattr(demo, "OUTPUT", tmp_path)
    demo.main()

    out = capsys.readouterr()
    assert "TONG KET" in out.out

    finance_lines = (tmp_path / demo.FINANCE_NAME).read_text(encoding="utf-8").strip().splitlines()
    invalid_lines = (tmp_path / demo.INVALID_NAME).read_text(encoding="utf-8").strip().splitlines()

    assert len(finance_lines) == 4
    assert len(invalid_lines) == 10
    for line in finance_lines + invalid_lines:
        json.loads(line)  # mỗi dòng phải là JSON hợp lệ


def test_demo_script_output_files_are_valid_jsonl(tmp_path, monkeypatch):
    """G7: file kết quả của demo là JSONL hợp lệ, đúng cấu trúc từng dòng."""
    import tools.demo_tv3 as demo

    monkeypatch.setattr(demo, "OUTPUT", tmp_path)
    demo.main()

    for payload in (json.loads(line)
                    for line in (tmp_path / demo.FINANCE_NAME)
                    .read_text(encoding="utf-8").strip().splitlines()):
        assert set(payload) == {
            "messageId", "studentId", "courseId", "credits", "semester",
            "unitPrice", "tuitionAmount", "currency",
        }

    for record in (json.loads(line)
                   for line in (tmp_path / demo.INVALID_NAME)
                   .read_text(encoding="utf-8").strip().splitlines()):
        assert set(record) == {"source", "stage", "errorType", "error", "raw"}
        assert record["stage"] in ("normalize", "validate", "enrich")
        assert record["errorType"] in ("ParseError", "ValidationError", "EnrichmentError")


def test_demo_script_output_files_are_not_gitignored():
    """G7: file bằng chứng phải được commit được (không bị .gitignore chặn)."""
    from pathlib import Path
    import subprocess

    root = Path(__file__).resolve().parent.parent
    for name in ("output/finance_received.jsonl", "output/invalid_channel.jsonl"):
        result = subprocess.run(
            ["git", "check-ignore", "-q", name],
            cwd=root, capture_output=True,
        )
        assert result.returncode != 0, f"{name} đang bị .gitignore chặn"
