import logging

from flask import jsonify, request
from itsdangerous import URLSafeTimedSerializer

from config.settings import Settings
from database import db
from errors import AppError, NotFoundError
from models.task import Task
from models.user import User
from utils.helpers import validate_email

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


def _find_user(user_id):
    user = db.session.get(User, user_id)
    if not user:
        raise NotFoundError('Usuário não encontrado')
    return user


def get_users():
    # Uma consulta com contagem agregada no lugar de len(u.tasks) por usuário (N+1).
    rows = (db.session.query(User, db.func.count(Task.id))
            .outerjoin(Task, Task.user_id == User.id).group_by(User.id).all())
    result = []
    for user, task_count in rows:
        data = user.to_dict()
        data['task_count'] = task_count
        result.append(data)
    return jsonify(result), 200


def get_user(user_id):
    user = _find_user(user_id)
    data = user.to_dict()
    data['tasks'] = [t.to_dict() for t in Task.query.filter_by(user_id=user_id).all()]
    return jsonify(data), 200


def create_user():
    data = _corpo_json()
    name = data.get('name')
    email = data.get('email')
    password = data.get('password')
    role = data.get('role', 'user')

    if not name:
        raise AppError('Nome é obrigatório')
    if not email:
        raise AppError('Email é obrigatório')
    if not password:
        raise AppError('Senha é obrigatória')
    if not validate_email(email):
        raise AppError('Email inválido')
    if len(password) < Settings.MIN_PASSWORD_LENGTH:
        raise AppError('Senha deve ter no mínimo 4 caracteres')
    if User.query.filter_by(email=email).first():
        raise AppError('Email já cadastrado', 409)
    if role not in Settings.VALID_ROLES:
        raise AppError('Role inválido')

    user = User(name=name, email=email, role=role)
    user.set_password(password)
    db.session.add(user)
    _commit_or_fail('Erro ao criar usuário')
    log.info("Usuário criado: %s", user.id)
    return jsonify(user.to_dict()), 201


def update_user(user_id):
    user = _find_user(user_id)
    data = _corpo_json()

    if 'name' in data:
        user.name = data['name']
    if 'email' in data:
        if not validate_email(data['email']):
            raise AppError('Email inválido')
        existing = User.query.filter_by(email=data['email']).first()
        if existing and existing.id != user_id:
            raise AppError('Email já cadastrado', 409)
        user.email = data['email']
    if 'password' in data:
        if len(data['password']) < Settings.MIN_PASSWORD_LENGTH:
            raise AppError('Senha muito curta')
        user.set_password(data['password'])
    if 'role' in data:
        if data['role'] not in Settings.VALID_ROLES:
            raise AppError('Role inválido')
        user.role = data['role']
    if 'active' in data:
        user.active = data['active']

    _commit_or_fail('Erro ao atualizar')
    return jsonify(user.to_dict()), 200


def delete_user(user_id):
    user = _find_user(user_id)
    for task in Task.query.filter_by(user_id=user_id).all():
        db.session.delete(task)
    db.session.delete(user)
    _commit_or_fail('Erro ao deletar')
    log.info("Usuário deletado: %s", user_id)
    return jsonify({'message': 'Usuário deletado com sucesso'}), 200


def get_user_tasks(user_id):
    _find_user(user_id)
    result = []
    for t in Task.query.filter_by(user_id=user_id).all():
        result.append({
            'id': t.id,
            'title': t.title,
            'description': t.description,
            'status': t.status,
            'priority': t.priority,
            'created_at': str(t.created_at),
            'due_date': str(t.due_date) if t.due_date else None,
            'overdue': t.is_overdue(),
        })
    return jsonify(result), 200


def login():
    data = _corpo_json()
    email = data.get('email')
    password = data.get('password')
    if not email or not password:
        raise AppError('Email e senha são obrigatórios')

    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        raise AppError('Credenciais inválidas', 401)
    if not user.active:
        raise AppError('Usuário inativo', 403)

    if user.needs_rehash():  # migra hashes legados no primeiro login bem-sucedido
        user.set_password(password)
        db.session.commit()

    serializer = URLSafeTimedSerializer(Settings.SECRET_KEY)
    return jsonify({
        'message': 'Login realizado com sucesso',
        'user': user.to_dict(),
        'token': serializer.dumps({'user_id': user.id}),
    }), 200
