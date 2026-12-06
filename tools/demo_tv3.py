"""
TV3 - Script demo end-to-end cho phần Content Filter + Validator + Tích hợp.

    python tools/demo_tv3.py

Chạy toàn bộ ca mẫu trong contracts/samples/manifest.json qua pipeline đầy đủ
(Normalizer -> Validator -> Content Enricher -> Content Filter -> Finance),
rồi ghi lại bằng chứng:

    output/finance_received.jsonl   - các thông điệp đã gửi Finance
    output/invalid_channel.jsonl     - các thông điệp lỗi (Invalid Message Channel)

Tên file "invalid_channel.jsonl" (không phải "invalid_messages.jsonl") là vì
.gitignore của nhóm đã ignore sẵn "invalid_messages.jsonl" ở mọi cấp thư mục.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from adapter.enricher import PriceRepository  # noqa: E402
from adapter.pipeline import InvalidMessageChannel, process  # noqa: E402
from finance_receiver.receiver import FinanceReceiver  # noqa: E402

SAMPLES = ROOT / "contracts" / "samples"
OUTPUT = ROOT / "output"
FINANCE_NAME = "finance_received.jsonl"
INVALID_NAME = "invalid_channel.jsonl"


def main() -> None:
    manifest = json.loads((SAMPLES / "manifest.json").read_text(encoding="utf-8"))
    cases = manifest["cases"]

    finance_file = OUTPUT / FINANCE_NAME
    invalid_file = OUTPUT / INVALID_NAME

    # Xoá file kết quả cũ để lần chạy này luôn khớp với log in ra
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for path in (finance_file, invalid_file):
        if path.exists():
            path.unlink()

    repo = PriceRepository()
    invalid = InvalidMessageChannel(path=str(invalid_file))
    finance = FinanceReceiver(out_path=finance_file)

    print("=" * 78)
    print("TV3 - DEMO END-TO-END: Normalizer -> Validator -> Enricher -> Filter -> Finance")
    print("=" * 78)

    for case in cases:
        raw = (SAMPLES / case["file"]).read_text(encoding="utf-8")
        print(f"\n--- {case['id']}  ({case['file']}) ---")

        result = process(raw, None, repo, invalid)

        if result is not None:
            finance.receive(result)
            data = result.to_json_dict()
            print(f"  [OK]   -> Finance | SV: {data['studentId']} | "
                  f"HP: {data['courseId']} | {data['credits']} TC | "
                  f"{data['semester']} | hoc phi: {data['tuitionAmount']:,.0f} "
                  f"{data['currency']}")
        else:
            last = invalid.items[-1]
            print(f"  [LOI]  buoc '{last['stage']}' | {last['errorType']}: {last['error']}")

    summary = finance.summary()

    print("\n" + "=" * 78)
    print("TONG KET")
    print("=" * 78)
    print(f"  Tong so ca chay      : {len(cases)}")
    print(f"  Gui thanh cong       : {summary['count']}")
    print(f"  Vao Invalid Channel  : {len(invalid.items)}")
    print(f"  Tong hoc phi         : {summary['totalTuition']:,.0f} VND")
    print(f"  File Finance         : {finance_file}")
    print(f"  File Invalid Channel : {invalid_file}")
    print("=" * 78)


if __name__ == "__main__":
    main()
