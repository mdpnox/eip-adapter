
import io
import json
from decimal import Decimal
from unittest.mock import patch
from urllib.error import HTTPError, URLError

import pytest

from adapter.enricher.rest_price_repository import RestPriceRepository
from contracts.models import EnrichmentError


MODULE = "adapter.enricher.rest_price_repository"


def mock_response(data):
    return io.BytesIO(
        json.dumps(data).encode("utf-8")
    )


def valid_data():
    return {
        "courseId": "IT4010",
        "unitPrice": 450000,
        "currency": "VND"
    }


def http_error(code):
    return HTTPError(
        "http://127.0.0.1:8001/prices/IT4010",
        code,
        "HTTP Error",
        {},
        None
    )


# REST01: Tra cứu thành công
def test_rest_success():
    repo = RestPriceRepository(retry_delay=0)

    with patch(
        f"{MODULE}.urlopen",
        return_value=mock_response(valid_data())
    ) as request:

        assert repo.get_unit_price("IT4010") == Decimal("450000")
        assert repo.currency == "VND"
        assert request.call_count == 1


# REST02: Không tìm thấy học phần
def test_rest_not_found_no_retry():
    repo = RestPriceRepository(retry_delay=0)

    with patch(
        f"{MODULE}.urlopen",
        side_effect=http_error(404)
    ) as request:

        with pytest.raises(EnrichmentError, match="Không tìm thấy"):
            repo.get_unit_price("XX9999")

        assert request.call_count == 1


# REST03: Timeout liên tục
def test_rest_timeout_retry():
    repo = RestPriceRepository(retry_delay=0)

    with patch(
        f"{MODULE}.urlopen",
        side_effect=TimeoutError("Timeout")
    ) as request:

        with pytest.raises(EnrichmentError, match="Timeout"):
            repo.get_unit_price("IT4010")

        assert request.call_count == 3


# REST04: HTTP 503 liên tục
def test_rest_503_retry():
    repo = RestPriceRepository(retry_delay=0)

    with patch(
        f"{MODULE}.urlopen",
        side_effect=http_error(503)
    ) as request:

        with pytest.raises(EnrichmentError, match="503"):
            repo.get_unit_price("IT4010")

        assert request.call_count == 3


def test_server_data_error_does_not_retry():
    repo = RestPriceRepository(retry_delay=0)

    with patch(
        f"{MODULE}.urlopen",
        side_effect=http_error(500)
    ) as request:
        with pytest.raises(EnrichmentError, match="HTTP 500"):
            repo.get_unit_price("IT4010")
        assert request.call_count == 1


# REST05: Mất kết nối
def test_rest_connection_error():
    repo = RestPriceRepository(retry_delay=0)

    with patch(
        f"{MODULE}.urlopen",
        side_effect=URLError("Connection refused")
    ) as request:

        with pytest.raises(EnrichmentError, match="Lỗi kết nối"):
            repo.get_unit_price("IT4010")

        assert request.call_count == 3


# REST06: Retry thành công sau lỗi tạm thời
def test_rest_retry_then_success():
    repo = RestPriceRepository(retry_delay=0)

    with patch(
        f"{MODULE}.urlopen",
        side_effect=[
            TimeoutError("Timeout"),
            mock_response(valid_data())
        ]
    ) as request:

        assert repo.get_unit_price("IT4010") == Decimal("450000")
        assert repo.currency == "VND"
        assert request.call_count == 2


# REST07, REST08, REST09: Đơn giá không hợp lệ
@pytest.mark.parametrize(
    "invalid_price",
    [-100, 0, "NaN", "Infinity", 0.5]
)
def test_rest_invalid_price(invalid_price):
    repo = RestPriceRepository(retry_delay=0)

    data = valid_data()
    data["unitPrice"] = invalid_price

    with patch(
        f"{MODULE}.urlopen",
        return_value=mock_response(data)
    ) as request:

        with pytest.raises(EnrichmentError, match="hợp lệ"):
            repo.get_unit_price("IT4010")

        assert request.call_count == 1


# REST10: Tiền tệ không hợp lệ
def test_rest_invalid_currency():
    repo = RestPriceRepository(retry_delay=0)

    data = valid_data()
    data["currency"] = "INVALID"

    with patch(
        f"{MODULE}.urlopen",
        return_value=mock_response(data)
    ):

        with pytest.raises(EnrichmentError):
            repo.get_unit_price("IT4010")


def test_rest_accepts_integer_numeric_string():
    repo = RestPriceRepository(retry_delay=0)
    data = valid_data()
    data["unitPrice"] = "450000"
    with patch(f"{MODULE}.urlopen", return_value=mock_response(data)):
        assert repo.get_unit_price("IT4010") == Decimal("450000")


# REST11: JSON sai cú pháp
def test_rest_invalid_json():
    repo = RestPriceRepository(retry_delay=0)

    with patch(
        f"{MODULE}.urlopen",
        return_value=io.BytesIO(b"{invalid json")
    ) as request:

        with pytest.raises(EnrichmentError, match="JSON không hợp lệ"):
            repo.get_unit_price("IT4010")

        assert request.call_count == 1


# REST12: Thiếu trường bắt buộc
def test_rest_missing_field():
    repo = RestPriceRepository(retry_delay=0)

    data = valid_data()
    del data["unitPrice"]

    with patch(
        f"{MODULE}.urlopen",
        return_value=mock_response(data)
    ):

        with pytest.raises(EnrichmentError):
            repo.get_unit_price("IT4010")


# REST13: Sai mã học phần
def test_rest_wrong_course_id():
    repo = RestPriceRepository(retry_delay=0)

    data = valid_data()
    data["courseId"] = "IT9999"

    with patch(
        f"{MODULE}.urlopen",
        return_value=mock_response(data)
    ):

        with pytest.raises(EnrichmentError, match="Sai mã học phần"):
            repo.get_unit_price("IT4010")


# REST14: Không giữ currency cũ sau khi tra cứu thất bại
def test_rest_currency_reset():
    repo = RestPriceRepository(retry_delay=0)

    with patch(
        f"{MODULE}.urlopen",
        side_effect=[
            mock_response(valid_data()),
            http_error(404)
        ]
    ):

        repo.get_unit_price("IT4010")
        assert repo.currency == "VND"

        with pytest.raises(EnrichmentError):
            repo.get_unit_price("XX9999")

        with pytest.raises(EnrichmentError):
            _ = repo.currency
