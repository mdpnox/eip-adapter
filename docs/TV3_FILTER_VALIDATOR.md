# TV3 – Content Filter, Validator và Tích hợp

**Bài tập lớn môn Tích hợp hệ thống – Chủ đề 11: Chuẩn hóa và chuyển đổi thông điệp bằng Enterprise Integration Patterns**

Phần báo cáo của Thành viên 3 (TV3). Các mục 7, 8, 9 trong khung báo cáo chung (`docs/report_outline.md`).

---

## 1. Phạm vi và vị trí của TV3 trong kiến trúc

Adapter xử lý thông điệp qua chuỗi EIP sau. TV3 phụ trách **3 vị trí được tô đậm**:

```
[Academic]  ─┐
[Registrar] ─┼→ Normalizer → **Validator** → Content Enricher → **Content Filter** → [Finance]
[Portal]    ─┘    (TV1)       **(TV3)**         (TV2)             **(TV3)**
                          lỗi ở bất kỳ bước nào → **Invalid Message Channel (TV3)**
```

| Hạng mục | Thành phần | File |
|---|---|---|
| Kiểm tra dữ liệu bắt buộc | Validator | `adapter/filter_validator/validator.py` |
| Loại bỏ trường không cần thiết | Content Filter | `adapter/filter_validator/content_filter.py` |
| Nhận thông điệp đầu ra | Finance receiver (giả lập) | `finance_receiver/receiver.py` |
| Bộ test case | 7 nhóm tình huống | `tests/test_tv3_testcases.py` |
| Ghép nối end-to-end | Script demo | `tools/demo_tv3.py` |

**Nguyên tắc phối hợp với TV1/TV2:**

- Validator **không** phán xét lúc dịch. Normalizer (TV1) chỉ *dịch*, mọi trường nghiệp vụ đều được phép `null` ở giai đoạn Canonical. Việc phán xét là của Validator.
- Validator **không** tra đơn giá. Việc này thuộc Content Enricher (TV2). Validator chỉ đảm bảo 4 trường bắt buộc có mặt và đúng kiểu.
- Content Filter **không** kiểm tra lại nghiệp vụ. Nó chỉ cắt từ canonical xuống đúng 8 trường mà Finance cần.
- Cả ba đều dùng chung bộ exception trong `contracts/models.py`: `ValidationError` cho dữ liệu sai, `ParseError` cho định dạng sai, `EnrichmentError` cho tra cứu thất bại — cùng gốc `IntegrationError` để pipeline bắt được.

---

## 2. Pattern Content Filter

### 2.1. Content Filter là gì trong EIP

Content Filter loại bỏ những phần dữ liệu mà người nhận (Finance) **không cần**, nhằm:

1. **Giảm tải và giảm rủi ro lộ dữ liệu** — thông điệp chỉ mang đúng thông tin cần thiết.
2. **Tách rời hợp đồng giữa hai hệ thống** — Finance không phải biết về `email`, `address`… nên Canonical có thể đổi cấu trúc mà Finance không bị ảnh hưởng.
3. **Định hình lại thông điệp** — đầu ra có đúng hình dạng mà hệ thống đích yêu cầu.

Trong bài này, Content Filter là bước cuối cùng trước khi gửi sang Finance, nằm **sau** Validator và Enricher (thứ tự này có chủ ý — xem mục 2.3).

### 2.2. Các trường được giữ lại và các trường bị loại bỏ

Nguồn chuẩn: `contracts/mapping.md` mục 2 và `contracts/schemas/finance_message.schema.json`
(`additionalProperties: false` — mọi trường ngoài danh sách đều bị từ chối).

| Trường canonical | Gửi Finance? | Lý do |
|---|---|---|
| `messageId` | ✅ Có | Giữ để Finance đối soát (Correlation Identifier) |
| `studentId` | ✅ Có | Khoá định danh sinh viên |
| `courseId` | ✅ Có | Khoá định danh học phần |
| `credits` | ✅ Có | Cơ sở tính học phí |
| `semester` | ✅ Có | Kỳ phát sinh học phí |
| `unitPrice` | ✅ Có | Đơn giá 1 tín chỉ |
| `tuitionAmount` | ✅ Có | Số tiền Finance cần ghi nhận |
| `currency` | ✅ Có | Đơn vị tiền tệ |
| `studentName` | ❌ Không | Finance đối soát bằng `studentId`, không cần tên |
| `email` | ❌ Không | **Dữ liệu cá nhân**, không cần cho tính học phí |
| `phone` | ❌ Không | **Dữ liệu cá nhân**, không cần cho tính học phí |
| `address` | ❌ Không | **Dữ liệu cá nhân**, không cần cho tính học phí |
| `className` | ❌ Không | Không liên quan học phí |
| `grade` | ❌ Không | Không liên quan học phí |
| `source` | ❌ Không | Thông tin nội bộ của adapter, Finance không cần biết |

**Kết quả: thông điệp đầu ra có đúng 8 trường.** Ba trường dữ liệu cá nhân
(`email`, `phone`, `address`) không bao giờ tới Finance.

### 2.3. Vì sao Content Filter đặt sau Validator và Enricher

Đây là điểm thiết kế quan trọng, và là lý do thứ tự trong pipeline không được đảo:

| Nếu Filter đặt **trước** Validator | Nếu Filter đặt **sau** Validator + Enricher (cách đang làm) |
|---|---|
| Thông điệp thiếu `studentId` vẫn có thể lọt sang Finance vì Filter chỉ cắt trường thừa, không kiểm tra trường thiếu | Validator chặn trước: thiếu trường bắt buộc → `ValidationError`, chưa tới được Filter |
| Filter sẽ cắt mất `unitPrice`/`tuitionAmount` vì lúc đó chúng còn là `null` → không thể tính học phí | Enricher điền giá **trước**, nên Filter cắt trường thừa mà vẫn giữ đủ dữ liệu tài chính |
| Content Filter bị "ôm" cả trách nhiệm kiểm tra dữ liệu | Mỗi pattern một trách nhiệm — dễ kiểm thử, dễ truy vết |

**Nguyên tắc:** Content Filter **chỉ lọc**, không **phán xét**. Nó đảm bảo thông điệp đầu ra có đúng hình dạng; còn việc thông điệp có *đúng* hay không là trách nhiệm của Validator (và Enricher cho phần giá).

### 2.4. Cơ chế hoạt động

```python
_NEEDED = ("messageId", "studentId", "courseId", "credits", "semester",
           "unitPrice", "tuitionAmount")

def to_finance(msg):
    missing = [f for f in _NEEDED if getattr(msg, f) is None]
    if missing:
        raise ValidationError(f"Chưa đủ dữ liệu để gửi Finance, thiếu: {', '.join(missing)}")
    return FinanceMessage(..., currency=msg.currency or "VND")
```

Ba điều kiện mà Content Filter đảm bảo:

1. **Đủ trường** — thiếu bất kỳ trường nào trong 7 trường bắt buộc thì raise `ValidationError` kèm tên trường thiếu (không gửi tin thiếu chỗ sang Finance).
2. **Đúng 8 trường** — dựng `FinanceMessage` từ danh sách trường cho trước, không copy nguyên dict.
3. **Tuân thủ hợp đồng** — đầu ra validate được bằng `finance_message.schema.json` (`additionalProperties: false`).

---

## 3. Pattern Validator – kiểm tra dữ liệu bắt buộc

### 3.1. Nguyên tắc tách trách nhiệm

> Normalizer chỉ *dịch*, Validator mới *phán xét*.

Vì vậy ở giai đoạn Canonical, mọi trường nghiệp vụ đều được phép `null` hoặc sai dạng. Nếu Normalizer tự kiểm tra, thông điệp lỗi sẽ bị chặn quá sớm và không bao giờ tới được Validator — sai chỗ báo lỗi, và báo cáo kiểm thử sẽ không phản ánh đúng điều kiện của từng hệ thống nguồn.

### 3.2. Các quy tắc kiểm tra

| Quy tắc | Kiểm tra | Thông báo lỗi |
|---|---|---|
| **4 trường bắt buộc** | `studentId`, `courseId`, `credits`, `semester` khác `None` và khác `""` | `Thiếu trường bắt buộc: studentId, courseId` |
| **Độ dài mã** | `studentId`, `courseId` ≤ 20 ký tự | `studentId dài tối đa 20 ký tự, nhận được 21 ký tự` |
| **Số tín chỉ** | `credits` ≥ 1 | `credits phải là số nguyên dương, nhận được 0` |
| **Học kỳ** | `semester` khớp `^\d{4}\.[1-3]$` | `semester phải có dạng YYYY.K với K từ 1 đến 3 (vd. 2025.1), nhận được 'HK1'` |

Ba điểm cần lưu ý:

- **Chuỗi rỗng cũng được coi là thiếu.** `studentId = ""` bị xử lý như `None`, vì trong dữ liệu CSV/JSON thực tế, ô trống thường là `""` chứ không phải `null`.
- **Thông báo lỗi luôn nêu tên trường.** Đây là yêu cầu bắt buộc để tra cứu: `manifest.json` kiểm tra bằng điều kiện `expect.contains` là tên trường.
- **Báo nhiều lỗi cùng lúc.** Nếu thiếu cả `studentId` và `courseId`, thông báo liệt kê cả hai — giúp người đọc sửa một lần thay vì sửa lần lượt.

### 3.3. Ranh giới với các stage khác

| Lỗi | Do ai phát hiện | Exception |
|---|---|---|
| JSON/XML/CSV hỏng cú pháp | Normalizer (TV1) | `ParseError` |
| Thiếu/sai trường bắt buộc | **Validator (TV3)** | `ValidationError` |
| Học phần không có trong bảng giá | Content Enricher (TV2) | `EnrichmentError` |
| Không đủ dữ liệu để gửi Finance | **Content Filter (TV3)** | `ValidationError` |

Cả bốn loại đều kế thừa `IntegrationError`, nên `adapter/pipeline.py` bắt được bằng một `except` và đưa vào Invalid Message Channel.

---

## 4. Invalid Message Channel

### 4.1. Vì sao cần kênh lỗi riêng

Một thông điệp hỏng **không được làm sập cả pipeline**. Nếu adapter dừng lại ở tin lỗi đầu tiên thì 13 tin hợp lệ còn lại sẽ không bao giờ được xử lý — mất dữ liệu học phí.

Invalid Message Channel là nơi gom mọi tin lỗi lại, kèm **ngữ cảnh đầy đủ** để tra cứu:

```json
{
  "source": "ACADEMIC",
  "stage": "validate",
  "errorType": "ValidationError",
  "error": "Thiếu trường bắt buộc: studentId",
  "raw": "{\n  \"hoTen\": \"Khong Ro Ma\", ... }"
}
```

| Trường | Ý nghĩa |
|---|---|
| `source` | Nguồn gốc thông điệp (`AUTO` nếu Router tự nhận diện) |
| `stage` | Bước nào trong pipeline đã phát hiện lỗi (`normalize`/`validate`/`enrich`/`filter`) |
| `errorType` | Lớp exception → phân loại lỗi |
| `error` | Thông báo chi tiết, có nêu tên trường bị lỗi |
| `raw` | Thông điệp gốc, để đối chiếu và xử lý lại (replay) |

Nhờ có `stage` và `raw`, một tin lỗi vẫn có thể **sửa và chạy lại** thông qua pipeline mà không cần truy vết ngược.

### 4.2. Ghi ra file

`InvalidMessageChannel` nhận tham số `path` tuỳ chọn và ghi **JSONL** (mỗi dòng một JSON object) để làm bằng chứng:

```
output/invalid_channel.jsonl     10 dòng — 10 thông điệp lỗi
output/finance_received.jsonl     4 dòng — 4 thông điệp gửi thành công
```

> **Lưu ý kỹ thuật:** tên file dùng `invalid_channel.jsonl` chứ không phải `invalid_messages.jsonl`, vì `.gitignore` của nhóm đã khai báo sẵn `invalid_messages.jsonl` (pattern không có `/` nên khớp ở **mọi** cấp thư mục) — file đó sẽ bị ignore và không commit được. Cách này tránh phải sửa `.gitignore` (file dùng chung của nhóm).

---

## 5. Finance receiver giả lập

Finance receiver đóng vai hệ thống đích. Nó nhận thông điệp đã qua Content Filter, in ra console và lưu lại để đối soát.

```python
class FinanceReceiver:
    def __init__(self, verbose=True, out_path=None): ...
    def receive(self, message: FinanceMessage) -> None: ...
    def summary(self) -> dict: ...   # {count, totalTuition, messageIds}
```

| Khả năng | Mô tả |
|---|---|
| `received` | Danh sách dict các thông điệp đã nhận (giữ nguyên từ bản nền) |
| `verbose=True` | In `[Finance] nhận: {...}` ra console (giữ nguyên từ bản nền) |
| `out_path` | Ghi thêm ra file JSONL — **mở rộng của TV3**, để làm bằng chứng |
| `summary()` | Số tin đã nhận, tổng học phí, danh sách `messageId` |

Hai tham số mới đều **tuỳ chọn**, nên `FinanceReceiver()` và `FinanceReceiver(verbose=False)` — cách dùng cũ — vẫn chạy y hệt. `main.py` của nhóm không bị ảnh hưởng.

### Vai trò trong tích hợp end-to-end

```
Đầu vào (3 nguồn)  →  Normalizer  →  Validator  →  Enricher  →  Content Filter  →  Finance receiver
   JSON/XML/CSV          (TV1)         (TV3)         (TV2)         (TV3)              (TV3)
                                                ↓ lỗi ở bất kỳ bước nào
                                          Invalid Message Channel
```

Script `tools/demo_tv3.py` chạy toàn bộ 14 ca mẫu qua chuỗi này và ghi lại kết quả.

---

## 6. Kết quả kiểm thử

### 6.1. Bộ test case của TV3

File `tests/test_tv3_testcases.py` — **66 test**, chia theo 7 nhóm tình huống:

| Nhóm | Yêu cầu trong đề bài | Số test | Nội dung kiểm tra |
|---|---|---|---|
| **G1** | Thông điệp hợp lệ | 6 | Cả 3 nguồn (Academic JSON / Registrar XML / Portal CSV) đi hết pipeline tới Finance; đúng `studentId`/`courseId`/`credits`/`semester`/`unitPrice`/`tuitionAmount`; `tuitionAmount = credits × unitPrice`; `messageId` duy nhất mỗi lần chuẩn hoá |
| **G2** | Thiếu trường bắt buộc | 8 | Thiếu từng trường trong 4 trường → `ValidationError` **nêu đúng tên trường**; chuỗi rỗng cũng tính là thiếu; `credits ≤ 0`; `semester` sai 6 dạng; mã dài quá 20 ký tự |
| **G3** | Tra cứu bổ sung thất bại | 3 | Học phần không có trong bảng giá → `EnrichmentError`; nguồn giá hỏng → `EnrichmentError`; **một ca lỗi không làm hỏng các ca sau** |
| **G4** | Định dạng sai | 8 | JSON/XML/CSV hỏng và định dạng lạ → `ParseError` ở stage `normalize`; nguồn không hỗ trợ → `ParseError` |
| **G5** | Content Filter | 8 | Đầu ra khớp `finance_out.json`; loại bỏ đủ `email`/`phone`/`address`/`className`/`grade`/`studentName`/`source`; đúng 8 trường; thiếu giá → lỗi nêu đúng trường; đầu ra validate được theo `finance_message.schema.json`; giữ `messageId` để đối soát |
| **G6** | Tích hợp end-to-end | 15 | Toàn bộ **14 ca** trong `manifest.json` → đúng `stage`/`errorType`/`contains`; bộ ca mẫu phủ đủ 3 stage lỗi; **pipeline không bao giờ sập**; Invalid Channel lưu đủ ngữ cảnh |
| **G7** | Finance receiver | 7 | Nhận & lưu đúng thông điệp; ghi file JSONL đúng cấu trúc từng dòng; `summary()` đúng số tiền; chế độ verbose vẫn in như cũ; script demo chạy được; file bằng chứng không bị `.gitignore` chặn |

### 6.2. Nguyên tắc kiểm thử

| Nguyên tắc | Cách thực hiện |
|---|---|
| Test độc lập | Mỗi test tự tạo dữ liệu, chạy được một mình (`pytest tests/test_tv3_testcases.py::test_x`) |
| Không cần mạng/server | Chỉ dùng `PriceRepository` đọc `data/pricing.json` cục bộ |
| Không đụng dữ liệu chung | File tạm luôn nằm trong `tmp_path`; **không** ghi vào `contracts/samples/` |
| Kiểm tra 2 tầng | Lỗi được kiểm ở cấp hàm (`validate()`/`enrich()`/`normalize()` raise đúng exception) **và** ở cấp tích hợp (`process()` đưa tin vào Invalid Channel đúng stage) |
| Không thêm dependency | Chỉ dùng `pytest`, `pydantic`, `jsonschema` — đã có sẵn trong `requirements.txt` |

### 6.3. Kết quả chạy

Toàn bộ repository:

```
$ pytest
223 passed in 1.46s
```

| Nhóm | Trước TV3 | Sau TV3 |
|---|---|---|
| Test của TV1 (`test_schemas`, `test_router`, `test_normalizer`, `test_mapping`) | 76 | 76 (không đổi) |
| Test của TV2 (`test_rest_price_repository`, `test_enricher`, `test_pricing_service`) | 45 | 45 (không đổi) |
| Test nền có sẵn (`test_filter_validator`, `test_pipeline`, `test_sample_cases`) | 36 | 36 (không đổi) |
| **Test của TV3 (`test_tv3_testcases`)** | — | **+66** |
| **Tổng** | 157 | **223** |

> Không một test nào của thành viên khác bị sửa hoặc xoá.

### 6.4. Kết quả chạy demo end-to-end

`python tools/demo_tv3.py` — 14 ca mẫu:

```
--- academic_ok  (academic.json) ---
  [OK]   -> Finance | SV: SV001 | HP: IT4010 | 3 TC | 2025.1 | hoc phi: 1,350,000 VND

--- academic_missing_student  (cases/academic_missing_student.json) ---
  [LOI]  buoc 'validate' | ValidationError: Thiếu trường bắt buộc: studentId

--- academic_unknown_course  (cases/academic_unknown_course.json) ---
  [LOI]  buoc 'enrich' | EnrichmentError: Không tìm thấy đơn giá cho học phần 'XX9999'

--- academic_malformed  (cases/academic_malformed.json) ---
  [LOI]  buoc 'normalize' | ParseError: Academic: JSON sai cú pháp: ...

==============================================================================
TONG KET
==============================================================================
  Tong so ca chay      : 14
  Gui thanh cong       : 4
  Vao Invalid Channel  : 10
  Tong hoc phi         : 5,460,000 VND
```

**Phân bổ 10 lỗi theo stage** — cho thấy cả ba bước kiểm tra đều hoạt động:

| Stage | Số lỗi | Nguyên nhân tiêu biểu |
|---|---|---|
| `normalize` | 4 | JSON/XML/CSV sai cú pháp, định dạng không nhận diện được |
| `validate` | 5 | Thiếu `studentId`/`courseId`/`credits`/`semester` |
| `enrich` | 1 | Học phần không có trong bảng đơn giá |

Toàn bộ log chạy thật: [`docs/demo_log.txt`](demo_log.txt). Kịch bản quay demo: [`docs/TV3_DEMO_SCRIPT.md`](TV3_DEMO_SCRIPT.md).

### 6.5. Minh họa bằng hình ảnh

| Ảnh | Nội dung |
|---|---|
| [`docs/images/demo_end_to_end.png`](images/demo_end_to_end.png) | Log chạy end-to-end 14 ca |
| [`docs/images/demo_invalid_channel.png`](images/demo_invalid_channel.png) | Các thông điệp lỗi đi vào Invalid Message Channel |
| [`docs/images/pytest_results.png`](images/pytest_results.png) | Kết quả chạy test |

> Ảnh được dựng trực tiếp từ log thật của các lần chạy trên máy, không phải minh hoạ bằng tay.

---

## 7. Đánh giá & hạn chế

### Điểm đạt được

| Điểm | Mô tả |
|---|---|
| Đúng phạm vi EIP | Content Filter và Validator là hai pattern riêng biệt, mỗi pattern một trách nhiệm |
| Kiểm tra dữ liệu bắt buộc đầy đủ | 4 trường + độ dài mã + số tín chỉ + định dạng học kỳ, thông báo lỗi luôn nêu tên trường |
| Không rò rỉ dữ liệu cá nhân | `email`, `phone`, `address` không bao giờ tới Finance — có test chứng minh |
| Tách biệt lỗi theo stage | Mọi lỗi đều ghi kèm stage và raw để tra cứu, không làm sập pipeline |
| Bộ test theo đúng đề | 66 test, 7 nhóm khớp 4 nhóm tình huống đề bài yêu cầu |
| Tương thích ngược | Thêm tham số tuỳ chọn vào `FinanceReceiver`; `main.py` và test của nhóm chạy y như cũ |

### Hạn chế

| Hạn chế | Lý do | Hướng xử lý |
|---|---|---|
| Chưa đo coverage | Không thêm `pytest-cov` vì `requirements.txt` là file dùng chung | Có thể đo bằng `coverage` thủ công khi cần |
| Chưa xử lý trùng lặp thông điệp | `messageId` là uuid sinh ra mỗi lần chuẩn hoá nên chưa có idempotency key | Dùng khoá tổ hợp `studentId + courseId + semester` nếu Finance cần chống ghi trùng |
| Chỉ hỗ trợ 1 dòng CSV / thông điệp | Đây là quy ước của Normalizer (TV1) — chuẩn hoá 1 thông điệp = 1 lần đăng ký | Tách CSV nhiều dòng thành nhiều thông điệp trước khi chuẩn hoá |
| Chưa có giao diện đồ hoạ | Bài toán là integration adapter chạy dạng batch, không có người dùng cuối | Không cần — bằng chứng là log và file JSONL |

### Hướng phát triển

| Hướng | Mô tả |
|---|---|
| Ghi Invalid Channel ra file theo ngày | Hiện ghi 1 file JSONL; có thể tách theo ngày để dễ vận hành |
| Báo cáo coverage | Thêm `pytest-cov` và báo cáo tỉ lệ phủ cho `adapter/filter_validator/` |
| Kiểm tra chéo với schema tại runtime | Hiện schema chỉ được kiểm trong test; có thể validate mỗi message trước khi gửi Finance |
| Idempotency | Chống ghi trùng học phí khi pipeline chạy lại (replay) |

---

## 8. Tóm tắt cho nhóm

| Nội dung | Kết quả |
|---|---|
| Content Filter | Giữ đúng 8 trường theo `mapping.md`; loại bỏ dữ liệu cá nhân; tuân thủ `finance_message.schema.json` |
| Validator | 4 trường bắt buộc + độ dài mã + số tín chỉ + định dạng học kỳ; thông báo lỗi nêu tên trường |
| Finance receiver | Nhận thông điệp, in console, ghi file JSONL, có `summary()` |
| Tích hợp end-to-end | `tools/demo_tv3.py` chạy 14 ca: 4 thành công, 10 lỗi vào Invalid Channel |
| Kiểm thử | +66 test, tổng repo 157 → 223, tất cả pass |
| Bằng chứng | `output/*.jsonl`, `docs/demo_log.txt`, `docs/images/*.png` |

### Các thay đổi của TV3 (không đụng phần của thành viên khác)

| File | Hành động |
|---|---|
| `tests/test_tv3_testcases.py` | tạo mới |
| `tools/demo_tv3.py` | tạo mới |
| `finance_receiver/receiver.py` | sửa (thêm `out_path` tuỳ chọn + `summary()`) |
| `output/finance_received.jsonl`, `output/invalid_channel.jsonl` | tạo mới (bằng chứng) |
| `docs/TV3_FILTER_VALIDATOR.md`, `docs/demo_log.txt`, `docs/TV3_DEMO_SCRIPT.md`, `docs/images/*.png` | tạo mới (báo cáo) |

Không thay đổi: `contracts/`, `adapter/normalizer/`, `adapter/enricher/`, `adapter/pipeline.py`,
`main.py`, `data/pricing.json`, `requirements.txt`, và toàn bộ file test có sẵn của nhóm.
