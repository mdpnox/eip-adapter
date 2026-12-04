# Bảng mapping trường dữ liệu

> File này được **sinh tự động** từ `contracts/mapping.json` bằng `python tools/generate_mapping.py`. Đừng sửa tay.

## 1. Nguồn → Canonical

| Canonical | Kiểu | Nguồn gốc | Academic (JSON) | Registrar (XML) | Portal (CSV) | Quy tắc |
|---|---|---|---|---|---|---|
| `messageId` | string (uuid) | Normalizer sinh | — | — | — | T6: Normalizer sinh uuid4 |
| `source` | enum | Normalizer sinh | — | — | — | T5: gán theo kết quả của Router |
| `studentId` | string | Từ nguồn | `maSV` | `SinhVien/MaSinhVien` | `student_id` | T1 |
| `courseId` | string | Từ nguồn | `maHP` | `HocPhan/MaHocPhan` | `course_code` | T1 |
| `credits` | integer | Từ nguồn | `soTC` | `HocPhan/SoTinChi` | `credit_hours` | T2 |
| `semester` | string YYYY.K | Từ nguồn | `hocKy` | `KyHoc/NamHoc + KyHoc/Ky` | `term` | T4 |
| `studentName` | string | Từ nguồn | `hoTen` | `SinhVien/TenSinhVien` | `full_name` | T1 |
| `email` | string | Từ nguồn | `email` | (không có) | (không có) | T1 |
| `phone` | string | Từ nguồn | (không có) | (không có) | `phone` | T1 |
| `address` | string | Từ nguồn | (không có) | `SinhVien/DiaChi` | (không có) | T1 |
| `className` | string | Từ nguồn | (không có) | `SinhVien/Lop` | (không có) | T1 |
| `grade` | number | Từ nguồn | `diemQT` | (không có) | (không có) | T3 |
| `unitPrice` | number | Enricher điền | — | — | — | Enricher tra theo courseId |
| `currency` | string ISO 4217 | Enricher điền | — | — | — | Enricher lấy từ nguồn giá |
| `tuitionAmount` | number | Enricher điền | — | — | — | T7: credits × unitPrice |

## 2. Canonical → Finance

| Canonical | Gửi Finance? | Ghi chú |
|---|---|---|
| `messageId` | Có | Giữ lại để Finance đối soát |
| `source` | Không | Thông tin nội bộ của adapter |
| `studentId` | Có | Khóa định danh sinh viên |
| `courseId` | Có | Khóa định danh học phần |
| `credits` | Có | Cơ sở tính học phí |
| `semester` | Có | Kỳ phát sinh học phí |
| `studentName` | Không | Finance đối soát bằng studentId, không cần tên |
| `email` | Không | Dữ liệu cá nhân, không cần cho tính học phí |
| `phone` | Không | Dữ liệu cá nhân, không cần cho tính học phí |
| `address` | Không | Dữ liệu cá nhân, không cần cho tính học phí |
| `className` | Không | Không liên quan học phí |
| `grade` | Không | Không liên quan học phí |
| `unitPrice` | Có | Đơn giá 1 tín chỉ |
| `currency` | Có | Đơn vị tiền tệ |
| `tuitionAmount` | Có | Số tiền Finance cần ghi nhận |

## 3. Quy tắc biến đổi

| Mã | Quy tắc | Ví dụ |
|---|---|---|
| T1 | Cắt khoảng trắng đầu/cuối; chuỗi rỗng thành `null` | `"  SV001 "` → `"SV001"`; `""` → `null` |
| T2 | Số nguyên: đọc từ chuỗi hoặc số; không đọc được thành `null` | `"3"`, `3`, `3.0` → `3`; `"abc"` → `null` |
| T3 | Số thực (điểm): đọc từ chuỗi hoặc số; không đọc được thành `null` | `"8.5"` → `8.5` |
| T4 | Học kỳ về dạng `YYYY.K`; năm học `YYYY-YYYY` lấy năm đầu | `2025.1` → `2025.1`; `2025/1` → `2025.1`; `NamHoc=2025-2026` + `Ky=1` → `2025.1` |
| T5 | `source` gán theo nguồn mà Router nhận diện (hoặc nguồn được chỉ định) | XML gốc `DangKyHocPhan` → `REGISTRAR` |
| T6 | `messageId` sinh uuid4 cho mỗi lần chuẩn hóa | `b3f1c0de-0000-4000-8000-000000000001` |
| T7 | `tuitionAmount = credits × unitPrice` (kiểu `Decimal`) | `3 × 450000` → `1350000` |
| T8 | Content Filter chỉ giữ trường có "Gửi Finance" = Có | bỏ `email`, `phone`, `address`, `grade`... |

**Bốn trường bắt buộc** (Validator kiểm tra): `studentId`, `courseId`, `credits` (≥ 1), `semester` (đúng `YYYY.K`).

**Giới hạn:** `studentId`, `courseId` tối đa 20 ký tự (Validator). Mỗi thông điệp Portal chứa đúng 1 dòng dữ liệu CSV; header không phân biệt hoa/thường và khoảng trắng. XML Registrar không được chứa DTD/ENTITY.

Schema chính thức của mô hình chuẩn: `contracts/schemas/` (xem `docs/canonical_model.md`).
