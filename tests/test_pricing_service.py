
import json

import pytest
from fastapi import HTTPException

from adapter.enricher import pricing_service


@pytest.fixture
def pricing_file(tmp_path, monkeypatch):
    path = tmp_path / "pricing.json"

    data = {
        "currency": "VND",
        "prices": {
            "IT4010": 450000,
            "IT3020": 450000,
            "IT4040": 480000
        }
    }

    path.write_text(
        json.dumps(data),
        encoding="utf-8"
    )

    monkeypatch.setattr(pricing_service, "PRICING_PATH", path)
    monkeypatch.setattr(pricing_service, "DELAY_SECONDS", 0)
    monkeypatch.setattr(pricing_service, "FORCE_ERROR", False)

    return path


# Tra cứu thành công
def test_service_success(pricing_file):
    result = pricing_service.get_price("IT4010")

    assert result == {
        "courseId": "IT4010",
        "unitPrice": 450000,
        "currency": "VND"
    }


# Học phần không tồn tại
def test_service_not_found(pricing_file):
    with pytest.raises(HTTPException) as error:
        pricing_service.get_price("XX9999")

    assert error.value.status_code == 404


# Mất file đơn giá
def test_service_missing_file(pricing_file):
    pricing_file.unlink()

    with pytest.raises(HTTPException) as error:
        pricing_service.get_price("IT4010")

    assert error.value.status_code == 500


# File JSON bị hỏng
def test_service_corrupt_file(pricing_file):
    pricing_file.write_text(
        "{invalid json",
        encoding="utf-8"
    )

    with pytest.raises(HTTPException) as error:
        pricing_service.get_price("IT4010")

    assert error.value.status_code == 500


# Đơn giá không hợp lệ
@pytest.mark.parametrize(
    "invalid_price",
    [-100, 0, "abc", float("nan"), float("inf"), 0.5]
)
def test_service_invalid_price(pricing_file, invalid_price):
    data = {
        "currency": "VND",
        "prices": {
            "IT4010": invalid_price
        }
    }

    pricing_file.write_text(
        json.dumps(data),
        encoding="utf-8"
    )

    with pytest.raises(HTTPException) as error:
        pricing_service.get_price("IT4010")

    assert error.value.status_code == 500


def test_service_accepts_integer_numeric_string(pricing_file):
    data = {"currency": "VND", "prices": {"IT4010": "450000"}}
    pricing_file.write_text(json.dumps(data), encoding="utf-8")
    assert pricing_service.get_price("IT4010")["unitPrice"] == 450000


# Mô phỏng lỗi dịch vụ
def test_service_force_error(pricing_file, monkeypatch):
    monkeypatch.setattr(
        pricing_service,
        "FORCE_ERROR",
        True
    )

    with pytest.raises(HTTPException) as error:
        pricing_service.get_price("IT4010")

    assert error.value.status_code == 503
