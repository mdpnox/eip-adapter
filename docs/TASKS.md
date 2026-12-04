# Phân công và checklist

Code trong repo là **bản chạy được tối thiểu** để cả nhóm có điểm xuất phát.
Mỗi người nâng cấp phần của mình (xem mục "Gợi ý mở rộng") và viết thêm test.

## TV1 - Normalizer + Canonical Model  (`adapter/normalizer/`, `contracts/`)
- [x] Thiết kế schema (JSON Schema/XSD): xem `contracts/schemas/`, `docs/canonical_model.md`
- [ ] Rà soát `contracts/models.py`, `mapping.md`, schema cùng cả nhóm
- [x] Normalizer: 3 translator + Content-Based Router (`adapter/normalizer/`)
- [x] Bảng mapping (`contracts/mapping.json` → `mapping.md`, `mapping.csv`) và 14 ca dữ liệu mẫu (`contracts/samples/manifest.json`)
- [ ] Vẽ sơ đồ kiến trúc / luồng thông điệp (`docs/`)
- [ ] Báo cáo: EIP, Message Transformation, Data Mapping, Canonical Data Model (bản nháp đã có trong Claude Doc, cần bổ sung ảnh chụp/số liệu của nhóm)
- Gợi ý mở rộng: nhận CSV nhiều dòng, thêm nguồn thứ 4, JSON Schema/XSD cho input

## TV2 - Content Enricher + nguồn phụ  (`adapter/enricher/`, `data/`)
- [ ] Mở rộng `pricing.json` (đơn giá theo ngành/khóa) hoặc chuyển sang SQLite/REST giả lập
- [ ] Xử lý lỗi: không có học phần, nguồn phụ hỏng/chậm (timeout, retry)
- [ ] Báo cáo: pattern Content Enricher, thiết kế nguồn phụ, xử lý ngoại lệ
- Gợi ý mở rộng: cache giá, làm tròn tiền, nhiều loại tiền tệ

## TV3 - Content Filter + Validator + Test + Tích hợp  (`adapter/filter_validator/`, `finance_receiver/`, `tests/`)
- [ ] Hoàn thiện Validator và Content Filter
- [ ] Bộ test case (bảng 7 tình huống ở Bước 0), chụp log/ảnh cho báo cáo
- [ ] Hoàn thiện `finance_receiver`, quay demo
- [ ] Làm slide thuyết trình
- Gợi ý mở rộng: ghi Invalid Message Channel ra file `.jsonl`, báo cáo coverage

## Chung
- `contracts/` chỉ sửa qua pull request có đủ 3 người duyệt
- Nhánh: `tv1-normalizer`, `tv2-enricher`, `tv3-filter`; `main` luôn chạy được (`pytest` xanh)
