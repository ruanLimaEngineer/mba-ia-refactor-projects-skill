# Relatório de auditoria - projeto 3

> **Origem:** produzido por **análise estática manual** seguindo o template da skill `refactor-arch` (Fase 2). Ainda NÃO é a saída de uma execução real de `claude "/refactor-arch"`; substituir por essa saída quando a skill for executada. Linhas referem-se aos arquivos **originais**, antes da refatoração.

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.0 + SQLAlchemy

## Summary
CRITICAL: 2 | HIGH: 3 | MEDIUM: 4 | LOW: 3

## Findings

### [CRITICAL] Hash fraco (MD5) exposto nas respostas
File: models/user.py:21,29,32; routes/user_routes.py:85,209
Description: Senhas com MD5 e hash devolvido por to_dict.
Impact: Hash exposto e fraco.
Recommendation: Usar werkzeug.security e remover password do to_dict.

### [CRITICAL] Hardcoded Credentials
File: app.py:13; services/notification_service.py:9-10
Description: SECRET_KEY e credenciais SMTP fixas.
Impact: Vazamento de segredos.
Recommendation: Mover para config/settings.py via variáveis de ambiente.

### [HIGH] Lógica de negócio nas rotas
File: routes/task_routes.py:11-299; routes/report_routes.py:12-155
Description: Validação, regra e serialização dentro das rotas.
Impact: A camada de rotas virou controller + model.
Recommendation: Extrair controllers e deixar rotas apenas roteando.

### [HIGH] Autenticação falsa
File: routes/user_routes.py:119-122,207-211
Description: Token fake-jwt-token-<id> e nenhuma rota autorizada.
Impact: Sem autenticação real.
Recommendation: Registrar como achado; token verificável (não implementado para preservar o contrato).

### [HIGH] debug=True com host 0.0.0.0
File: app.py:34
Description: Debug exposto na rede.
Impact: Console de debug acessível.
Recommendation: Controlar por variável de ambiente.

### [MEDIUM] Query N+1
File: routes/task_routes.py:41-57; routes/user_routes.py:22; routes/report_routes.py:55-68,163
Description: Usuário/categoria por tarefa e len(u.tasks).
Impact: Escala mal.
Recommendation: Eager loading/JOIN.

### [MEDIUM] Duplicação da regra de tarefa atrasada
File: routes/task_routes.py:30-39,71-80,284-287; user_routes.py:171-180; report_routes.py:33-43,132-135
Description: Regra copiada em 6 lugares, existindo Task.is_overdue sem uso.
Impact: Correção em um lugar esquece os outros.
Recommendation: Usar Task.is_overdue.

### [MEDIUM] except genérico sem tratamento centralizado
File: routes/task_routes.py:62,138,204,236; user_routes.py:130,149; report_routes.py:186,207,221
Description: except: engolindo erros.
Impact: Erros silenciados.
Recommendation: Error handler centralizado.

### [MEDIUM] APIs deprecated: datetime.utcnow() e Query.get()
File: models/*.py; routes/*.py; utils/helpers.py:38
Description: Usos de utcnow() e Query.get().
Impact: Quebram em upgrades.
Recommendation: datetime.now(timezone.utc) e db.session.get().

### [LOW] print como log
File: routes/task_routes.py:149,153,219,234; services/notification_service.py:21,24
Description: Logs via print.
Impact: Sem níveis.
Recommendation: Módulo logging.

### [LOW] Números mágicos
File: routes/task_routes.py:96-114; user_routes.py:64; report_routes.py:45
Description: Valores 3, 200, 1-5, 4, 7 literais.
Impact: Difícil de manter.
Recommendation: Constantes em config.

### [LOW] Imports e dependências sem uso, código morto
File: app.py:7; routes/*.py; utils/helpers.py:57-108; requirements.txt
Description: os/sys/json, marshmallow, requests e process_task_data sem uso.
Impact: Ruído.
Recommendation: Remover.

## Deprecated APIs
- APIs deprecated: datetime.utcnow() e Query.get() (models/*.py; routes/*.py; utils/helpers.py:38) -> datetime.now(timezone.utc) e db.session.get().

================================
Total: 12 findings
================================
```
