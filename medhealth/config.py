import os
from pathlib import Path


def load_config(instance_path):
    return {
        'DATABASE': os.environ.get('MEDHEALTH_DATABASE', str(Path(instance_path) / 'medhealth.sqlite')),
        'SQLITE_BUSY_TIMEOUT_MS': 5000,
        'SESSION_COOKIE_NAME': 'medhealth_sid',
        'SESSION_COOKIE_HTTPONLY': True,
        'SESSION_COOKIE_SAMESITE': 'Lax',
        'SESSION_COOKIE_SECURE': os.environ.get('MEDHEALTH_COOKIE_SECURE', '0') == '1',
        'PATIENT_CHANGE_CUTOFF_MINUTES': max(0, min(10080, int(os.environ.get('MEDHEALTH_CHANGE_CUTOFF_MINUTES', '0')))),
        'SESSION_TTL_SECONDS': 8 * 60 * 60,
        'MAX_CONTENT_LENGTH': 16 * 1024,
    }
