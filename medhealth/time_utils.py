from datetime import datetime, timezone
import unicodedata


def utc_text(value):
    if value.tzinfo is None:
        raise ValueError('Timestamp phải có múi giờ.')
    return value.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def normalize_search(value):
    value = value.strip().casefold().replace('đ', 'd')
    return ''.join(char for char in unicodedata.normalize('NFD', value)
                   if unicodedata.category(char) != 'Mn')
