# Relatório de auditoria - projeto 2

> **Origem:** produzido por **análise estática manual** seguindo o template da skill `refactor-arch` (Fase 2). Ainda NÃO é a saída de uma execução real de `claude "/refactor-arch"`; substituir por essa saída quando a skill for executada. Linhas referem-se aos arquivos **originais**, antes da refatoração.

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   Node.js + Express 4

## Summary
CRITICAL: 3 | HIGH: 4 | MEDIUM: 3 | LOW: 2

## Findings

### [CRITICAL] Hardcoded Credentials
File: src/utils.js:1-7; src/AppManager.js:45
Description: Chave de gateway live e senha do banco fixas; a chave é escrita no log.
Impact: Vazamento por repositório e logs.
Recommendation: Ler de variáveis de ambiente em src/config/ e nunca logar segredos.

### [CRITICAL] Criptografia caseira e senha padrão
File: src/utils.js:17-23; src/AppManager.js:68
Description: badCrypto (base64 truncado) e senha padrão 123456.
Impact: Senhas triviais de quebrar.
Recommendation: Usar hash adequado (bcrypt/scrypt) e exigir senha.

### [CRITICAL] God Class AppManager
File: src/AppManager.js:4-141
Description: Banco, seed, rotas, pagamento e regras no mesmo lugar.
Impact: Nada testável isoladamente.
Recommendation: Separar em config, models, controllers, views(routes) e services.

### [HIGH] Regra de negócio no handler da rota
File: src/AppManager.js:28-78
Description: Decisão de pagamento, matrícula e auditoria dentro do handler.
Impact: Regra presa à camada HTTP.
Recommendation: Mover o fluxo de checkout para controller/service.

### [HIGH] Estado global mutável
File: src/utils.js:9-25
Description: globalCache e totalRevenue globais.
Impact: Estado oculto e compartilhado.
Recommendation: Eliminar globais; usar a camada de dados.

### [HIGH] Sem transação e dados órfãos
File: src/AppManager.js:50-62,66-72,131-137
Description: Usuário criado antes do pagamento; DELETE deixa órfãos.
Impact: Dados sujos.
Recommendation: Operações atômicas e remoção em cascata.

### [HIGH] Rotas financeiras e de exclusão sem autenticação
File: src/AppManager.js:80,131
Description: Relatório financeiro e delete de usuário abertos.
Impact: Dados financeiros expostos.
Recommendation: Proteger com middleware de autenticação (recomendado; não implementado para não mudar o contrato).

### [MEDIUM] Query N+1 em callbacks aninhados
File: src/AppManager.js:80-129
Description: Consultas aninhadas no relatório.
Impact: Latência cresce com o volume.
Recommendation: Consulta única com JOIN.

### [MEDIUM] Erros ignorados nos callbacks
File: src/AppManager.js:57,92,104,106,133-136
Description: Callbacks sem tratamento de err.
Impact: Falhas silenciosas.
Recommendation: Propagar erros ao error handler.

### [MEDIUM] Callbacks aninhados no lugar de async/await (API de estilo obsoleto)
File: src/AppManager.js:37-77
Description: Callback hell em vez de async/await.
Impact: Difícil de ler e propagar erro.
Recommendation: Converter para async/await com promisify.

### [LOW] Números e strings mágicos
File: src/AppManager.js:46; src/utils.js:19-22
Description: '4', 'PAID', 10000 iterações literais.
Impact: Intenção obscura.
Recommendation: Extrair constantes nomeadas.

### [LOW] Nomes crípticos e variável sem uso
File: src/AppManager.js:29-33; src/utils.js:10
Description: u, e, p, cid, cc.
Impact: Legibilidade.
Recommendation: Renomear com nomes descritivos.

## Deprecated APIs
- Callbacks aninhados no lugar de async/await (API de estilo obsoleto) (src/AppManager.js:37-77) -> Converter para async/await com promisify.

================================
Total: 12 findings
================================
```
