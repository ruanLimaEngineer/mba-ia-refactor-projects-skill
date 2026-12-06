"""Exceções de domínio; o middleware de erro as converte em respostas HTTP."""


class AppError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.message = message
        self.status = status


class NotFoundError(AppError):
    def __init__(self, message):
        super().__init__(message, 404)
