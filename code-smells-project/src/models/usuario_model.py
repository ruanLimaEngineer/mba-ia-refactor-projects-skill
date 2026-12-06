import hmac

from werkzeug.security import check_password_hash, generate_password_hash

from src.config.settings import Settings
from src.database.connection import get_db

_HASH_PREFIXES = ("pbkdf2:", "scrypt:")


def _to_dict(row):
    """Serialização pública: nunca inclui a senha."""
    return {
        "id": row["id"],
        "nome": row["nome"],
        "email": row["email"],
        "tipo": row["tipo"],
        "criado_em": row["criado_em"],
    }


def listar_todos():
    rows = get_db().execute("SELECT * FROM usuarios").fetchall()
    return [_to_dict(row) for row in rows]


def buscar_por_id(usuario_id):
    row = get_db().execute("SELECT * FROM usuarios WHERE id = ?", (usuario_id,)).fetchone()
    return _to_dict(row) if row else None


def _senha_confere(armazenada, informada):
    if armazenada and armazenada.startswith(_HASH_PREFIXES):
        return check_password_hash(armazenada, informada)
    # Compatibilidade com bancos antigos que guardavam texto puro.
    return hmac.compare_digest(str(armazenada or ""), informada)


def autenticar(email, senha):
    row = get_db().execute("SELECT * FROM usuarios WHERE email = ?", (email,)).fetchone()
    if row and _senha_confere(row["senha"], senha):
        return {"id": row["id"], "nome": row["nome"], "email": row["email"], "tipo": row["tipo"]}
    return None


def criar(nome, email, senha, tipo=Settings.TIPO_USUARIO_PADRAO):
    db = get_db()
    cursor = db.execute(
        "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
        (nome, email, generate_password_hash(senha), tipo),
    )
    db.commit()
    return cursor.lastrowid
