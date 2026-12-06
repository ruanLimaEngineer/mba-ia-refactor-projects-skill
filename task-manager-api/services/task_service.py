"""Validações e regras de tarefas compartilhadas entre criar e atualizar."""
from datetime import datetime

from config.settings import Settings
from database import db
from errors import AppError, NotFoundError
from models.category import Category
from models.user import User
from utils.helpers import utcnow


def validate_title(title):
    if len(title) < Settings.MIN_TITLE_LENGTH:
        raise AppError('Título muito curto')
    if len(title) > Settings.MAX_TITLE_LENGTH:
        raise AppError('Título muito longo')
    return title


def validate_status(status):
    if status not in Settings.VALID_STATUSES:
        raise AppError('Status inválido')
    return status


def validate_priority(priority):
    if (isinstance(priority, bool) or not isinstance(priority, int)
            or priority < Settings.MIN_PRIORITY or priority > Settings.MAX_PRIORITY):
        raise AppError('Prioridade deve ser entre 1 e 5')
    return priority


def ensure_user_exists(user_id):
    if user_id and not db.session.get(User, user_id):
        raise NotFoundError('Usuário não encontrado')


def ensure_category_exists(category_id):
    if category_id and not db.session.get(Category, category_id):
        raise NotFoundError('Categoria não encontrada')


def serialize_tags(tags):
    return ','.join(tags) if isinstance(tags, list) else tags


def parse_due_date(value, message='Formato de data inválido'):
    try:
        return datetime.strptime(value, '%Y-%m-%d')
    except (TypeError, ValueError):
        raise AppError(message)


def touch(task):
    task.updated_at = utcnow()
