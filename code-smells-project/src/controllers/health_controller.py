from flask import jsonify

from src.config.settings import Settings
from src.database.connection import get_db


def index():
    return jsonify({
        "mensagem": "Bem-vindo à API da Loja",
        "versao": Settings.VERSAO,
        "endpoints": {
            "produtos": "/produtos",
            "usuarios": "/usuarios",
            "pedidos": "/pedidos",
            "login": "/login",
            "relatorios": "/relatorios/vendas",
            "health": "/health",
        },
    })


def health_check():
    db = get_db()
    db.execute("SELECT 1")
    contagens = {
        tabela: db.execute(f"SELECT COUNT(*) FROM {tabela}").fetchone()[0]  # nomes fixos, sem entrada do usuário
        for tabela in ("produtos", "usuarios", "pedidos")
    }
    return jsonify({
        "status": "ok",
        "database": "connected",
        "counts": contagens,
        "versao": Settings.VERSAO,
    }), 200
