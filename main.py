
"""Chạy demo end-to-end trên toàn bộ dữ liệu mẫu: python main.py"""

import argparse
import json
from pathlib import Path

from adapter.enricher import PriceRepository
from adapter.enricher.rest_price_repository import RestPriceRepository
from adapter.pipeline import InvalidMessageChannel, process
from finance_receiver.receiver import FinanceReceiver

SAMPLES = Path(__file__).parent / "contracts" / "samples"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="EIP Integration Adapter"
    )

    parser.add_argument(
        "--pricing",
        choices=["json", "rest"],
        default="json",
        help="Nguồn dữ liệu đơn giá tín chỉ"
    )

    args = parser.parse_args()

    if args.pricing == "rest":
        repo = RestPriceRepository()
        print("[Pricing] Sử dụng REST API")
    else:
        repo = PriceRepository()
        print("[Pricing] Sử dụng JSON")

    invalid = InvalidMessageChannel()
    finance = FinanceReceiver()

    manifest = json.loads(
        (SAMPLES / "manifest.json").read_text(encoding="utf-8")
    )

    for case in manifest["cases"]:
        raw = (SAMPLES / case["file"]).read_text(encoding="utf-8")

        print(f"\n=== {case['id']}  ({case['file']}) ===")

        result = process(raw, None, repo, invalid)

        if result:
            finance.receive(result)
        else:
            last = invalid.items[-1]
            print(
                f"[Invalid] bước {last['stage']}: "
                f"{last['errorType']}: {last['error']}"
            )

    print(
        f"\nTổng kết: {len(finance.received)} gửi Finance, "
        f"{len(invalid.items)} vào Invalid Message Channel"
    )


if __name__ == "__main__":
    main()
