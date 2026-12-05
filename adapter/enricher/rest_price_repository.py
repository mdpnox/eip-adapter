
import json
import time
from decimal import Decimal, InvalidOperation
from http.client import HTTPException
from urllib.request import urlopen
from urllib.error import HTTPError, URLError
from urllib.parse import quote

from contracts.models import EnrichmentError


class RestPriceRepository:

    RETRYABLE_STATUS_CODES = {408, 429, 500, 502, 503, 504}

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8001",
        timeout: float = 3.0,
        max_retries: int = 2,
        retry_delay: float = 1.0
    ):
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout
        self._max_retries = max_retries
        self._retry_delay = retry_delay
        self._currency = None

        if timeout <= 0:
            raise ValueError("Timeout phải lớn hơn 0")

        if max_retries < 0 or retry_delay < 0:
            raise ValueError("Cấu hình retry không hợp lệ")

    @property
    def currency(self) -> str:
        if self._currency is None:
            raise EnrichmentError(
                "Chưa tra cứu đơn giá thành công"
            )

        return self._currency

    def _request_price(self, course_id: str):

        url = (
            f"{self._base_url}/prices/"
            f"{quote(course_id, safe='')}"
        )

        total_attempts = self._max_retries + 1

        for attempt in range(1, total_attempts + 1):

            try:
                print(
                    f"[Pricing REST] GET {course_id} "
                    f"- Lần {attempt}/{total_attempts}"
                )

                with urlopen(
                    url,
                    timeout=self._timeout
                ) as response:
                    return json.load(
                        response,
                        parse_float=Decimal
                    )

            except HTTPError as exc:
                status_code = exc.code
                exc.close()

                if status_code == 404:
                    raise EnrichmentError(
                        f"Không tìm thấy đơn giá "
                        f"cho học phần {course_id!r}"
                    ) from exc

                if status_code not in self.RETRYABLE_STATUS_CODES:
                    raise EnrichmentError(
                        f"Pricing Service trả về "
                        f"HTTP {status_code}"
                    ) from exc

                last_error = exc
                reason = f"HTTP {status_code}"

            except TimeoutError as exc:
                last_error = exc
                reason = "Timeout"

            except URLError as exc:
                last_error = exc

                if isinstance(exc.reason, TimeoutError):
                    reason = "Timeout"
                else:
                    reason = f"Lỗi kết nối: {exc.reason}"

            except (OSError, HTTPException) as exc:
                last_error = exc
                reason = f"Lỗi giao tiếp HTTP: {exc}"

            except (ValueError, UnicodeError) as exc:
                raise EnrichmentError(
                    "Pricing Service trả về JSON không hợp lệ"
                ) from exc

            print(f"[Pricing REST] Thất bại: {reason}")

            if attempt < total_attempts:
                print(
                    f"[Retry] Thử lại sau "
                    f"{self._retry_delay} giây"
                )

                time.sleep(self._retry_delay)

            else:
                raise EnrichmentError(
                    f"Tra cứu đơn giá thất bại sau "
                    f"{total_attempts} lần gọi: {reason}"
                ) from last_error

    def get_unit_price(self, course_id: str) -> Decimal:

        self._currency = None

        data = self._request_price(course_id)

        try:
            unit_price = Decimal(str(data["unitPrice"]))
            currency = data["currency"]

            if data["courseId"] != course_id:
                raise ValueError("Sai mã học phần")

            if not unit_price.is_finite() or unit_price < 0:
                raise ValueError("Đơn giá không hợp lệ")

            if currency != "VND":
                raise ValueError("Đơn vị tiền tệ không hợp lệ")

        except (
            KeyError,
            TypeError,
            ValueError,
            InvalidOperation
        ) as exc:
            raise EnrichmentError(
                f"Dữ liệu đơn giá không hợp lệ: {exc}"
            ) from exc

        self._currency = currency

        return unit_price
