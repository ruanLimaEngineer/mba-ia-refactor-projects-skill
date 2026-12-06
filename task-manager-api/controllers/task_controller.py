import logging

from flask import jsonify, request
from sqlalchemy.orm import joinedload

from config.settings import Settings
from database import db
from errors import AppError, NotFoundError
from models.task import Task
from services import task_service
from utils.helpers import utcnow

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


def get_tasks():
    tasks = Task.query.options(joinedload(Task.user), joinedload(Task.category)).all()
    return jsonify([t.to_detail_dict() for t in tasks]), 200


def get_task(task_id):
    task = db.session.get(Task, task_id)
    if not task:
        raise NotFoundError('Task não encontrada')
    data = task.to_dict()
    data['overdue'] = task.is_overdue()
    return jsonify(data), 200


def create_task():
    data = _corpo_json()

    title = data.get('title')
    if not title:
        raise AppError('Título é obrigatório')
    task_service.validate_title(title)

    status = task_service.validate_status(data.get('status', 'pending'))
    priority = task_service.validate_priority(data.get('priority', Settings.DEFAULT_PRIORITY))
    user_id = data.get('user_id')
    category_id = data.get('category_id')
    task_service.ensure_user_exists(user_id)
    task_service.ensure_category_exists(category_id)

    task = Task(title=title, description=data.get('description', ''), status=status,
                priority=priority, user_id=user_id, category_id=category_id)
    if data.get('due_date'):
        task.due_date = task_service.parse_due_date(
            data['due_date'], 'Formato de data inválido. Use YYYY-MM-DD')
    if data.get('tags'):
        task.tags = task_service.serialize_tags(data['tags'])

    db.session.add(task)
    _commit_or_fail('Erro ao criar task')
    log.info("Task criada: %s", task.id)
    return jsonify(task.to_dict()), 201


def update_task(task_id):
    task = db.session.get(Task, task_id)
    if not task:
        raise NotFoundError('Task não encontrada')
    data = _corpo_json()

    if 'title' in data:
        task.title = task_service.validate_title(data['title'])
    if 'description' in data:
        task.description = data['description']
    if 'status' in data:
        task.status = task_service.validate_status(data['status'])
    if 'priority' in data:
        task.priority = task_service.validate_priority(data['priority'])
    if 'user_id' in data:
        task_service.ensure_user_exists(data['user_id'])
        task.user_id = data['user_id']
    if 'category_id' in data:
        task_service.ensure_category_exists(data['category_id'])
        task.category_id = data['category_id']
    if 'due_date' in data:
        task.due_date = task_service.parse_due_date(data['due_date']) if data['due_date'] else None
    if 'tags' in data:
        task.tags = task_service.serialize_tags(data['tags'])

    task_service.touch(task)
    _commit_or_fail('Erro ao atualizar')
    log.info("Task atualizada: %s", task.id)
    return jsonify(task.to_dict()), 200


def delete_task(task_id):
    task = db.session.get(Task, task_id)
    if not task:
        raise NotFoundError('Task não encontrada')
    db.session.delete(task)
    _commit_or_fail('Erro ao deletar')
    log.info("Task deletada: %s", task_id)
    return jsonify({'message': 'Task deletada com sucesso'}), 200


def search_tasks():
    query = request.args.get('q', '')
    status = request.args.get('status', '')
    priority = request.args.get('priority', '')
    user_id = request.args.get('user_id', '')

    tasks = Task.query
    if query:
        tasks = tasks.filter(db.or_(Task.title.like(f'%{query}%'), Task.description.like(f'%{query}%')))
    if status:
        tasks = tasks.filter(Task.status == status)
    try:
        if priority:
            tasks = tasks.filter(Task.priority == int(priority))
        if user_id:
            tasks = tasks.filter(Task.user_id == int(user_id))
    except ValueError:
        raise AppError('Filtro numérico inválido')

    return jsonify([t.to_dict() for t in tasks.all()]), 200


def task_stats():
    counts = dict(db.session.query(Task.status, db.func.count(Task.id)).group_by(Task.status).all())
    total = sum(counts.values())
    done = counts.get('done', 0)
    overdue = Task.query.filter(
        Task.due_date < utcnow(), Task.status.notin_(Settings.CLOSED_STATUSES)).count()

    return jsonify({
        'total': total,
        'pending': counts.get('pending', 0),
        'in_progress': counts.get('in_progress', 0),
        'done': done,
        'cancelled': counts.get('cancelled', 0),
        'overdue': overdue,
        'completion_rate': round((done / total) * 100, 2) if total > 0 else 0
    }), 200
