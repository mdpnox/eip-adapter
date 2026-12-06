"""TV3 - Finance receiver giả lập: nhận thông điệp đầu ra, in ra và lưu lại."""
import json
from decimal import Decimal
from pathlib import Path
from typing import List, Optional

from contracts.models import FinanceMessage


class FinanceReceiver:
    def __init__(self, verbose: bool = True, out_path: Optional[Path] = None):
        self.received: List[dict] = []
        self.verbose = verbose
        # Nếu có out_path thì ghi thêm mỗi thông điệp nhận được ra file JSONL
        # (một dòng JSON mỗi tin) để làm bằng chứng cho báo cáo.
        self.out_path = Path(out_path) if out_path else None

    def receive(self, message: FinanceMessage) -> None:
        payload = message.to_json_dict()
        self.received.append(payload)
        if self.verbose:
            print("[Finance] nhận:", json.dumps(payload, ensure_ascii=False))
        if self.out_path:
            self.out_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.out_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(payload, ensure_ascii=False) + "\n")

    def summary(self) -> dict:
        """Tổng kết những gì đã nhận: số tin, tổng học phí, danh sách messageId."""
        total = Decimal("0")
        for payload in self.received:
            total += Decimal(str(payload.get("tuitionAmount", 0)))
        return {
            "count": len(self.received),
            "totalTuition": total,
            "messageIds": [p.get("messageId") for p in self.received],
        }
