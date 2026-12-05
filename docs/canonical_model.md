# Canonical Data Model (CDM) - phiên bản 1

Tài liệu thiết kế cho TV1. Dùng làm nền cho phần báo cáo "Canonical Data Model và Data Mapping".

## 1. Mục tiêu và nguyên tắc thiết kế

Ba hệ thống nguồn (Academic, Registrar, Portal) cùng mô tả một sự kiện **"sinh viên đăng ký một học phần"**
nhưng khác định dạng, tên trường, cách viết học kỳ. CDM là định dạng trung gian duy nhất mà mọi module phía sau làm việc.

| Nguyên tắc | Cách áp dụng |
|---|---|
| **Một mô hình trung gian thay vì dịch chéo** | 3 nguồn cần 3 bộ dịch (nguồn → CDM) + 1 bộ dịch (CDM → Finance) = 4. Nếu dịch chéo trực tiếp giữa các hệ thống sẽ cần N×(N−1). Thêm nguồn thứ 4 chỉ cần viết thêm đúng 1 translator |
| **Độc lập với nguồn** | Tên trường tiếng Anh, camelCase, không lấy tên của hệ thống nào (`studentId`, không phải `maSV`) |
| **Phẳng (flat)** | Mỗi message là một lần đăng ký một học phần nên không cần lồng. Dễ map, dễ lọc |
| **Một cách biểu diễn cho mỗi khái niệm** | `semester` luôn `YYYY.K`; tiền là số kèm `currency`; mã tín chỉ là số nguyên |
| **Tách trách nhiệm** | Normalizer chỉ *dịch*, Validator mới *phán xét*. Vì vậy các trường bắt buộc cho phép `null` ở giai đoạn đầu |
| **Truy vết được** | `messageId` (uuid) đi suốt pipeline đến tận Finance (Correlation Identifier) |
| **Bắt lỗi lệch hợp đồng sớm** | `additionalProperties: false` ở CDM và Finance: tên trường lạ bị phát hiện ngay |

## 2. Bốn giai đoạn của một thông điệp

Cùng một thực thể nhưng càng đi sâu pipeline càng có nhiều ràng buộc:

```
 nguồn thô ──Normalizer──▶ Canonical ──Validator──▶ Validated ──Enricher──▶ Enriched ──Filter──▶ FinanceMessage
   (TV1)                    (lenient)     (TV3)      (4 trường    (TV2)     (+ giá,      (TV3)     (chỉ trường
                                                      bắt buộc)             học phí)               Finance cần)
```

| Giai đoạn | Schema | Bắt buộc có | Ghi chú |
|---|---|---|---|
| 1. Canonical | `canonical_enrollment.schema.json` (gốc) | `messageId`, `source` | Trường nghiệp vụ được phép `null`/sai dạng |
| 2. Validated | cùng file, `$defs/Validated` | + `studentId`, `courseId`, `credits ≥ 1`, `semester` đúng `YYYY.K` | Đầu vào của Enricher |
| 3. Enriched | cùng file, `$defs/Enriched` | + `unitPrice > 0`, `currency`, `tuitionAmount ≥ 0` | Đầu vào của Content Filter |
| 4. FinanceMessage | `finance_message.schema.json` | 8 trường, **cấm mọi trường khác** | Đầu ra gửi Finance |

## 3. Từ điển dữ liệu

| Trường | Kiểu | Bắt buộc từ | Ràng buộc | Ai điền | Gửi Finance |
|---|---|---|---|---|---|
| `messageId` | string (uuid) | Canonical | uuid4 chữ thường | Normalizer | Có |
| `source` | string | Canonical | `ACADEMIC` \| `REGISTRAR` \| `PORTAL` | Normalizer | Không |
| `studentId` | string | Validated | ≤ 20 ký tự (Validator) | Normalizer | Có |
| `courseId` | string | Validated | ≤ 20 ký tự (Validator) | Normalizer | Có |
| `credits` | integer | Validated | ≥ 1 | Normalizer | Có |
| `semester` | string | Validated | `^\d{4}\.[1-3]$`, vd `2025.1` | Normalizer | Có |
| `studentName` | string | không | không giới hạn | Normalizer | Không |
| `email` | string | không | định dạng email | Normalizer | Không |
| `phone` | string | không | không giới hạn | Normalizer | Không |
| `address` | string | không | không giới hạn | Normalizer | Không |
| `className` | string | không | không giới hạn | Normalizer | Không |
| `grade` | number | không | không giới hạn | Normalizer | Không |
| `unitPrice` | number | Enriched | > 0 | Enricher | Có |
| `currency` | string | Enriched | ISO 4217, vd `VND` | Enricher | Có |
| `tuitionAmount` | number | Enriched | ≥ 0 | Enricher | Có |

## 4. Quy tắc chuẩn hóa (do Normalizer thực hiện)

| Vấn đề giữa các nguồn | Quy tắc |
|---|---|
| Tên trường khác nhau | Theo `contracts/mapping.md` |
| Học kỳ: `2025.1` / `2025/1` / `2025-2026` + `1` | Tất cả về `YYYY.K`; năm học lấy năm đầu |
| Chuỗi rỗng hoặc toàn khoảng trắng | Đổi thành `null` |
| Số không đọc được (`soTC = "abc"`) | `null` (Validator sẽ báo thiếu `credits`) |
| Trường nguồn không có | `null` |
| CSV Portal: header hoa/thường, có khoảng trắng | Vẫn đọc được (so khớp không phân biệt hoa/thường, cắt khoảng trắng) |
| CSV Portal có nhiều hơn 1 dòng dữ liệu | `ParseError` (không bỏ sót âm thầm); cần tách thành nhiều thông điệp trước |
| XML Registrar có năm học/kỳ sai định dạng | Chuẩn hóa `semester` thành `null` để Validator báo lỗi; không lấy tiền tố của giá trị sai để tạo kỳ có vẻ hợp lệ |
| XML Registrar có DTD/ENTITY | `ParseError` (chống tấn công mở rộng thực thể) |

## 5. Quy tắc nghiệp vụ JSON Schema không biểu diễn được

Các quy tắc này nằm trong code và được test, cần nêu trong báo cáo:

1. `tuitionAmount = credits × unitPrice` (Enricher; test `test_tuition_equals_credits_times_unit_price`).
2. `unitPrice` lấy từ nguồn dữ liệu phụ theo `courseId`; không có học phần thì `EnrichmentError`.
3. `messageId` là duy nhất cho mỗi lần chuẩn hóa.
4. Tiền dùng `Decimal` trong Python để tránh sai số số thực; khi ra JSON là số (nguyên nếu không có phần lẻ).
5. `studentId`, `courseId` tối đa 20 ký tự và `credits ≥ 1` do Validator kiểm tra; giai đoạn Canonical của schema cố ý không ràng buộc độ dài.

## 6. Các file schema

| File | Loại | Mô tả |
|---|---|---|
| `contracts/schemas/canonical_enrollment.schema.json` | JSON Schema 2020-12 | CDM, 3 giai đoạn trong `$defs` |
| `contracts/schemas/finance_message.schema.json` | JSON Schema 2020-12 | Đầu ra gửi Finance |
| `contracts/schemas/academic_input.schema.json` | JSON Schema 2020-12 | Hợp đồng đầu vào Academic |
| `contracts/schemas/portal_input.schema.json` | JSON Schema 2020-12 | Một dòng CSV của Portal sau khi parse |
| `contracts/schemas/registrar_input.xsd` | XSD | Hợp đồng đầu vào Registrar (XML) |
| `contracts/schema_utils.py` | Python | `validate_canonical(obj, stage)`, `validate_finance(obj)` |

Schema đầu vào dùng để **tài liệu hóa và kiểm tra tùy chọn**, pipeline không từ chối message dựa vào chúng:
thông điệp thiếu/sai trường nghiệp vụ vẫn đi qua Normalizer để Validator báo lỗi đúng chỗ, và message lỗi vào Invalid Message Channel. Lỗi cú pháp không thể parse (JSON/XML/CSV hỏng) vẫn bị Normalizer từ chối bằng `ParseError`.

```python
from contracts.schema_utils import validate_canonical, validate_finance
validate_canonical(msg.to_json_dict(), "Validated")   # raise jsonschema.ValidationError nếu sai
validate_finance(out.to_json_dict())
```

Kiểm tra XSD bằng dòng lệnh: `xmllint --noout --schema contracts/schemas/registrar_input.xsd contracts/samples/registrar.xml`

## 7. Quy ước thay đổi và phiên bản

- Sửa schema hoặc `models.py` phải đi qua pull request có đủ 3 người duyệt; cập nhật cả hai cùng lúc
  (`test_schema_properties_match_models` sẽ báo nếu hai bên lệch nhau).
- **Tương thích ngược** (thêm trường *tùy chọn*): giữ v1.
- **Phá vỡ** (đổi tên/kiểu, thêm trường bắt buộc): tăng phiên bản trong `$id` thành `v2`.
- **Thêm nguồn mới:** viết 1 hàm parse trả về các trường canonical, thêm giá trị vào `enum` của `source`,
  thêm 1 dòng cho `mapping.md`. Phần còn lại của pipeline không đổi.

## 8. Ví dụ

Canonical (sau Normalizer, từ Academic): `contracts/samples/canonical_ok.json`
Enriched (sau Enricher): `contracts/samples/canonical_enriched.json`
Gửi Finance (sau Content Filter): `contracts/samples/finance_out.json`
