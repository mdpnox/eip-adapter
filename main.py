"""Chạy demo end-to-end trên toàn bộ dữ liệu mẫu:  python main.py"""
import json
from pathlib import Path

from adapter.enricher import PriceRepository
from adapter.pipeline import InvalidMessageChannel, process
from finance_receiver.receiver import FinanceReceiver

SAMPLES = Path(__file__).parent / "contracts" / "samples"


def main() -> None:
    repo = PriceRepository()
    invalid = InvalidMessageChannel()
    finance = FinanceReceiver()
    manifest = json.loads((SAMPLES / "manifest.json").read_text(encoding="utf-8"))

    for case in manifest["cases"]:
        raw = (SAMPLES / case["file"]).read_text(encoding="utf-8")
        print(f"\n=== {case['id']}  ({case['file']}) ===")
        result = process(raw, None, repo, invalid)  # source=None: Router tự nhận diện
        if result:
            finance.receive(result)
        else:
            last = invalid.items[-1]
            print(f"[Invalid] bước {last['stage']}: {last['errorType']}: {last['error']}")

    print(f"\nTổng kết: {len(finance.received)} gửi Finance, {len(invalid.items)} vào Invalid Message Channel")


if __name__ == "__main__":
    main()
