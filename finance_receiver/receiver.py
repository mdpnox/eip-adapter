"""TV3 - Finance receiver giả lập: nhận thông điệp đầu ra, in ra và lưu lại."""
import json
from typing import List

from contracts.models import FinanceMessage


class FinanceReceiver:
    def __init__(self, verbose: bool = True):
        self.received: List[dict] = []
        self.verbose = verbose

    def receive(self, message: FinanceMessage) -> None:
        payload = message.to_json_dict()
        self.received.append(payload)
        if self.verbose:
            print("[Finance] nhận:", json.dumps(payload, ensure_ascii=False))
