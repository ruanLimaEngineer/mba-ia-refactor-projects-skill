import hmac
import hashlib

from werkzeug.security import check_password_hash, generate_password_hash

from database import db
from utils.helpers import utcnow

_HASH_PREFIXES = ("pbkdf2:", "scrypt:")


class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), default='user')
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=utcnow)

    def to_dict(self):
        """Serialização pública: nunca inclui a senha."""
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'role': self.role,
            'active': self.active,
            'created_at': str(self.created_at)
        }

    def set_password(self, pwd):
        self.password = generate_password_hash(pwd)

    def check_password(self, pwd):
        if self.password.startswith(_HASH_PREFIXES):
            return check_password_hash(self.password, pwd)
        # Legado: bancos antigos guardavam MD5; aceito apenas para migrar no próximo login.
        legacy = hashlib.md5(pwd.encode()).hexdigest()
        return hmac.compare_digest(self.password, legacy)

    def needs_rehash(self):
        return not self.password.startswith(_HASH_PREFIXES)

    def is_admin(self):
        return self.role == 'admin'
