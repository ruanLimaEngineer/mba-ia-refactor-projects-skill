from src.config.settings import Settings
from src.database.connection import get_db
from src.errors import AppError

_SELECT_PEDIDOS = """
    SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
           i.produto_id, i.quantidade, i.preco_unitario, pr.nome AS produto_nome
    FROM pedidos p
    LEFT JOIN itens_pedido i ON i.pedido_id = p.id
    LEFT JOIN produtos pr ON pr.id = i.produto_id
"""


def _agrupar_pedidos(rows):
    """Agrupa as linhas do JOIN em pedidos com seus itens (1 consulta, sem N+1)."""
    pedidos = {}
    for row in rows:
        pedido = pedidos.setdefault(row["id"], {
            "id": row["id"],
            "usuario_id": row["usuario_id"],
            "status": row["status"],
            "total": row["total"],
            "criado_em": row["criado_em"],
            "itens": [],
        })
        if row["produto_id"] is not None:
            pedido["itens"].append({
                "produto_id": row["produto_id"],
                "produto_nome": row["produto_nome"] or "Desconhecido",
                "quantidade": row["quantidade"],
                "preco_unitario": row["preco_unitario"],
            })
    return list(pedidos.values())


def listar_todos():
    rows = get_db().execute(_SELECT_PEDIDOS + " ORDER BY p.id, i.id").fetchall()
    return _agrupar_pedidos(rows)


def listar_por_usuario(usuario_id):
    rows = get_db().execute(
        _SELECT_PEDIDOS + " WHERE p.usuario_id = ? ORDER BY p.id, i.id", (usuario_id,)
    ).fetchall()
    return _agrupar_pedidos(rows)


def criar(usuario_id, itens):
    """Cria pedido, itens e baixa de estoque em uma única transação."""
    db = get_db()
    try:
        linhas = []
        total = 0
        for item in itens:
            produto = db.execute(
                "SELECT id, nome, preco, estoque FROM produtos WHERE id = ?", (item["produto_id"],)
            ).fetchone()
            if produto is None:
                raise AppError(f"Produto {item['produto_id']} não encontrado", 400, {"sucesso": False})
            if produto["estoque"] < item["quantidade"]:
                raise AppError(f"Estoque insuficiente para {produto['nome']}", 400, {"sucesso": False})
            total += produto["preco"] * item["quantidade"]
            linhas.append((item, produto["preco"]))

        cursor = db.execute(
            "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, 'pendente', ?)",
            (usuario_id, total),
        )
        pedido_id = cursor.lastrowid

        for item, preco in linhas:
            db.execute(
                "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) VALUES (?, ?, ?, ?)",
                (pedido_id, item["produto_id"], item["quantidade"], preco),
            )
            baixa = db.execute(
                "UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?",
                (item["quantidade"], item["produto_id"], item["quantidade"]),
            )
            if baixa.rowcount == 0:
                raise AppError("Estoque insuficiente", 400, {"sucesso": False})

        db.commit()
        return {"pedido_id": pedido_id, "total": total}
    except Exception:
        db.rollback()
        raise


def atualizar_status(pedido_id, novo_status):
    db = get_db()
    db.execute("UPDATE pedidos SET status = ? WHERE id = ?", (novo_status, pedido_id))
    db.commit()


def totais_para_relatorio():
    """Retorna (total_pedidos, faturamento, contagem_por_status)."""
    db = get_db()
    total_pedidos, faturamento = db.execute(
        "SELECT COUNT(*), COALESCE(SUM(total), 0) FROM pedidos"
    ).fetchone()
    por_status = {status: 0 for status in Settings.STATUS_PEDIDO_VALIDOS}
    for row in db.execute("SELECT status, COUNT(*) AS qtd FROM pedidos GROUP BY status"):
        por_status[row["status"]] = row["qtd"]
    return total_pedidos, faturamento, por_status
