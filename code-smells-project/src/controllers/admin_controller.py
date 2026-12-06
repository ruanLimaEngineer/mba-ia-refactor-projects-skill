import logging

from flask import jsonify

from src.database.connection import get_db

log = logging.getLogger(__name__)

_TABELAS_PARA_LIMPAR = ("itens_pedido", "pedidos", "produtos", "usuarios")


def reset_database():
    """Só é registrada quando ENABLE_ADMIN_ENDPOINTS=true (ver views/routes.py)."""
    db = get_db()
    for tabela in _TABELAS_PARA_LIMPAR:
        db.execute(f"DELETE FROM {tabela}")  # nomes fixos, sem entrada do usuário
    db.commit()
    log.warning("Banco de dados resetado")
    return jsonify({"mensagem": "Banco de dados resetado", "sucesso": True}), 200
