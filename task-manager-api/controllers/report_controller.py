from datetime import timedelta

from flask import jsonify

from config.settings import Settings
from database import db
from errors import NotFoundError
from models.category import Category
from models.task import Task
from models.user import User
from utils.helpers import calculate_percentage, utcnow


def _count_by(column):
    return dict(db.session.query(column, db.func.count(Task.id)).group_by(column).all())


def summary_report():
    now = utcnow()
    by_status = _count_by(Task.status)
    by_priority = _count_by(Task.priority)

    overdue_tasks = Task.query.filter(
        Task.due_date < now, Task.status.notin_(Settings.CLOSED_STATUSES)).all()
    seven_days_ago = now - timedelta(days=Settings.RECENT_DAYS)

    # Produtividade por usuário em uma consulta agregada (sem N+1).
    done_case = db.case((Task.status == 'done', 1), else_=0)
    stats_rows = (db.session.query(User.id, User.name, db.func.count(Task.id), db.func.sum(done_case))
                  .outerjoin(Task, Task.user_id == User.id).group_by(User.id, User.name).all())
    user_stats = []
    for user_id, user_name, total, completed in stats_rows:
        completed = int(completed or 0)
        user_stats.append({
            'user_id': user_id,
            'user_name': user_name,
            'total_tasks': total,
            'completed_tasks': completed,
            'completion_rate': calculate_percentage(completed, total),
        })

    return jsonify({
        'generated_at': str(now),
        'overview': {
            'total_tasks': Task.query.count(),
            'total_users': User.query.count(),
            'total_categories': Category.query.count(),
        },
        'tasks_by_status': {s: by_status.get(s, 0) for s in Settings.VALID_STATUSES},
        'tasks_by_priority': {label: by_priority.get(p, 0) for p, label in Settings.PRIORITY_LABELS.items()},
        'overdue': {
            'count': len(overdue_tasks),
            'tasks': [{
                'id': t.id,
                'title': t.title,
                'due_date': str(t.due_date),
                'days_overdue': (now - t.due_date).days,
            } for t in overdue_tasks],
        },
        'recent_activity': {
            'tasks_created_last_7_days': Task.query.filter(Task.created_at >= seven_days_ago).count(),
            'tasks_completed_last_7_days': Task.query.filter(
                Task.status == 'done', Task.updated_at >= seven_days_ago).count(),
        },
        'user_productivity': user_stats,
    }), 200


def user_report(user_id):
    user = db.session.get(User, user_id)
    if not user:
        raise NotFoundError('Usuário não encontrado')

    tasks = Task.query.filter_by(user_id=user_id).all()
    total = len(tasks)
    def count(status):
        return sum(1 for t in tasks if t.status == status)

    done = count('done')

    return jsonify({
        'user': {'id': user.id, 'name': user.name, 'email': user.email},
        'statistics': {
            'total_tasks': total,
            'done': done,
            'pending': count('pending'),
            'in_progress': count('in_progress'),
            'cancelled': count('cancelled'),
            'overdue': sum(1 for t in tasks if t.is_overdue()),
            'high_priority': sum(1 for t in tasks if t.priority <= Settings.HIGH_PRIORITY_MAX),
            'completion_rate': calculate_percentage(done, total),
        }
    }), 200
