# Relatório de auditoria - projeto 1

> **Origem:** produzido por **análise estática manual** seguindo o template da skill `refactor-arch` (Fase 2). Ainda NÃO é a saída de uma execução real de `claude "/refactor-arch"`; substituir por essa saída quando a skill for executada. Linhas referem-se aos arquivos **originais**, antes da refatoração.

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask 3.1.1

## Summary
CRITICAL: 5 | HIGH: 4 | MEDIUM: 3 | LOW: 3

## Findings

### [CRITICAL] SQL Injection por concatenação de strings
File: models.py:28,48-50,58-61,68,92,109-111,126-129,140,148-166,174,188,220,279-281,289-297
Description: Queries montadas com f-strings/concatenação com entrada do usuário.
Impact: Qualquer cliente lê, altera ou apaga o banco (ex.: login com ' OR '1'='1').
Recommendation: Usar queries parametrizadas (placeholders ?) em todos os models.

### [CRITICAL] Hardcoded Credentials (SECRET_KEY) exposta pela API
File: app.py:7; controllers.py:285-289
Description: SECRET_KEY fixa no código e devolvida pelo /health.
Impact: Vazamento do segredo pela própria API.
Recommendation: Mover para config/settings.py lendo variável de ambiente; remover do /health.

### [CRITICAL] Endpoints administrativos sem autenticação
File: app.py:47-78
Description: /admin/query executa SQL arbitrário e /admin/reset-db apaga o banco, ambos abertos.
Impact: Tomada total do sistema.
Recommendation: Remover /admin/query; proteger ou remover /admin/reset-db.

### [CRITICAL] Senhas em texto puro e expostas em listagens
File: database.py:75-83; models.py:83,99,109-111
Description: Senhas gravadas e devolvidas sem hash.
Impact: Comprometimento de contas.
Recommendation: Hash com werkzeug.security e nunca serializar a senha.

### [CRITICAL] God Class / God Module
File: models.py:1-314; app.py:1-88
Description: Um único models.py concentra 4 domínios, SQL, validação e relatório; app.py mistura rotas e SQL de admin.
Impact: Impossível testar em isolamento; qualquer mudança afeta tudo.
Recommendation: Separar em models, controllers e views por domínio.

### [HIGH] Regra de negócio em model/controller
File: models.py:133-169,256-262; controllers.py:208-210,247-250
Description: Total do pedido, desconto e notificações (print) dentro de model/controller.
Impact: Regra duplicada e sem teste.
Recommendation: Extrair a regra para o controller/serviço do domínio.

### [HIGH] Estado global mutável (conexão)
File: database.py:4-10
Description: db_connection global compartilhada.
Impact: Estado compartilhado entre requisições.
Recommendation: Abrir conexão por requisição em database.py/config.

### [HIGH] Pedido sem transação e check-then-act de estoque
File: models.py:133-169
Description: Estoque verificado antes de gravar, sem transação/rollback.
Impact: Dados inconsistentes e venda acima do estoque.
Recommendation: Envolver em transação com rollback.

### [HIGH] debug=True fixo
File: app.py:8,88
Description: Modo debug ligado no código.
Impact: Console de debug exposto.
Recommendation: Controlar por variável de ambiente em config.

### [MEDIUM] Query N+1
File: models.py:171-233
Description: Cursores aninhados ao listar pedidos.
Impact: 1+N+M consultas por requisição.
Recommendation: Resolver com JOIN/consulta única.

### [MEDIUM] Tratamento de erros repetido e vazando detalhes
File: controllers.py (todas as funções)
Description: try/except em cada controller devolvendo str(e).
Impact: Vazamento de detalhes e respostas inconsistentes.
Recommendation: Error handler centralizado em middlewares/error_handler.py.

### [MEDIUM] Validação de entrada ausente
File: controllers.py:43-50,87-90,118-121
Description: preco<0 com string vira erro 500.
Impact: 500 no lugar de 400.
Recommendation: Validar tipos e faixas no controller.

### [LOW] print como log
File: controllers.py:8,57,106,161,179,208-210,248-250
Description: Logs via print.
Impact: Sem nível, formato ou controle.
Recommendation: Usar o módulo logging.

### [LOW] Magic numbers e listas inline
File: models.py:256-262; controllers.py:52,242
Description: Faixas de desconto, status e categorias literais.
Impact: Difícil de manter.
Recommendation: Extrair constantes para config.

### [LOW] Imports sem uso e shadowing de builtin
File: models.py:2; database.py:2; controllers.py:14,24,64,98
Description: Imports mortos e variável id sombreando builtin.
Impact: Legibilidade.
Recommendation: Remover imports e renomear variáveis.

## Deprecated APIs
- Nenhuma encontrada

================================
Total: 15 findings
================================
```
