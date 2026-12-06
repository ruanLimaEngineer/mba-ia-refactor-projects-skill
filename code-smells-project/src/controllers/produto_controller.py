import logging

from flask import jsonify, request

from src.config.settings import Settings
from src.errors import AppError, NotFoundError
from src.models import produto_model

log = logging.getLogger(__name__)


def _corpo_json():
    dados = request.get_json(silent=True)
    if not dados:
        raise AppError("Dados inválidos")
    return dados


def _numero(dados, campo, rotulo):
    valor = dados[campo]
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise AppError(f"{rotulo} inválido")
    return valor


def _validar_produto(dados, estrito=True):
    """estrito=False replica o PUT original: sem validação de tamanho do nome nem de categoria."""
    for campo, mensagem in (("nome", "Nome é obrigatório"), ("preco", "Preço é obrigatório"),
                            ("estoque", "Estoque é obrigatório")):
        if campo not in dados:
            raise AppError(mensagem)

    nome = dados["nome"]
    descricao = dados.get("descricao", "")
    categoria = dados.get("categoria", "geral")
    preco = _numero(dados, "preco", "Preço")
    estoque = _numero(dados, "estoque", "Estoque")

    if preco < 0:
        raise AppError("Preço não pode ser negativo")
    if estoque < 0:
        raise AppError("Estoque não pode ser negativo")
    if not estrito:
        return nome, descricao, preco, estoque, categoria
    if not isinstance(nome, str) or len(nome) < Settings.NOME_PRODUTO_MIN:
        raise AppError("Nome muito curto")
    if len(nome) > Settings.NOME_PRODUTO_MAX:
        raise AppError("Nome muito longo")
    if categoria not in Settings.CATEGORIAS_VALIDAS:
        raise AppError(f"Categoria inválida. Válidas: {list(Settings.CATEGORIAS_VALIDAS)}")
    return nome, descricao, preco, estoque, categoria


def listar_produtos():
    produtos = produto_model.listar_todos()
    log.info("Listando %d produtos", len(produtos))
    return jsonify({"dados": produtos, "sucesso": True}), 200


def buscar_produto(id):
    produto = produto_model.buscar_por_id(id)
    if not produto:
        raise NotFoundError("Produto não encontrado", {"sucesso": False})
    return jsonify({"dados": produto, "sucesso": True}), 200


def criar_produto():
    nome, descricao, preco, estoque, categoria = _validar_produto(_corpo_json())
    novo_id = produto_model.criar(nome, descricao, preco, estoque, categoria)
    log.info("Produto criado com ID: %s", novo_id)
    return jsonify({"dados": {"id": novo_id}, "sucesso": True, "mensagem": "Produto criado"}), 201


def atualizar_produto(id):
    if not produto_model.buscar_por_id(id):
        raise NotFoundError("Produto não encontrado")
    nome, descricao, preco, estoque, categoria = _validar_produto(_corpo_json(), estrito=False)
    produto_model.atualizar(id, nome, descricao, preco, estoque, categoria)
    return jsonify({"sucesso": True, "mensagem": "Produto atualizado"}), 200


def deletar_produto(id):
    if not produto_model.buscar_por_id(id):
        raise NotFoundError("Produto não encontrado")
    produto_model.deletar(id)
    log.info("Produto %s deletado", id)
    return jsonify({"sucesso": True, "mensagem": "Produto deletado"}), 200


def buscar_produtos():
    termo = request.args.get("q", "")
    categoria = request.args.get("categoria")
    try:
        preco_min = float(request.args["preco_min"]) if request.args.get("preco_min") else None
        preco_max = float(request.args["preco_max"]) if request.args.get("preco_max") else None
    except ValueError:
        raise AppError("Filtro de preço inválido")

    resultados = produto_model.buscar(termo, categoria, preco_min, preco_max)
    return jsonify({"dados": resultados, "total": len(resultados), "sucesso": True}), 200
