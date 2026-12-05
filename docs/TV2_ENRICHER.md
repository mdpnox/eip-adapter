# TV2 – Content Enricher và Pricing REST API

## 1. Chức năng đã triển khai

- Xây dựng Pricing Service bằng FastAPI.
- Tra cứu đơn giá tín chỉ thông qua REST API.
- Tích hợp RestPriceRepository với Content Enricher.
- Bổ sung đơn giá, đơn vị tiền tệ và tổng học phí vào thông điệp chuẩn.
- Xử lý HTTP 404, HTTP 503, timeout và lỗi kết nối.
- Retry tối đa 2 lần khi xảy ra lỗi tạm thời.
- Kiểm tra dữ liệu đơn giá không hợp lệ.
- Giá đơn vị VND phải là số nguyên dương; giá dạng chuỗi số nguyên được chấp nhận nhất quán ở JSON và REST.
- Lỗi dữ liệu cấu hình trả HTTP 500 và không retry; chỉ lỗi tạm thời như timeout/503 mới retry.
- Giữ tương thích với chế độ JSON ban đầu.

## 2. Cài đặt thư viện

```powershell
python -m pip install -r requirements.txt
```

## 3. Khởi động Pricing Service

Terminal 1:

```powershell
python -m uvicorn adapter.enricher.pricing_service:app --port 8001
```

Swagger UI: http://127.0.0.1:8001/docs

## 4. Chạy Integration Adapter

Terminal 2:

```powershell
python main.py --pricing rest
```

Chế độ JSON ban đầu:

```powershell
python main.py --pricing json
```

## 5. Kiểm thử Timeout

Dừng Pricing Service và thiết lập:

```powershell
$env:PRICING_DELAY_SECONDS = "5"
$env:PRICING_FORCE_ERROR = "0"
python -m uvicorn adapter.enricher.pricing_service:app --port 8001
```

## 6. Kiểm thử HTTP 503

Dừng Pricing Service và thiết lập:

```powershell
$env:PRICING_DELAY_SECONDS = "0"
$env:PRICING_FORCE_ERROR = "1"
python -m uvicorn adapter.enricher.pricing_service:app --port 8001
```

## 7. Khôi phục trạng thái bình thường

```powershell
$env:PRICING_DELAY_SECONDS = "0"
$env:PRICING_FORCE_ERROR = "0"
python -m uvicorn adapter.enricher.pricing_service:app --port 8001
```

## 8. Kiểm thử tự động

```powershell
python -m pytest -v
```

Bộ kiểm thử bao gồm các ca cho Pricing Service và RestPriceRepository: tra cứu thành công, không tìm thấy học phần, đơn giá/tiền tệ sai, timeout, lỗi kết nối và retry.

Các bài kiểm thử tự động không yêu cầu khởi động Pricing Service.

## 9. Cấu hình mặc định

- Địa chỉ Pricing Service: http://127.0.0.1:8001
- Timeout: 3 giây.
- Retry: 2 lần.
- Khoảng nghỉ giữa các lần retry: 1 giây.
- Tổng số lần gọi tối đa: 3 lần.

## 10. Phạm vi tích hợp

Giữ nguyên Canonical Data Model, Normalizer, Validator, Content Filter và Finance Receiver.

Nguồn dữ liệu REST API sử dụng file data/pricing.json để lưu trữ đơn giá.
