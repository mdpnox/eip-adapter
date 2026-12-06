# Kịch bản quay demo TV3

**Bài tập lớn môn Tích hợp hệ thống – Chủ đề 11**
Thành viên 3: Content Filter + Validation + Kiểm thử + Tích hợp

Tài liệu này là kịch bản trình bày để quay demo. Mỗi bước ghi rõ **lệnh cần chạy** và
**bạn sẽ thấy gì** trên màn hình. Nếu thấy khác với mô tả → dừng lại kiểm tra.

> **Chuẩn bị trước khi quay**
> - Mở terminal tại thư mục dự án, cửa sổ to (để log hiện đủ)
> - Font terminal: Consolas 13–14pt, nền tối — ảnh sẽ dễ đọc khi chèn vào báo cáo
> - Cài sẵn Pillow: `pip install pillow` (chỉ cần cho bước dựng ảnh minh hoạ)

---

## Bước 1 — Chuẩn bị nhánh (30 giây)

```powershell
git branch --show-current
git log --oneline -5
```

**Kỳ vọng:** nhánh `B24DCCC117_MongDucHieu`, hiển thị 4 commit của TV3 nằm trên đầu `main`.

**Nói:** *"Đây là nhánh riêng của em, phần của các thành viên khác không bị đụng tới."*

---

## Bước 2 — Chạy test suite (1 phút) ⭐ *điểm chính*

```powershell
pytest
```

**Kỳ vọng:**
```
============================= 223 passed in 1.39s =============================
```

**Nói:** *"Em viết 66 test mới cho phần Content Filter, Validator và tích hợp.
Tổng số test của cả nhóm đi từ 157 lên 223, tất cả đều xanh."*

> Ảnh minh hoạ: [`docs/images/pytest_results.png`](images/pytest_results.png)

---

## Bước 3 — Chạy bộ test riêng của TV3, xem nhóm test (1 phút)

```powershell
pytest tests/test_tv3_testcases.py -v
```

**Kỳ vọng:** 66 test, tên chia rõ theo 7 nhóm:
`test_valid_*` (G1) · `test_missing_*` (G2) · `test_unknown_*` (G3) · `test_malformed_*` (G4) ·
`test_filter_*` (G5) · `test_manifest_*` (G6) · `test_finance_*` / `test_demo_*` (G7)

**Nói:** *"Bộ test chia theo đúng 4 nhóm tình huống đề bài yêu cầu: thông điệp hợp lệ,
thiếu trường bắt buộc, tra cứu bổ sung thất bại, và định dạng sai."*

---

## Bước 4 — Demo end-to-end: 14 ca mẫu (2 phút) ⭐ *điểm chính*

```powershell
python tools/demo_tv3.py
```

**Kỳ vọng:**
```
==============================================================================
TV3 - DEMO END-TO-END: Normalizer -> Validator -> Enricher -> Filter -> Finance
==============================================================================

--- academic_ok  (academic.json) ---
[Finance] nhận: {"messageId": "...", "studentId": "SV001", "courseId": "IT4010",
  "credits": 3, "semester": "2025.1", "unitPrice": 450000, "tuitionAmount": 1350000,
  "currency": "VND"}
  [OK]   -> Finance | SV: SV001 | HP: IT4010 | 3 TC | 2025.1 | hoc phi: 1,350,000 VND

--- academic_missing_student  (cases/academic_missing_student.json) ---
  [LOI]  buoc 'validate' | ValidationError: Thiếu trường bắt buộc: studentId

--- academic_unknown_course  (cases/academic_unknown_course.json) ---
  [LOI]  buoc 'enrich' | EnrichmentError: Không tìm thấy đơn giá cho học phần 'XX9999'

==============================================================================
TONG KET
==============================================================================
  Tong so ca chay      : 14
  Gui thanh cong       : 4
  Vao Invalid Channel  : 10
  Tong hoc phi         : 5,460,000 VND
```

**Nói:** *"Em chạy 14 ca mẫu qua toàn bộ pipeline. 4 ca thành công đi tới Finance,
10 ca lỗi đều bị bắt và đưa vào Invalid Message Channel — không ca nào làm sập chương trình."*

**Chỉ vào 3 dòng lỗi tiêu biểu:**
- `buoc 'normalize'` → sai định dạng (TV1)
- `buoc 'validate'` → thiếu trường bắt buộc (**TV3**)
- `buoc 'enrich'` → tra cứu đơn giá thất bại (TV2)

> Ảnh minh hoạ: [`docs/images/demo_end_to_end.png`](images/demo_end_to_end.png)

---

## Bước 5 — Xem các thông điệp lỗi (1 phút)

```powershell
type output\invalid_channel.jsonl
```

**Kỳ vọng:** 10 dòng JSON, mỗi dòng có đủ 5 trường:
```json
{"source": "AUTO", "stage": "validate", "errorType": "ValidationError",
 "error": "Thiếu trường bắt buộc: studentId", "raw": "{...}"}
```

**Nói:** *"Mỗi thông điệp lỗi đều lưu kèm bước phát hiện lỗi, loại lỗi, thông báo chi tiết
và cả thông điệp gốc — để sau này sửa rồi chạy lại được."*

> Ảnh minh hoạ: [`docs/images/demo_invalid_channel.png`](images/demo_invalid_channel.png)

---

## Bước 6 — Xem thông điệp đã gửi Finance (30 giây)

```powershell
type output\finance_received.jsonl
```

**Kỳ vọng:** 4 dòng JSON, **mỗi dòng chỉ có 8 trường** — không có `email`, `phone`, `address`.

**Nói:** *"Đây là điểm chính của phần Content Filter: thông điệp đi tới Finance chỉ còn
đúng 8 trường cần thiết. Ba trường dữ liệu cá nhân — email, số điện thoại, địa chỉ —
đã bị loại bỏ hoàn toàn, cùng với điểm số và thông tin lớp."*

---

## Bước 7 — Minh hoạ Validator bằng dữ liệu thật (1 phút)

Chạy `pytest` với `-k` để lọc đúng nhóm test cần nói:

```powershell
pytest tests/test_tv3_testcases.py -v -k "missing or filter"
```

**Kỳ vọng:** các test của G2 (thiếu trường bắt buộc) và G5 (Content Filter) đều xanh.

Sau đó, mở file hợp đồng và chỉ vào phần mapping:

```powershell
notepad contracts\mapping.md
```

**Chỉ vào** cột "Gửi Finance" — nhấn mạnh đây là danh sách trường **do hợp đồng quy định**,
không phải do em tự chọn.

**Nói:** *"Danh sách trường được giữ lại bám đúng `contracts/mapping.md` và schema
`finance_message.schema.json` — schema bắt buộc `additionalProperties: false`,
tức là Finance sẽ từ chối thông điệp nếu có thừa trường."*

---

## Bước 8 — Dựng ảnh minh hoạ (30 giây)

```powershell
python tools/render_tv3_images.py
```

**Kỳ vọng:**
```
  docs\images\demo_end_to_end.png  (1080x951)
  docs\images\demo_invalid_channel.png  (1080x300)
  docs\images\pytest_results.png  (1080x552)
```

**Nói:** *"Ba ảnh này được dựng tự động từ log thật của lần chạy vừa rồi,
nên hình ảnh luôn khớp với kết quả thực tế."*

---

## Bước 9 — Chốt lại (30 giây)

```powershell
git status
git log --oneline main..B24DCCC117_MongDucHieu
```

**Kỳ vọng:** working tree sạch, danh sách chỉ gồm các commit của TV3.

**Nói:** *"Toàn bộ phần của em nằm trên nhánh riêng, không đụng vào phần của các thành viên khác."*

---

## Phụ lục — Các lệnh dự phòng

### Nếu muốn chạy lại pipeline chính của nhóm

```powershell
python main.py
```

**Kỳ vọng:** `Tổng kết: 4 gửi Finance, 10 vào Invalid Message Channel` — giống hệt script demo.

> Nói thêm: *"Script demo của em và `main.py` của nhóm cho ra cùng một kết quả,
> nên phần của em đã ghép nối đúng vào pipeline chung chứ không phải một đường riêng."*

### Nếu muốn xem toàn bộ ca mẫu và kết quả mong đợi

```powershell
notepad contracts\samples\manifest.json
```

File này liệt kê 14 ca với `expect.stage`, `expect.errorType` và `expect.contains`
— bộ test của em dùng chính file này làm chuẩn đối chiếu.

### Nếu cần chạy lại một test cụ thể

```powershell
pytest tests/test_tv3_testcases.py::test_missing_required_field_is_rejected -v
```

---

## Danh sách bằng chứng cần có trong báo cáo

| # | Bằng chứng | Nguồn |
|---|---|---|
| 1 | Log chạy end-to-end 14 ca | [`docs/images/demo_end_to_end.png`](images/demo_end_to_end.png) |
| 2 | 10 thông điệp lỗi vào Invalid Channel | [`docs/images/demo_invalid_channel.png`](images/demo_invalid_channel.png) |
| 3 | Kết quả 223 test pass | [`docs/images/pytest_results.png`](images/pytest_results.png) |
| 4 | Log văn bản đầy đủ | [`docs/demo_log.txt`](demo_log.txt) |
| 5 | File JSONL thông điệp gửi Finance | `output/finance_received.jsonl` |
| 6 | File JSONL thông điệp lỗi | `output/invalid_channel.jsonl` |

> **Lưu ý về ảnh:** ba ảnh PNG ở trên được **dựng tự động từ log thật**
> bằng `tools/render_tv3_images.py`. Nếu bạn muốn ảnh chụp màn hình thật
> (có con trỏ chuột, thanh tiêu đề terminal) thì dùng công cụ chụp màn hình
> của Windows: `Win + Shift + S` rồi chụp vùng terminal ngay khi chạy
> các bước 2, 4, 5.
