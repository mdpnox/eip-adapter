"""
TV2 - Nguồn dữ liệu phụ (đơn giá tín chỉ theo học phần).

Hiện đọc từ data/pricing.json. Muốn nâng cấp sang SQLite hoặc REST API giả lập
thì chỉ cần giữ nguyên 2 thành viên: get_unit_price() và currency.
"""
import json
from decimal import Decimal
from pathlib import Path
from typing import Optional

from contracts.models import EnrichmentError
from .money import parse_unit_price

DEFAULT_PATH = Path(__file__).resolve().parents[2] / "data" / "pricing.json"


class PriceRepository:
    def __init__(self, path: Optional[Path] = None):
        self._path = Path(path) if path else DEFAULT_PATH
        self._data: Optional[dict] = None

    def _load(self) -> dict:
        if self._data is None:
            try:
                with open(self._path, encoding="utf-8") as f:
                    data = json.load(f)
            except (OSError, json.JSONDecodeError) as exc:
                raise EnrichmentError(f"Không đọc được nguồn đơn giá {self._path}: {exc}") from exc
            if not isinstance(data, dict) or not isinstance(data.get("prices"), dict):
                raise EnrichmentError(f"Nguồn đơn giá {self._path} sai cấu trúc (thiếu 'prices')")
            currency = data.get("currency")
            if not isinstance(currency, str) or len(currency) != 3 or not currency.isascii() or not currency.isupper():
                raise EnrichmentError(f"Mã tiền tệ trong nguồn đơn giá không hợp lệ: {currency!r}")
            self._data = data
        return self._data

    @property
    def currency(self) -> str:
        return self._load().get("currency", "VND")

    def get_unit_price(self, course_id: str) -> Decimal:
        prices = self._load()["prices"]
        if course_id not in prices:
            raise EnrichmentError(f"Không tìm thấy đơn giá cho học phần {course_id!r}")
        try:
            return parse_unit_price(prices[course_id])
        except ValueError as exc:
            raise EnrichmentError(f"Đơn giá của {course_id!r} không hợp lệ: {prices[course_id]!r}") from exc
