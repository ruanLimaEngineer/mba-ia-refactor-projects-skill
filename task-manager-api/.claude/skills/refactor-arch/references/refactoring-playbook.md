# Playbook de refatoração (Fase 3)

Padrões de transformação **antes → depois**. Cada padrão resolve um ou mais anti-patterns do catálogo. Os exemplos usam Python/Flask e Node/Express; **traduza para a stack detectada** preservando a ideia. Ordem sugerida de aplicação: P-01, P-02, P-04, P-05/06/07, P-08, P-10, P-11, P-12/13, P-15 a P-18.

---

## P-01 Configuração via ambiente (resolve AP-01, AP-09, AP-17)

Antes (Python):
```python
app.config["SECRET_KEY"] = "minha-chave-super-secreta-123"
app.config["DEBUG"] = True
```
Depois:
```python
# config/settings.py
import os, secrets
class Settings:
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    DEBUG = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    PORT = int(os.environ.get("PORT", "5000"))
```
Antes (Node):
```js
const config = { dbPass: "senha_super_secreta_prod_123", paymentGatewayKey: "pk_live_123", port: 3000 };
```
Depois:
```js
// config/settings.js
module.exports = {
  port: Number(process.env.PORT) || 3000,
  paymentGatewayKey: process.env.PAYMENT_GATEWAY_KEY || '',
};
```
Passos: criar `.env.example` sem segredos; nunca devolver config em respostas (remover `secret_key`, `debug` do health).

## P-02 Queries parametrizadas (resolve AP-02)

Antes:
```python
cursor.execute("SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'")
```
Depois:
```python
cursor.execute("SELECT * FROM usuarios WHERE email = ?", (email,))
```
Filtros dinâmicos: monte a cláusula com **placeholders** e uma lista de parâmetros:
```python
sql, params = "SELECT * FROM produtos WHERE 1=1", []
if termo:
    sql += " AND (nome LIKE ? OR descricao LIKE ?)"; params += [f"%{termo}%"] * 2
cursor.execute(sql, params)
```
JavaScript: `db.get("... WHERE id = ?", [id], cb)`; nunca template string com entrada do usuário.

## P-03 Endpoints administrativos perigosos (resolve AP-03)

Antes:
```python
@app.route("/admin/query", methods=["POST"])
def executar_query():
    cursor.execute(request.get_json()["sql"])
```
Depois: **remova** rotas que executam SQL arbitrário. Para rotas de manutenção legítimas (reset), registre-as somente se `ENABLE_ADMIN_ENDPOINTS=true` e exija autenticação/papel de admin; documente a mudança de comportamento.

## P-04 Hash de senha e nunca serializar segredo (resolve AP-04)

Antes:
```python
cursor.execute("INSERT INTO usuarios (...) VALUES ('" + nome + "', '" + senha + "')")
return {"senha": row["senha"]}
```
Depois (Python):
```python
from werkzeug.security import generate_password_hash, check_password_hash
hash_ = generate_password_hash(senha)           # ao criar (e no seed)
ok = check_password_hash(row["senha"], senha)   # ao autenticar
# serializer do usuário NÃO inclui o campo senha
```
Depois (Node, sem dependência nova):
```js
const crypto = require('crypto');
const hash = (pwd) => { const salt = crypto.randomBytes(16).toString('hex');
  return salt + ':' + crypto.scryptSync(pwd, salt, 64).toString('hex'); };
const verify = (pwd, stored) => { const [salt, h] = stored.split(':');
  return crypto.timingSafeEqual(Buffer.from(h, 'hex'), crypto.scryptSync(pwd, salt, 64)); };
```
Compatibilidade: se existirem senhas legadas (texto puro/md5), aceite-as na verificação e re-hasheie no próximo login.

## P-05 Quebrar God Class/Module em camadas por domínio (resolve AP-05)

Antes: `models.py` (produtos + usuários + pedidos + relatório) e `app.py` (rotas + SQL admin).
Depois: um model e um controller por domínio, rotas num único módulo, entry point curto:
```
models/produto_model.py  usuario_model.py  pedido_model.py
controllers/produto_controller.py  usuario_controller.py  pedido_controller.py  relatorio_controller.py
views/routes.py
app.py   # create_app(): config, db, routes, error handlers
```
Passos: (1) crie as pastas; (2) mova funções preservando assinaturas; (3) ajuste imports; (4) apague o arquivo antigo.

## P-06 Mover lógica de negócio para a camada certa (resolve AP-06)

Antes (controller com efeitos de negócio):
```python
if novo_status == "aprovado":
    print("NOTIFICAÇÃO: Pedido aprovado! Preparar envio.")
```
Depois: regra em service/model, controller só orquestra:
```python
# services/pedido_service.py
def atualizar_status(pedido_id, novo_status):
    pedido_model.atualizar_status(pedido_id, novo_status)
    notificacao.pedido_status_mudou(pedido_id, novo_status)   # logger/fila
# controller
pedido_service.atualizar_status(pedido_id, status)
```
Cálculo de desconto/total sai da função de consulta e vira função pura com constantes de config (P-17).

## P-07 Injeção de dependência e fim do estado global (resolve AP-07)

Antes:
```python
db_connection = None
def get_db():
    global db_connection
    ...
```
Depois (Flask: conexão por requisição):
```python
from flask import g, current_app
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DB_PATH"]); g.db.row_factory = sqlite3.Row
    return g.db
def close_db(exc=None):
    db = g.pop("db", None); db and db.close()
app.teardown_appcontext(close_db)
```
Node: exporte uma **factory** (`createDb()`) e passe a instância aos models/serviços no composition root; substitua `globalCache`/contadores por um objeto de cache injetado ou remova se sem uso.

## P-08 Transações e integridade (resolve AP-08, AP-19)

Antes (pedido sem rollback; remoção deixa órfãos):
```python
cursor.execute("INSERT INTO pedidos ..."); ...; cursor.execute("UPDATE produtos SET estoque = estoque - ...")
db.commit()
```
Depois:
```python
try:
    ...validar tudo...
    cursor.execute("INSERT INTO pedidos ...", ...)
    ...  # itens e baixa de estoque com UPDATE ... WHERE estoque >= ?
    db.commit()
except Exception:
    db.rollback(); raise
```
Baixa de estoque atômica: `UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?` e conferir `rowcount`. Node: serialize escritas (fila/mutex) ao usar uma única conexão e envolva em `BEGIN`/`COMMIT`/`ROLLBACK`. Remoção de pai: apague dependentes na mesma transação ou use `ON DELETE CASCADE`.

## P-09 Execução segura (resolve AP-09)

`app.run(host=cfg.HOST, port=cfg.PORT, debug=cfg.DEBUG)` com `DEBUG` falso por padrão; 500 devolvem mensagem genérica e o detalhe vai para o log (P-12/P-16).

## P-10 Eliminar N+1 (resolve AP-10)

Antes:
```python
for pedido in pedidos:
    itens = cursor2.execute("SELECT * FROM itens_pedido WHERE pedido_id = ?", (pedido["id"],))
    for item in itens: cursor3.execute("SELECT nome FROM produtos WHERE id = ?", ...)
```
Depois: uma consulta com JOIN, agrupando em memória:
```python
rows = cursor.execute("""
  SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
         i.produto_id, i.quantidade, i.preco_unitario, pr.nome AS produto_nome
  FROM pedidos p
  LEFT JOIN itens_pedido i ON i.pedido_id = p.id
  LEFT JOIN produtos pr ON pr.id = i.produto_id
  ORDER BY p.id, i.id""").fetchall()
```
ORM: `joinedload`/`selectinload` (SQLAlchemy), `include` (Sequelize/Prisma). Node com callbacks aninhados: substitua por **uma** query com JOIN e monte o resultado no controller/model.

## P-11 Extrair duplicação (resolve AP-11)

Antes (mapeamento campo a campo repetido 5x):
```python
{"id": row["id"], "nome": row["nome"], ...}
```
Depois:
```python
def _produto_to_dict(row): return {k: row[k] for k in ("id","nome","descricao","preco","estoque","categoria","ativo","criado_em")}
```
Condições repetidas (`due_date < now and status not in (...)`) viram **um** método no model (`Task.is_overdue()`), usado por rotas, relatórios e serialização. Validações de criar/atualizar viram um validador compartilhado.

## P-12 Tratamento de erro centralizado (resolve AP-12)

Antes: `try/except` em todo handler, `except:` genérico, `str(e)` na resposta.
Depois:
```python
# errors.py
class AppError(Exception):
    def __init__(self, message, status=400, extra=None): ...
# middlewares/error_handler.py
def register_error_handlers(app):
    @app.errorhandler(AppError)
    def _app(e): return jsonify({"erro": e.message, **(e.extra or {})}), e.status
    @app.errorhandler(Exception)
    def _any(e): app.logger.exception("erro não tratado"); return jsonify({"erro": "Erro interno"}), 500
```
Node (Express): `app.use((err, req, res, next) => ...)` no fim; handlers `async` com wrapper `asyncHandler(fn)` que encaminha `catch` para `next`. Controllers lançam `AppError`/`NotFoundError`.

## P-13 Validação de entrada centralizada (resolve AP-13)

Crie funções `validar_<entidade>(dados)` que checam presença, **tipo**, faixa e formato e lançam `AppError(400)`. Exemplo:
```python
def exigir_numero(dados, campo, minimo=0):
    v = dados.get(campo)
    if isinstance(v, bool) or not isinstance(v, (int, float)): raise AppError(f"{campo} inválido", 400)
    if v < minimo: raise AppError(f"{campo} não pode ser negativo", 400)
    return v
```
Corpo ausente: `dados = request.get_json(silent=True) or {}`.

## P-14 Autenticação e autorização (resolve AP-14)

Token fake → token assinado (`itsdangerous.URLSafeTimedSerializer` no Flask, `jsonwebtoken`/HMAC no Node) e middleware `require_role("admin")` nas rotas administrativas. **Atenção:** se o projeto não tem autenticação hoje, adicionar exigência de token muda o contrato; neste caso registre como recomendação no resumo final em vez de aplicar.

## P-15 Trocar APIs deprecated (resolve AP-15)

| Antes | Depois |
|---|---|
| `datetime.utcnow()` | `datetime.now(timezone.utc)` (se a coluna é *naive*, use helper `utcnow()` que remove `tzinfo` para manter comparabilidade) |
| `Model.query.get(id)` | `db.session.get(Model, id)` |
| `hashlib.md5(pwd)` | `generate_password_hash(pwd)` |
| callbacks `db.run(sql, cb)` aninhados | `util.promisify`/wrapper de Promise + `async/await` |

## P-16 Logging adequado (resolve AP-16)

Antes: `print("Usuário criado: " + email)`, `console.log(\`Processando cartão ${cc}\`)`.
Depois: `logging.getLogger(__name__).info("usuario criado id=%s", id)`; nunca logar cartão/senha/token (mascare: `****4444`).

## P-17 Constantes nomeadas (resolve AP-17)

```python
# config/settings.py
FAIXAS_DESCONTO = [(10000, 0.10), (5000, 0.05), (1000, 0.02)]   # (faturamento mínimo, percentual)
STATUS_PEDIDO_VALIDOS = ("pendente", "aprovado", "enviado", "entregue", "cancelado")
```
Substitua os literais por essas constantes.

## P-18 Limpeza (resolve AP-18)

Remova imports e variáveis sem uso, dependências não usadas do manifesto, renomeie variáveis crípticas (`u`, `e`, `cid` → `userName`, `email`, `courseId`) e evite sombrear builtins (`id` → `produto_id`).

---

## Checklist de aplicação por finding

Para cada finding aprovado na Fase 2: (1) identifique o padrão; (2) aplique no menor escopo; (3) rode a validação rápida (boot) a cada grupo de mudanças; (4) marque o finding como resolvido no resumo final. Ao terminar, rode a validação completa (boot + todos os endpoints).
