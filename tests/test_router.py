"""TV1 - test Content-Based Router"""
import pytest

from adapter.normalizer import detect_source, normalize
from contracts.models import ParseError
from tests.helpers import read


@pytest.mark.parametrize(
    "file,expected",
    [
        ("academic.json", "ACADEMIC"),
        ("registrar.xml", "REGISTRAR"),
        ("portal.csv", "PORTAL"),
        ("cases/registrar_minimal.xml", "REGISTRAR"),  # có khai báo <?xml ...?>
        ("cases/academic_malformed.json", "ACADEMIC"),  # hỏng cú pháp vẫn được định tuyến
        ("cases/registrar_malformed.xml", "REGISTRAR"),
    ],
)
def test_detect_samples(file, expected):
    assert detect_source(read(file)) == expected


def test_detect_tolerates_bom_whitespace_and_quoted_header():
    assert detect_source("\ufeff  \n" + read("academic.json")) == "ACADEMIC"
    assert detect_source('"student_id","course_code","credit_hours","term"\nSV1,IT4010,3,2025/1') == "PORTAL"
    assert detect_source("<!-- ghi chú --><DangKyHocPhan/>") == "REGISTRAR"


@pytest.mark.parametrize(
    "raw",
    ["", "   \n", "hello world", "<Khac/>", "a,b,c\n1,2,3", "student_id,full_name\nSV1,An"],
)
def test_detect_unknown_raises(raw):
    with pytest.raises(ParseError):
        detect_source(raw)


@pytest.mark.parametrize("source,file", [("ACADEMIC", "academic.json"), ("REGISTRAR", "registrar.xml"), ("PORTAL", "portal.csv")])
def test_auto_detect_equals_explicit_source(source, file):
    auto = normalize(read(file)).model_dump()
    explicit = normalize(read(file), source).model_dump()
    auto.pop("messageId"), explicit.pop("messageId")
    assert auto == explicit and auto["source"] == source


def test_forcing_wrong_source_raises():
    with pytest.raises(ParseError):
        normalize(read("academic.json"), "REGISTRAR")
    with pytest.raises(ParseError):
        normalize(read("registrar.xml"), "ACADEMIC")


def test_bom_in_csv_is_removed():
    msg = normalize("\ufeff" + read("portal.csv"))
    assert msg.studentId == "SV003"
