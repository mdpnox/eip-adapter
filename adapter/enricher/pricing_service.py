
import json
import os
import time
from decimal import Decimal, InvalidOperation
from pathlib import Path

from fastapi import FastAPI, HTTPException

app = FastAPI(
    title="Pricing Service",
    description="Dịch vụ cung cấp đơn giá tín chỉ",
    version="1.1.0"
)

PRICING_PATH = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "pricing.json"
)

# Cấu hình mô phỏng lỗi phục vụ kiểm thử
DELAY_SECONDS = float(
    os.getenv("PRICING_DELAY_SECONDS", "0")
)

FORCE_ERROR = (
    os.getenv("PRICING_FORCE_ERROR", "0") == "1"
)


@app.get("/")
def home():
    return {
        "service": "Pricing Service",
        "status": "running"
    }


@app.get("/prices/{course_id}")
def get_price(course_id: str):

    # Mô phỏng dịch vụ phản hồi chậm
    if DELAY_SECONDS > 0:
        time.sleep(DELAY_SECONDS)

    # Mô phỏng dịch vụ tạm thời ko khả dụng
    if FORCE_ERROR:
        raise HTTPException(
            status_code=503,
            detail="Pricing Service tạm thời không khả dụng"
        )

    try:
        with open(PRICING_PATH, encoding="utf-8") as f:
            data = json.load(f)

        prices = data["prices"]
        currency = data["currency"]

        if not isinstance(prices, dict):
            raise ValueError("Cấu trúc prices không hợp lệ")

        if currency != "VND":
            raise ValueError("Đơn vị tiền tệ không hợp lệ")

    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Nguồn dữ liệu đơn giá bị lỗi: {exc}"
        )

    if course_id not in prices:
        raise HTTPException(
            status_code=404,
            detail=f"Không tìm thấy học phần {course_id}"
        )

    # Kiểm tra tính hợp lệ của đơn giá
    try:
        raw_price = prices[course_id]

        if type(raw_price) not in (int, float):
            raise ValueError("Đơn giá phải là số")

        unit_price = Decimal(str(raw_price))

        if not unit_price.is_finite() or unit_price < 0:
            raise ValueError("Đơn giá không hợp lệ")

    except (ValueError, TypeError, InvalidOperation) as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Dữ liệu đơn giá bị lỗi: {exc}"
        )

    return {
        "courseId": course_id,
        "unitPrice": raw_price,
        "currency": currency
    }
