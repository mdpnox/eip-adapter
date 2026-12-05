"""TV1 - test Normalizer (test case #1 phần chuẩn hóa, #7)"""
import pytest

from adapter.normalizer import normalize
from contracts.models import ParseError
from tests.helpers import read


def test_academic():
    m = normalize(read("academic.json"), "ACADEMIC")
    assert (m.studentId, m.courseId, m.credits, m.semester) == ("SV001", "IT4010", 3, "2025.1")
    assert m.email == "an.nv@univ.edu.vn" and m.grade == 8.5


def test_registrar_semester_from_academic_year():
    m = normalize(read("registrar.xml"), "REGISTRAR")
    assert (m.studentId, m.courseId, m.credits, m.semester) == ("SV002", "IT3020", 4, "2025.1")
    assert m.address == "Ha Noi" and m.className == "KHMT-K67"


@pytest.mark.parametrize("year,term", [("2025-2026", "10"), ("2025oops", "1"), ("2025-2026", "0"), ("2025-2030", "1")])
def test_registrar_invalid_year_or_term_is_not_silently_rewritten(year, term):
    raw = read("registrar.xml").replace("2025-2026", year).replace("<Ky>1</Ky>", f"<Ky>{term}</Ky>")
    m = normalize(raw, "REGISTRAR")
    assert m.semester is None


def test_portal_semester_slash_to_dot():
    m = normalize(read("portal.csv"), "PORTAL")
    assert (m.studentId, m.courseId, m.credits, m.semester) == ("SV003", "IT4040", 2, "2025.1")
    assert m.phone == "0912345678"


def test_message_id_unique():
    a = normalize(read("academic.json"), "ACADEMIC")
    b = normalize(read("academic.json"), "ACADEMIC")
    assert a.messageId != b.messageId


@pytest.mark.parametrize(
    "raw,source",
    [("{not json", "ACADEMIC"), ("<a><b></a>", "REGISTRAR"), ("", "PORTAL"), ("{}", "UNKNOWN")],
)
def test_parse_error(raw, source):
    with pytest.raises(ParseError):
        normalize(raw, source)


def test_portal_header_is_case_and_space_insensitive():
    raw = "STUDENT_ID, Full_Name ,COURSE_CODE,Credit_Hours,TERM\nSV3,Le Van Cuong,IT4040,2,2025/1"
    m = normalize(raw)
    assert (m.studentId, m.studentName, m.courseId, m.credits, m.semester) == ("SV3", "Le Van Cuong", "IT4040", 2, "2025.1")


def test_portal_multiple_rows_rejected_not_silently_dropped():
    with pytest.raises(ParseError, match="1 dòng"):
        normalize(read("portal.csv") + "SV9,X,IT4010,3,2025/1\n")


def test_portal_blank_rows_are_ignored():
    m = normalize(read("portal.csv") + ",,,,,\n\n")
    assert m.studentId == "SV003"


def test_registrar_rejects_dtd_and_entities():
    bomb = '<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaaa">]><DangKyHocPhan><SinhVien><MaSinhVien>&a;</MaSinhVien></SinhVien></DangKyHocPhan>'
    with pytest.raises(ParseError, match="DTD"):
        normalize(bomb)
