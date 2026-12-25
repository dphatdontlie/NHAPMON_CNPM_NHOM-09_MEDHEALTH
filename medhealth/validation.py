from datetime import datetime, timezone

from flask import request

from .errors import APIError


def invalid(field, message):
    return APIError(400, 'VALIDATION_ERROR', 'Kiểm tra thông tin đã nhập.', {field: message})


def body_fields(*allowed):
    body = request.get_json(silent=True)
    if not isinstance(body, dict) or set(body).difference(allowed):
        raise invalid('body', 'Dữ liệu JSON chứa trường không hợp lệ.')
    return body


def text(value, field, maximum, required=True):
    if not isinstance(value, str):
        raise invalid(field, 'Nhập văn bản hợp lệ.')
    value = value.strip()
    if len(value) > maximum or (required and not value) or '\x00' in value or any(
        0xD800 <= ord(character) <= 0xDFFF for character in value
    ):
        raise invalid(field, f'Độ dài tối đa {maximum} ký tự.')
    return value


def integer(value, field, maximum=2**63 - 1):
    if type(value) is not int or not 1 <= value <= maximum:
        raise invalid(field, f'Nhập số nguyên từ 1 đến {maximum}.')
    return value


def timestamp(value, field):
    try:
        result = datetime.fromisoformat(value)
        if result.tzinfo is None:
            raise ValueError
        result = result.astimezone(timezone.utc).replace(microsecond=0)
        if result.year < 1000:
            raise ValueError
        return result
    except (TypeError, ValueError, OverflowError):
        raise invalid(field, 'Nhập thời gian ISO 8601 có múi giờ.') from None


def version_conflict():
    return APIError(409, 'VERSION_CONFLICT', 'Dữ liệu đã thay đổi. Vui lòng tải lại.')
