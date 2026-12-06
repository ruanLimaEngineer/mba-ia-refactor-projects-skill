import logging

from flask import jsonify, request

from src.errors import AppError, NotFoundError
from src.models import usuario_model

log = logging.getLogger(__name__)


def listar_usuarios():
    return jsonify({"dados": usuario_model.listar_todos(), "sucesso": True}), 200


def buscar_usuario(id):
    usuario = usuario_model.buscar_por_id(id)
    if not usuario:
        raise NotFoundError("Usuário não encontrado")
    return jsonify({"dados": usuario, "sucesso": True}), 200


def criar_usuario():
    dados = request.get_json(silent=True)
    if not dados:
        raise AppError("Dados inválidos")

    nome = dados.get("nome", "")
    email = dados.get("email", "")
    senha = dados.get("senha", "")
    if not nome or not email or not senha:
        raise AppError("Nome, email e senha são obrigatórios")

    novo_id = usuario_model.criar(nome, email, senha)
    log.info("Usuário criado id=%s", novo_id)
    return jsonify({"dados": {"id": novo_id}, "sucesso": True}), 201


def login():
    dados = request.get_json(silent=True) or {}
    email = dados.get("email", "")
    senha = dados.get("senha", "")
    if not email or not senha:
        raise AppError("Email e senha são obrigatórios")

    usuario = usuario_model.autenticar(email, senha)
    if not usuario:
        log.warning("Login falhou para email informado")
        raise AppError("Email ou senha inválidos", 401, {"sucesso": False})

    log.info("Login bem-sucedido id=%s", usuario["id"])
    return jsonify({"dados": usuario, "sucesso": True, "mensagem": "Login OK"}), 200
