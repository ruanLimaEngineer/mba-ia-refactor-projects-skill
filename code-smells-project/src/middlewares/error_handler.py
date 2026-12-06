import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from src.errors import AppError

log = logging.getLogger(__name__)


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(error):
        return jsonify({"erro": error.message, **error.extra}), error.status

    @app.errorhandler(Exception)
    def handle_unexpected(error):
        if isinstance(error, HTTPException):  # 404, 405, 415... mantêm o próprio status
            return jsonify({"erro": error.description}), error.code
        log.exception("Erro não tratado: %s", error)
        return jsonify({"erro": "Erro interno do servidor"}), 500
