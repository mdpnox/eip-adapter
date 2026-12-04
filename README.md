# EIP Integration Adapter (Python)

Bài tập lớn môn Tích hợp hệ thống - Chủ đề 11: Chuẩn hóa và chuyển đổi thông điệp bằng Enterprise Integration Patterns.

Nhận 3 mẫu thông điệp đăng ký học phần có cấu trúc khác nhau (Academic JSON, Registrar XML, Portal CSV),
chuẩn hóa về một định dạng chung, tra đơn giá để tính học phí, loại bỏ trường không cần thiết rồi gửi sang Finance.

```
[Academic]  ─┐
[Registrar] ─┼→ Normalizer → Validator → Content Enricher → Content Filter → [Finance]
[Portal]    ─┘    (TV1)       (TV3)          (TV2)             (TV3)
                          lỗi ở bất kỳ bước nào → Invalid Message Channel
```

## Chạy thử

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py     # demo end-to-end trên 14 ca mẫu (contracts/samples/manifest.json)
pytest             # chạy toàn bộ test
```

## Cấu trúc

| Thư mục | Nội dung | Phụ trách |
|---|---|---|
| `contracts/` | Canonical model, exception, file mẫu, bảng mapping, **JSON Schema/XSD** (`schemas/`). **Sửa qua PR có đủ 3 người duyệt** | Chung (TV1 cầm bút) |
| `adapter/normalizer/` | `router.py` (Content-Based Router), `translators.py` (3 Message Translator), `normalizer.py` | TV1 |
| `adapter/enricher/` | Content Enricher + `PriceRepository` | TV2 |
| `adapter/filter_validator/` | Validator + Content Filter | TV3 |
| `adapter/pipeline.py` | Ghép pipeline + Invalid Message Channel | Chung |
| `finance_receiver/` | Finance giả lập | TV3 |
| `data/pricing.json` | Nguồn dữ liệu phụ (đơn giá) | TV2 |
| `tests/` | Test đơn vị + tích hợp | Mỗi người test phần mình |
| `tools/` | `generate_mapping.py`: sinh `mapping.md` / `mapping.csv` từ `contracts/mapping.json` | TV1 |
| `docs/` | Phân công, khung báo cáo, `canonical_model.md` (thiết kế CDM) | Chung |

Xem `docs/TASKS.md` để biết checklist từng người.
