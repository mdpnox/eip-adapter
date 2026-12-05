"""
TV1 - Message Translator: mỗi nguồn một translator, trả về dict các trường canonical.

Quy ước: KHÔNG kiểm tra trường bắt buộc ở đây (việc của Validator - TV3).
Giá trị không đọc được (vd. soTC = "abc") để None. Quy tắc biến đổi T1..T4 xem contracts/mapping.md.
Thêm nguồn mới = viết thêm 1 hàm translate_xxx và đăng ký vào TRANSLATORS (và router.py).
"""
import csv
import io
import json
import re
import xml.etree.ElementTree as ET
from typing import Callable, Dict, Optional

from contracts.models import ParseError

_SEMESTER_RE = re.compile(r"^\s*(\d{4})\s*[./\-]\s*(\d)\s*$")


# ---------- Quy tắc biến đổi dùng chung ----------
def clean(value) -> Optional[str]:
    """T1: cắt khoảng trắng; chuỗi rỗng -> None."""
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def to_int(value) -> Optional[int]:
    """T2: đọc số nguyên từ chuỗi/số; không đọc được -> None."""
    text = clean(value)
    if text is None:
        return None
    try:
        return int(text)
    except ValueError:
        try:
            number = float(text)
        except ValueError:
            return None
        return int(number) if number.is_integer() else None


def to_float(value) -> Optional[float]:
    """T3: đọc số thực; không đọc được -> None."""
    text = clean(value)
    if text is None:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def normalize_semester(value) -> Optional[str]:
    """T4: '2025.1' / '2025/1' / '2025-1' -> '2025.1'. Giá trị lạ giữ nguyên để Validator bắt."""
    text = clean(value)
    if text is None:
        return None
    match = _SEMESTER_RE.match(text)
    return f"{match.group(1)}.{match.group(2)}" if match else text


# ---------- Translator cho từng nguồn ----------
def translate_academic(raw: str) -> Dict:
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ParseError(f"Academic: JSON sai cú pháp: {exc}") from exc
    if not isinstance(data, dict):
        raise ParseError("Academic: JSON phải là một object")
    return {
        "studentId": clean(data.get("maSV")),
        "studentName": clean(data.get("hoTen")),
        "courseId": clean(data.get("maHP")),
        "credits": to_int(data.get("soTC")),
        "semester": normalize_semester(data.get("hocKy")),
        "grade": to_float(data.get("diemQT")),
        "email": clean(data.get("email")),
    }


def translate_registrar(raw: str) -> Dict:
    # Chặn DTD/ENTITY: ElementTree của thư viện chuẩn dễ bị tấn công mở rộng thực thể (billion laughs)
    if re.search(r"<!\s*(DOCTYPE|ENTITY)", raw, re.I):
        raise ParseError("Registrar: không chấp nhận DTD/ENTITY trong XML (nguy cơ tấn công mở rộng thực thể)")
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as exc:
        raise ParseError(f"Registrar: XML sai cú pháp: {exc}") from exc

    def text(path: str) -> Optional[str]:
        return clean(root.findtext(path))

    year, term = text("KyHoc/NamHoc"), text("KyHoc/Ky")
    semester = None
    if year and term:
        # Require complete year/term values; a prefix match can turn invalid
        # input such as term="10" into a plausible but incorrect semester.
        year_match = re.fullmatch(r"(\d{4})(?:-(\d{4}))?", year)
        term_match = re.fullmatch(r"[1-3]", term)
        consecutive_years = (
            year_match is not None
            and (year_match.group(2) is None or int(year_match.group(2)) == int(year_match.group(1)) + 1)
        )
        if consecutive_years and term_match:
            semester = f"{year_match.group(1)}.{term_match.group(0)}"

    return {
        "studentId": text("SinhVien/MaSinhVien"),
        "studentName": text("SinhVien/TenSinhVien"),
        "className": text("SinhVien/Lop"),
        "address": text("SinhVien/DiaChi"),
        "courseId": text("HocPhan/MaHocPhan"),
        "credits": to_int(text("HocPhan/SoTinChi")),
        "semester": semester,
    }


def translate_portal(raw: str) -> Dict:
    try:
        rows = list(csv.DictReader(io.StringIO(raw)))
    except csv.Error as exc:
        raise ParseError(f"Portal: CSV sai cú pháp: {exc}") from exc
    # bỏ dòng trống hoàn toàn (vd. ",,,,,")
    rows = [r for r in rows if any(isinstance(v, str) and v.strip() for v in r.values())]
    if not rows:
        raise ParseError("Portal: CSV không có dòng dữ liệu")
    if len(rows) > 1:
        # Không được lặng lẽ bỏ các dòng sau: dữ liệu học phí mà mất dòng là mất tiền.
        raise ParseError(
            f"Portal: CSV có {len(rows)} dòng dữ liệu, mỗi thông điệp chỉ được chứa 1 dòng "
            "(cần tách thành nhiều thông điệp trước khi chuẩn hóa)"
        )
    # Router không phân biệt hoa/thường và khoảng trắng ở header, translator cũng phải vậy
    row = {(key or "").strip().lower(): value for key, value in rows[0].items()}
    return {
        "studentId": clean(row.get("student_id")),
        "studentName": clean(row.get("full_name")),
        "courseId": clean(row.get("course_code")),
        "credits": to_int(row.get("credit_hours")),
        "semester": normalize_semester(row.get("term")),
        "phone": clean(row.get("phone")),
    }


TRANSLATORS: Dict[str, Callable[[str], Dict]] = {
    "ACADEMIC": translate_academic,
    "REGISTRAR": translate_registrar,
    "PORTAL": translate_portal,
}
