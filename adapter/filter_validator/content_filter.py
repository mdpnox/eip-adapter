"""
TV3 - Content Filter.

to_finance(msg) -> FinanceMessage
    Chỉ giữ các trường Finance cần; loại email, phone, address, className,
    grade, studentName, source...
"""
from contracts.models import CanonicalEnrollment, FinanceMessage, ValidationError

_NEEDED = ("messageId", "studentId", "courseId", "credits", "semester", "unitPrice", "tuitionAmount")


def to_finance(msg: CanonicalEnrollment) -> FinanceMessage:
    missing = [f for f in _NEEDED if getattr(msg, f) is None]
    if missing:
        raise ValidationError(f"Chưa đủ dữ liệu để gửi Finance, thiếu: {', '.join(missing)}")
    return FinanceMessage(
        messageId=msg.messageId,
        studentId=msg.studentId,
        courseId=msg.courseId,
        credits=msg.credits,
        semester=msg.semester,
        unitPrice=msg.unitPrice,
        tuitionAmount=msg.tuitionAmount,
        currency=msg.currency or "VND",
    )
