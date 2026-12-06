import logging

from flask import jsonify, request

from config.settings import Settings
from database import db
from errors import AppError, NotFoundError
from models.category import Category
from models.task import Task

log = logging.getLogger(__name__)


def _corpo_json():
    data = request.get_json(silent=True)
    if not data:
        raise AppError('Dados inválidos')
    return data


def _commit_or_fail(mensagem):
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        log.exception(mensagem)
        raise AppError(mensagem, 500)


def _find_category(cat_id):
    category = db.session.get(Category, cat_id)
    if not category:
        raise NotFoundError('Categoria não encontrada')
    return category


def get_categories():
    rows = (db.session.query(Category, db.func.count(Task.id))
            .outerjoin(Task, Task.category_id == Category.id).group_by(Category.id).all())
    result = []
    for category, task_count in rows:
        data = category.to_dict()
        data['task_count'] = task_count
        result.append(data)
    return jsonify(result), 200


def create_category():
    data = _corpo_json()
    if not data.get('name'):
        raise AppError('Nome é obrigatório')

    category = Category(name=data['name'], description=data.get('description', ''),
                        color=data.get('color', Settings.DEFAULT_COLOR))
    db.session.add(category)
    _commit_or_fail('Erro ao criar categoria')
    return jsonify(category.to_dict()), 201


def update_category(cat_id):
    category = _find_category(cat_id)
    data = _corpo_json()
    if 'name' in data:
        category.name = data['name']
    if 'description' in data:
        category.description = data['description']
    if 'color' in data:
        category.color = data['color']
    _commit_or_fail('Erro ao atualizar')
    return jsonify(category.to_dict()), 200


def delete_category(cat_id):
    category = _find_category(cat_id)
    db.session.delete(category)
    _commit_or_fail('Erro ao deletar')
    return jsonify({'message': 'Categoria deletada'}), 200
