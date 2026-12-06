"""Exceções de domínio; o middleware de erro as converte em respostas HTTP."""


class AppError(Exception):
    def __init__(self, message, status=400, extra=None):
        super().__init__(message)
        self.message = message
        self.status = status
        self.extra = extra or {}


class NotFoundError(AppError):
    def __init__(self, message, extra=None):
        super().__init__(message, 404, extra)
