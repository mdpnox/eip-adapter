"""
TV1 - Content-Based Router: nhìn NỘI DUNG thông điệp để quyết định nguồn / translator.

    detect_source(raw) -> "ACADEMIC" | "REGISTRAR" | "PORTAL"
    raises ParseError nếu không nhận diện được.

Luật định tuyến (kiểm tra theo thứ tự):
    1. Ký tự đầu là '{' hoặc '['            -> JSON  -> ACADEMIC
    2. Ký tự đầu là '<'  và phần tử gốc là <DangKyHocPhan> -> XML -> REGISTRAR
    3. Dòng đầu (header CSV) chứa student_id, course_code, credit_hours, term -> PORTAL
Router chỉ nhận diện, KHÔNG parse đầy đủ: thông điệp hỏng cú pháp vẫn được định tuyến
và translator tương ứng sẽ báo ParseError với thông báo cụ thể.
"""
import re

from contracts.models import ParseError

_XML_NOISE_RE = re.compile(r"<\?.*?\?>|<!--.*?-->|<!DOCTYPE[^>]*>", re.S)
_XML_ROOT_RE = re.compile(r"<\s*([A-Za-z_][\w.\-]*)")

XML_ROOTS = {"DangKyHocPhan": "REGISTRAR"}
PORTAL_HEADER = {"student_id", "course_code", "credit_hours", "term"}


def detect_source(raw: str) -> str:
    text = (raw or "").lstrip("\ufeff \t\r\n")
    if not text:
        raise ParseError("Router: thông điệp rỗng")

    first = text[0]
    if first in "{[":
        return "ACADEMIC"

    if first == "<":
        match = _XML_ROOT_RE.search(_XML_NOISE_RE.sub("", text))
        root = match.group(1) if match else None
        if root in XML_ROOTS:
            return XML_ROOTS[root]
        raise ParseError(f"Router: XML có phần tử gốc không hỗ trợ: {root!r}")

    header = {col.strip().strip('"').lower() for col in text.splitlines()[0].split(",")}
    if PORTAL_HEADER <= header:
        return "PORTAL"

    raise ParseError("Router: không nhận diện được định dạng (không phải JSON Academic, XML Registrar hay CSV Portal)")
