"""
Ghép pipeline (tuần 3):
    Normalizer -> Validator -> Content Enricher -> Content Filter -> Finance
Mọi IntegrationError được đưa vào Invalid Message Channel, chương trình không sập.
"""
import json
from pathlib import Path
from typing import List, Optional

from contracts.models import FinanceMessage, IntegrationError
from adapter.enricher import PriceProvider, PriceRepository, enrich
from adapter.filter_validator import to_finance, validate
from adapter.normalizer import normalize


class InvalidMessageChannel:
    """Nơi chứa các thông điệp lỗi (trong bộ nhớ, và ghi thêm file .jsonl nếu có path)."""

    def __init__(self, path: Optional[str] = None):
        self.items: List[dict] = []
        self.path = Path(path) if path else None

    def send(self, *, source: str, stage: str, error: Exception, raw: str) -> None:
        record = {
            "source": source,
            "stage": stage,
            "errorType": type(error).__name__,
            "error": str(error),
            "raw": raw,
        }
        self.items.append(record)
        if self.path:
            with open(self.path, "a", encoding="utf-8") as f:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")


def process(
    raw: str,
    source: Optional[str],
    repo: PriceProvider,
    invalid: Optional[InvalidMessageChannel] = None,
) -> Optional[FinanceMessage]:
    """source=None: Router tự nhận diện. Trả FinanceMessage nếu thành công, None nếu lỗi (đã vào invalid channel)."""
    if invalid is None:
        invalid = InvalidMessageChannel()
    stage = "normalize"
    try:
        msg = normalize(raw, source)
        stage = "validate"
        msg = validate(msg)
        stage = "enrich"
        msg = enrich(msg, repo)
        stage = "filter"
        return to_finance(msg)
    except IntegrationError as exc:
        invalid.send(source=source or "AUTO", stage=stage, error=exc, raw=raw)
        return None
