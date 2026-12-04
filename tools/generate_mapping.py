"""
Sinh contracts/mapping.md và contracts/mapping.csv từ contracts/mapping.json.

    python tools/generate_mapping.py

mapping.md dùng cho repo/báo cáo, mapping.csv (UTF-8 BOM) mở thẳng bằng Excel để dán vào báo cáo.
"""
import csv
import json
from pathlib import Path

CONTRACTS = Path(__file__).resolve().parent.parent / "contracts"
JSON_PATH = CONTRACTS / "mapping.json"
MD_PATH = CONTRACTS / "mapping.md"
CSV_PATH = CONTRACTS / "mapping.csv"

ORIGIN_LABEL = {"generated": "Normalizer sinh", "enricher": "Enricher điền", "source": "Từ nguồn"}

TRANSFORM_RULES = [
    ("T1", "Cắt khoảng trắng đầu/cuối; chuỗi rỗng thành `null`", '`"  SV001 "` → `"SV001"`; `""` → `null`'),
    ("T2", "Số nguyên: đọc từ chuỗi hoặc số; không đọc được thành `null`", '`"3"`, `3`, `3.0` → `3`; `"abc"` → `null`'),
    ("T3", "Số thực (điểm): đọc từ chuỗi hoặc số; không đọc được thành `null`", '`"8.5"` → `8.5`'),
    ("T4", "Học kỳ về dạng `YYYY.K`; năm học `YYYY-YYYY` lấy năm đầu",
     "`2025.1` → `2025.1`; `2025/1` → `2025.1`; `NamHoc=2025-2026` + `Ky=1` → `2025.1`"),
    ("T5", "`source` gán theo nguồn mà Router nhận diện (hoặc nguồn được chỉ định)", "XML gốc `DangKyHocPhan` → `REGISTRAR`"),
    ("T6", "`messageId` sinh uuid4 cho mỗi lần chuẩn hóa", "`b3f1c0de-0000-4000-8000-000000000001`"),
    ("T7", "`tuitionAmount = credits × unitPrice` (kiểu `Decimal`)", "`3 × 450000` → `1350000`"),
    ("T8", "Content Filter chỉ giữ trường có \"Gửi Finance\" = Có", "bỏ `email`, `phone`, `address`, `grade`..."),
]


def load_rows() -> list:
    return json.loads(JSON_PATH.read_text(encoding="utf-8"))["rows"]


def _src(value, row) -> str:
    if value:
        return f"`{value}`"
    return "—" if row["origin"] != "source" else "(không có)"


def render_markdown(rows: list) -> str:
    out = [
        "# Bảng mapping trường dữ liệu",
        "",
        "> File này được **sinh tự động** từ `contracts/mapping.json` bằng `python tools/generate_mapping.py`. Đừng sửa tay.",
        "",
        "## 1. Nguồn → Canonical",
        "",
        "| Canonical | Kiểu | Nguồn gốc | Academic (JSON) | Registrar (XML) | Portal (CSV) | Quy tắc |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        out.append(
            f"| `{r['canonical']}` | {r['type']} | {ORIGIN_LABEL[r['origin']]} | "
            f"{_src(r['academic'], r)} | {_src(r['registrar'], r)} | {_src(r['portal'], r)} | {r['rule']} |"
        )
    out += [
        "",
        "## 2. Canonical → Finance",
        "",
        "| Canonical | Gửi Finance? | Ghi chú |",
        "|---|---|---|",
    ]
    for r in rows:
        out.append(f"| `{r['canonical']}` | {'Có' if r['finance'] else 'Không'} | {r['financeNote']} |")
    out += [
        "",
        "## 3. Quy tắc biến đổi",
        "",
        "| Mã | Quy tắc | Ví dụ |",
        "|---|---|---|",
    ]
    out += [f"| {code} | {rule} | {example} |" for code, rule, example in TRANSFORM_RULES]
    out += [
        "",
        "**Bốn trường bắt buộc** (Validator kiểm tra): `studentId`, `courseId`, `credits` (≥ 1), `semester` (đúng `YYYY.K`).",
        "",
        "**Giới hạn:** `studentId`, `courseId` tối đa 20 ký tự (Validator). Mỗi thông điệp Portal chứa đúng 1 dòng dữ liệu CSV; "
        "header không phân biệt hoa/thường và khoảng trắng. XML Registrar không được chứa DTD/ENTITY.",
        "",
        "Schema chính thức của mô hình chuẩn: `contracts/schemas/` (xem `docs/canonical_model.md`).",
        "",
    ]
    return "\n".join(out)


def write_csv(rows: list) -> None:
    with open(CSV_PATH, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Canonical", "Kiểu", "Nguồn gốc", "Academic", "Registrar", "Portal", "Gửi Finance", "Quy tắc", "Ghi chú Finance"])
        for r in rows:
            writer.writerow([
                r["canonical"], r["type"], ORIGIN_LABEL[r["origin"]],
                r["academic"] or "", r["registrar"] or "", r["portal"] or "",
                "Có" if r["finance"] else "Không", r["rule"], r["financeNote"],
            ])


def main() -> None:
    rows = load_rows()
    MD_PATH.write_text(render_markdown(rows), encoding="utf-8")
    write_csv(rows)
    print(f"Đã ghi {MD_PATH.name} và {CSV_PATH.name} ({len(rows)} trường)")


if __name__ == "__main__":
    main()
