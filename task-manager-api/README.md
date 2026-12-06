# task-manager-api

API de Task Manager em Python/Flask, refatorada para MVC com a skill `refactor-arch` (ver `.claude/skills/refactor-arch/`). O projeto já tinha `models/`, `routes/`, `services/` e `utils/`; a refatoração criou `controllers/`, `config/` e `middlewares/` e corrigiu as fronteiras entre as camadas.

## Como rodar

```bash
pip install -r requirements.txt
python seed.py
python app.py
```

A aplicação sobe em `http://localhost:5000`. O `seed.py` popula o banco SQLite (`tasks.db`) com usuários, categorias e tasks de exemplo; rode-o antes do primeiro boot. Variáveis de ambiente opcionais: ver `.env.example`.

## Estrutura (MVC)

```
app.py                    # entry point / composition root (create_app)
config/settings.py        # única camada que lê o ambiente + constantes de negócio
models/                   # User, Task, Category (regra de "atrasada" em Task.is_overdue)
controllers/              # task, user, report, category: fluxo e validação
routes/                   # só roteamento (Blueprints)
services/                 # notification_service (SMTP via ambiente), task_service (validações)
middlewares/error_handler.py
errors.py                 # AppError, NotFoundError
utils/helpers.py          # utilitários (utcnow, parse_date, ...)
```

## Endpoints

`GET /`, `GET /health`, `GET|POST /tasks`, `GET /tasks/search`, `GET /tasks/stats`, `GET|PUT|DELETE /tasks/<id>`, `GET|POST /users`, `GET|PUT|DELETE /users/<id>`, `GET /users/<id>/tasks`, `POST /login`, `GET /reports/summary`, `GET /reports/user/<id>`, `GET|POST /categories`, `PUT|DELETE /categories/<id>`.

## Mudanças de comportamento (por segurança)

- Respostas de usuário e do login não incluem mais o campo `password`.
- Senhas passam a ser guardadas com hash forte (werkzeug); hashes MD5 antigos continuam aceitos e são migrados no primeiro login.
- O token do login deixou de ser `fake-jwt-token-<id>` e passa a ser assinado (itsdangerous). Nenhuma rota valida o token ainda: autenticação/autorização das rotas continua pendente (ver relatório de auditoria).
- Entradas com tipo inválido (ex.: `priority` texto, filtros numéricos inválidos) respondem 400 em vez de 500.
- Credenciais de SMTP, `SECRET_KEY` e modo debug vêm de variáveis de ambiente.

## Verificação em execução

Subi a versão **original** (commit `6d1ce62`, porta 5103) e a refatorada (porta 5104), cada uma com o seu banco populado por `seed.py`, e chamei 47 requisições cobrindo todas as rotas de tarefas, usuários, login, relatórios e categorias (sucesso, validação e inexistência). Status, formato e valores foram **idênticos** em todas, ignorando apenas timestamps, o hash de senha (que não é mais devolvido) e o token do login (agora assinado). `py_compile` passa em todos os arquivos. Não há testes automatizados.