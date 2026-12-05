"""Shared validation for per-credit prices denominated in VND."""
from decimal import Decimal, InvalidOperation


def parse_unit_price(value) -> Decimal:
    """Parse a positive whole-number price; numeric strings are accepted."""
    if isinstance(value, bool):
        raise ValueError("Đơn giá phải là số")
    try:
        price = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError(f"Đơn giá không hợp lệ: {value!r}") from exc

    if not price.is_finite() or price <= 0:
        raise ValueError("Đơn giá phải là số hữu hạn lớn hơn 0")
    if price != price.to_integral_value():
        raise ValueError("Đơn giá VND phải là số nguyên, không có phần lẻ")
    return price
