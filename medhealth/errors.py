class APIError(Exception):
    def __init__(self, status, code, message, fields=None):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.fields = fields or {}


def not_implemented(module):
    raise APIError(501, 'NOT_IMPLEMENTED', f'Module {module} chưa được triển khai.')
