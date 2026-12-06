"""Entry point / composition root da API da Loja."""
import logging

from flask import Flask
from flask_cors import CORS

from src.config.settings import Settings
from src.database.connection import close_db, init_db
from src.middlewares.error_handler import register_error_handlers
from src.views.routes import api, register_admin_routes


def create_app():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    app = Flask(__name__)
    app.config["SECRET_KEY"] = Settings.SECRET_KEY
    app.config["DEBUG"] = Settings.DEBUG
    app.config["DB_PATH"] = Settings.DB_PATH
    CORS(app)

    app.teardown_appcontext(close_db)
    app.register_blueprint(api)
    if Settings.ENABLE_ADMIN_ENDPOINTS:
        register_admin_routes(app)
    register_error_handlers(app)

    init_db(app)
    return app


app = create_app()

if __name__ == "__main__":
    logging.getLogger(__name__).info("Servidor em http://localhost:%s", Settings.PORT)
    app.run(host=Settings.HOST, port=Settings.PORT, debug=Settings.DEBUG)
