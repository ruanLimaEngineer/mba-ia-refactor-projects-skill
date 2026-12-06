import logging

from flask import jsonify, request

from src.config.settings import Settings
from src.errors import AppError
from src.models import pedido_model

log = logging.getLogger(__name__)


def _validar_itens(itens):
    if not isinstance(itens, list) or not itens:
        raise AppError("Pedido deve ter pelo menos 1 item")
    for item in itens:
        if (not isinstance(item, dict) or "produto_id" not in item or "quantidade" not in item
                or isinstance(item["quantidade"], bool) or not isinstance(item["quantidade"], int)
                or item["quantidade"] <= 0):
            raise AppError("Item de pedido inválido")


def criar_pedido():
    dados = request.get_json(silent=True)
    if not dados:
        raise AppError("Dados inválidos")

    usuario_id = dados.get("usuario_id")
    itens = dados.get("itens", [])
    if not usuario_id:
        raise AppError("Usuario ID é obrigatório")
    _validar_itens(itens)

    resultado = pedido_model.criar(usuario_id, itens)
    log.info("Pedido %s criado para usuario %s", resultado["pedido_id"], usuario_id)
    return jsonify({"dados": resultado, "sucesso": True, "mensagem": "Pedido criado com sucesso"}), 201


def listar_pedidos_usuario(usuario_id):
    return jsonify({"dados": pedido_model.listar_por_usuario(usuario_id), "sucesso": True}), 200


def listar_todos_pedidos():
    return jsonify({"dados": pedido_model.listar_todos(), "sucesso": True}), 200


def atualizar_status_pedido(pedido_id):
    dados = request.get_json(silent=True) or {}
    novo_status = dados.get("status", "")
    if novo_status not in Settings.STATUS_PEDIDO_VALIDOS:
        raise AppError("Status inválido")

    pedido_model.atualizar_status(pedido_id, novo_status)
    if novo_status == "aprovado":
        log.info("Pedido %s aprovado: preparar envio", pedido_id)
    elif novo_status == "cancelado":
        log.info("Pedido %s cancelado: devolver estoque", pedido_id)
    return jsonify({"sucesso": True, "mensagem": "Status atualizado"}), 200
