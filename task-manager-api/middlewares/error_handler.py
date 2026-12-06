import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from errors import AppError

log = logging.getLogger(__name__)


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(error):
        return jsonify({"error": error.message}), error.status

    @app.errorhandler(Exception)
    def handle_unexpected(error):
        if isinstance(error, HTTPException):
            return jsonify({"error": error.description}), error.code
        log.exception("Erro não tratado: %s", error)
        return jsonify({"error": "Erro interno"}), 500
