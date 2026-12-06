# Refatoração arquitetural automatizada com a skill `refactor-arch`

Desafio: criar uma **Skill** (Claude Code) que analisa, audita e refatora qualquer projeto backend para o padrão **MVC**, e provar que ela é agnóstica de tecnologia aplicando-a a três projetos legados:

| # | Projeto | Stack |
|---|---|---|
| 1 | `code-smells-project/` | Python / Flask 3.1.1 (API de E-commerce) |
| 2 | `ecommerce-api-legacy/` | Node.js / Express 4 (LMS API com checkout) |
| 3 | `task-manager-api/` | Python / Flask 3.0 + SQLAlchemy (Task Manager, já em camadas) |

A skill vive em `.claude/skills/refactor-arch/` (uma cópia idêntica em cada projeto).

> **Status honesto:** a skill, a análise manual e as refatorações dos 3 projetos estão escritas e commitadas. A **execução real** de `claude "/refactor-arch"` e a **validação em execução** (boot + chamadas aos endpoints, screenshots/logs) **ainda não foram feitas**: a refatoração foi aplicada seguindo o playbook da skill e só passou por checagem de sintaxe. Veja "Pendências" ao final.

---

## A) Análise Manual

Problemas identificados lendo o código **antes** de escrever a skill (linhas referem-se aos arquivos originais, antes da refatoração). Cada projeto tem mais de 5 achados, com ao menos 1 CRITICAL/HIGH, 2 MEDIUM e 2 LOW.

### Projeto 1: `code-smells-project` (Flask)

| Sev. | Problema | Onde | Por que importa |
|---|---|---|---|
| CRITICAL | SQL Injection por concatenação de strings em todas as queries | `models.py:28,48-50,58-61,68,92,109-111,126-129,140,148-166,174,188,220,279-281,289-297` | Qualquer cliente lê/altera/apaga o banco (ex.: login com `' OR '1'='1`) |
| CRITICAL | `SECRET_KEY` hardcoded e devolvida pelo `/health` | `app.py:7`, `controllers.py:285-289` | Vazamento de segredo pela própria API |
| CRITICAL | Endpoints `/admin/query` (SQL arbitrário) e `/admin/reset-db` sem autenticação | `app.py:47-78` | Tomada total do sistema |
| CRITICAL | Senhas em texto puro (seed, banco) e devolvidas em listagens | `database.py:75-83`, `models.py:83,99,109-111` | Comprometimento de contas |
| CRITICAL | `models.py` é um God Module (4 domínios + relatório) e `app.py` mistura rotas com SQL de admin | `models.py:1-314`, `app.py:1-88` | Impossível testar isolado |
| HIGH | Regra de negócio dentro do model/controller (total do pedido, desconto, notificações por `print`) | `models.py:133-169,256-262`, `controllers.py:208-210,247-250` | Regra duplicada e sem teste |
| HIGH | Conexão global mutável `db_connection` | `database.py:4-10` | Estado compartilhado entre requisições |
| HIGH | Pedido sem transação/rollback e estoque verificado antes de gravar (check-then-act) | `models.py:133-169` | Dados inconsistentes, venda acima do estoque |
| HIGH | `debug=True` fixo | `app.py:8,88` | Console de debug exposto |
| MEDIUM | N+1 ao listar pedidos (cursores aninhados) | `models.py:171-233` | 1 + N + M consultas por requisição |
| MEDIUM | `try/except` repetido em todo controller, devolvendo `str(e)` | `controllers.py` (todas as funções) | Vazamento de detalhes e respostas inconsistentes |
| MEDIUM | Validação de tipo ausente (`preco < 0` com string vira 500) | `controllers.py:43-50,87-90,118-121` | 500 no lugar de 400 |
| LOW | `print` como log | `controllers.py:8,57,106,161,179,208-210,248-250` | Sem nível, formato ou controle |
| LOW | Magic numbers/listas inline (faixas de desconto, status, categorias) | `models.py:256-262`, `controllers.py:52,242` | Difícil de manter |
| LOW | Imports sem uso e `id` sombreando builtin | `models.py:2`, `database.py:2`, `controllers.py:14,24,64,98` | Legibilidade |

### Projeto 2: `ecommerce-api-legacy` (Express)

| Sev. | Problema | Onde | Por que importa |
|---|---|---|---|
| CRITICAL | Credenciais e chave de gateway live hardcoded (`pk_live_...`, senha do banco) e a chave é escrita no log | `src/utils.js:1-7`, `src/AppManager.js:45` | Vazamento por repositório e logs |
| CRITICAL | "Criptografia" caseira (`badCrypto`, base64 truncado) e senha padrão `123456` | `src/utils.js:17-23`, `src/AppManager.js:68` | Senhas triviais de quebrar |
| CRITICAL | God Class `AppManager`: banco, seed, rotas, pagamento e regras num só lugar | `src/AppManager.js:4-141` | Nada testável isoladamente |
| HIGH | Fluxo de checkout (decisão de pagamento, matrícula, auditoria) dentro do handler da rota | `src/AppManager.js:28-78` | Regra presa à camada HTTP |
| HIGH | Estado global mutável (`globalCache`, `totalRevenue`) | `src/utils.js:9-25` | Estado oculto e compartilhado |
| HIGH | Sem transação; usuário é criado antes do pagamento e o `DELETE` deixa órfãos | `src/AppManager.js:50-62,66-72,131-137` | Dados "sujos" |
| HIGH | Relatório financeiro e exclusão de usuário sem autenticação | `src/AppManager.js:80,131` | Dados financeiros expostos |
| MEDIUM | N+1 em callbacks aninhados no relatório | `src/AppManager.js:80-129` | Latência cresce com o volume |
| MEDIUM | Erros ignorados nos callbacks | `src/AppManager.js:57,92,104,106,133-136` | Falhas silenciosas |
| MEDIUM | Callbacks aninhados no lugar de `async/await` (API de estilo obsoleto) | `src/AppManager.js:37-77` | Difícil de ler e propagar erro |
| LOW | Números mágicos e strings mágicas (`"4"`, `'PAID'`, 10000 iterações) | `src/AppManager.js:46`, `src/utils.js:19-22` | Intenção obscura |
| LOW | Nomes crípticos (`u`, `e`, `p`, `cid`, `cc`) e variável sem uso | `src/AppManager.js:29-33`, `src/utils.js:10` | Legibilidade |

### Projeto 3: `task-manager-api` (Flask + SQLAlchemy, em camadas)

| Sev. | Problema | Onde | Por que importa |
|---|---|---|---|
| CRITICAL | Senhas com MD5 e hash devolvido nas respostas (`to_dict`) | `models/user.py:21,29,32`, `routes/user_routes.py:85,209` | Hash exposto e fraco |
| CRITICAL | `SECRET_KEY` e credenciais SMTP hardcoded | `app.py:13`, `services/notification_service.py:9-10` | Vazamento de segredos |
| HIGH | Rotas gordas: validação, regra e serialização dentro das rotas | `routes/task_routes.py:11-299`, `routes/report_routes.py:12-155` | A camada de rotas virou controller + model |
| HIGH | Token falso (`fake-jwt-token-<id>`) e nenhuma rota autorizada (qualquer um vira `admin`) | `routes/user_routes.py:119-122,207-211` | Sem autenticação real |
| HIGH | `debug=True` com `host=0.0.0.0` | `app.py:34` | Console de debug exposto |
| MEDIUM | N+1 (usuário/categoria por tarefa, `len(u.tasks)`, relatório por usuário) | `routes/task_routes.py:41-57`, `routes/user_routes.py:22`, `routes/report_routes.py:55-68,163` | Escala mal |
| MEDIUM | Regra "tarefa atrasada" copiada em 6 lugares (existe `Task.is_overdue` sem uso) | `routes/task_routes.py:30-39,71-80,284-287`, `user_routes.py:171-180`, `report_routes.py:33-43,132-135` | Correção em um lugar esquece os outros |
| MEDIUM | `except:` genérico sem tratamento centralizado | `routes/task_routes.py:62,138,204,236`, `user_routes.py:130,149`, `report_routes.py:186,207,221` | Erros engolidos |
| MEDIUM | APIs deprecated: `datetime.utcnow()` e `Query.get()` | `models/*.py`, `routes/*.py`, `utils/helpers.py:38` | Quebram em upgrades |
| LOW | `print` como log | `routes/task_routes.py:149,153,219,234`, `services/notification_service.py:21,24` | Sem níveis |
| LOW | Números mágicos (3, 200, 1-5, 4, 7) | `routes/task_routes.py:96-114`, `user_routes.py:64`, `report_routes.py:45` | Difícil de manter |
| LOW | Imports e dependências sem uso (`os, sys, json`, `marshmallow`, `requests`) e `process_task_data` morto | `app.py:7`, `routes/*.py`, `utils/helpers.py:57-108`, `requirements.txt` | Ruído |

---

## B) Construção da Skill

### Estrutura

```
.claude/skills/refactor-arch/
├── SKILL.md                      # as 3 fases + princípios (o "prompt" da skill)
└── references/
    ├── project-analysis.md       # heurísticas de linguagem, framework, banco, domínio, arquitetura
    ├── anti-patterns-catalog.md  # 19 anti-patterns (AP-01..AP-19) com sinais de detecção e severidade
    ├── report-template.md        # formato do relatório de auditoria (Fase 2)
    ├── mvc-guidelines.md         # camadas, responsabilidades e regra de dependência do MVC alvo
    └── refactoring-playbook.md   # 18 padrões antes/depois (P-01..P-18)
```

### Decisões de design

- **SKILL.md enxuto, conhecimento nas referências.** O SKILL.md diz *o que fazer em cada fase* e *qual referência ler quando* (carregamento sob demanda). O conhecimento de domínio (heurísticas, catálogo, template, guidelines, playbook) fica em arquivos separados, cobrindo as 5 áreas exigidas.
- **Três fases com portões.** Fase 1 só lê; Fase 2 só escreve o relatório e **pausa** com `Proceed with refactoring (Phase 3)? [y/n]`; a Fase 3 só roda com "y" explícito.
- **Validação sem autoengano.** A Fase 3 registra o contrato de rotas *antes* de editar, sobe a aplicação, chama todos os endpoints e proíbe marcar ✓ sem executar o passo correspondente.
- **Preservar o contrato.** Rotas, status e formato dos payloads não mudam; qualquer mudança inevitável (ex.: parar de devolver senha) entra numa seção "Behavior changes".

### Anti-patterns do catálogo e por quê

19 itens, distribuídos por severidade: CRITICAL (segredos hardcoded, SQL Injection, endpoints admin perigosos, senhas fracas/expostas, God Class), HIGH (lógica na camada errada, estado global/acoplamento, falta de transação, config insegura, auth falsa), MEDIUM (N+1, duplicação, error handling, validação, APIs deprecated), LOW (logging, magic numbers, nomes/imports mortos). Foram escolhidos porque aparecem nos três projetos e porque cada um tem **sinais de detecção acionáveis** (ex.: "`execute`/`.get` dentro de `for`", "cursores aninhados `cursor2`/`cursor3`", "string começando por `pk_live_`") em vez de descrições vagas. O AP-15 traz uma **tabela de APIs deprecated** com o equivalente moderno (Python, SQLAlchemy, Flask, Node, Express, Java, PHP).

### Como garanti que é agnóstica de tecnologia

1. Os sinais de detecção são descritos por **responsabilidade** (rota, controller, acesso a dados, config) e por padrões de texto, não por framework.
2. `project-analysis.md` traz tabelas de detecção para 8+ linguagens e 10+ frameworks, e classifica a arquitetura como monolítica, camadas parciais ou MVC organizado.
3. O playbook mostra cada transformação em **Python e em JavaScript**, e instrui a "traduzir para a stack detectada".
4. `mvc-guidelines.md` define a regra de dependência uma vez e dá layouts de referência para Flask e Express, além de um roteiro para projetos que já têm camadas.
5. A skill é copiável: não referencia nenhum caminho nem nome do projeto 1.

### Desafios e como foram resolvidos

- **Projeto já em camadas (3).** Em vez de recriar tudo, a skill diferencia "monolito" de "camadas parciais" e, no segundo caso, foca em criar controllers, mover lógica das rotas, centralizar erros/config e corrigir fronteiras (ex.: `to_dict` vazando senha).
- **Mudança de contrato vs. segurança.** Remover `senha` das respostas e a rota de SQL arbitrário quebra "comportamento idêntico". Decisão: segurança vence, mas toda mudança é listada.
- **Autenticação inexistente.** Exigir token em rotas que hoje são abertas mudaria o contrato; o playbook (P-14) manda registrar como recomendação quando o projeto não tem auth.
- **Um único driver SQLite no Node.** Transações em uma única conexão se intercalam; a refatoração do projeto 2 serializa transações com uma fila (`Database.transaction`).

---

## C) Resultados

### Resumo dos relatórios de auditoria

O relatório do **projeto 1** é a saída **real** da Fase 2 de `claude -p "/refactor-arch"` (execução não interativa, parou na confirmação). Os relatórios dos projetos 2 e 3 foram produzidos por **análise estática manual seguindo o catálogo da skill**, não pela execução do comando (ver Pendências).

| Projeto | CRITICAL | HIGH | MEDIUM | LOW | Total |
|---|---|---|---|---|---|
| 1 `code-smells-project` | 5 | 5 | 5 | 3 | 18 |
| 2 `ecommerce-api-legacy` | 3 | 4 | 3 | 2 | 12 |
| 3 `task-manager-api` | 2 | 3 | 4 | 3 | 12 |

### Antes / depois da estrutura

**Projeto 1.** Antes: `app.py`, `controllers.py`, `models.py`, `database.py`. Depois:

```
app.py  src/{config,database,models,controllers,views,middlewares}/  src/errors.py
```

**Projeto 2.** Antes: `src/app.js`, `src/AppManager.js`, `src/utils.js`. Depois:

```
src/app.js  src/{config,database,models,services,controllers,views,middlewares}/  src/errors.js
```

**Projeto 3.** Antes: `app.py`, `models/`, `routes/`, `services/`, `utils/`. Depois: o mesmo, mais `config/`, `controllers/`, `middlewares/`, `errors.py`, `routes/category_routes.py`; rotas só roteiam, models serializam sem senha, regras de "atrasada" e validações centralizadas.

### Checklist de validação

| Item | P1 | P2 | P3 |
|---|---|---|---|
| Estrutura de diretórios segue MVC | ✓ | ✓ | ✓ |
| Configuração extraída (sem hardcoded) | ✓ | ✓ | ✓ |
| Models abstraem os dados | ✓ | ✓ | ✓ |
| Views/Routes só roteiam | ✓ | ✓ | ✓ |
| Controllers concentram o fluxo | ✓ | ✓ | ✓ |
| Error handling centralizado | ✓ | ✓ | ✓ |
| Entry point claro | ✓ | ✓ | ✓ |
| Sintaxe dos arquivos verificada (`py_compile` / `node --check`) | ✓ | ✓ | ✓ |
| Aplicação inicia sem erros | pendente | pendente | pendente |
| Endpoints originais respondem corretamente | pendente | pendente | pendente |
| Fases 1-2 executadas pela skill (`/refactor-arch`) | pendente | pendente | pendente |

### Observações sobre o comportamento em stacks diferentes

Ainda não há observações de execução real. O que foi aprendido ao aplicar o playbook à mão: no Python as correções centrais foram parametrizar queries e centralizar erros; no Node o ganho veio de trocar callbacks por `async/await`, uma query com JOIN no relatório e transações serializadas; no projeto já em camadas o trabalho foi mover lógica e remover duplicação, não criar estrutura.

---

## D) Como Executar

**Pré-requisitos:** [Claude Code](https://docs.claude.com/en/docs/claude-code) instalado e autenticado; Python 3.10+ (projetos 1 e 3) e Node.js 18+ (projeto 2).

```bash
# Projeto 1
cd code-smells-project
claude "/refactor-arch"        # (os projetos já estão refatorados; para repetir, use o histórico do git)

# Projeto 2
cd ../ecommerce-api-legacy
claude "/refactor-arch"

# Projeto 3
cd ../task-manager-api
claude "/refactor-arch"
```

Para repetir a skill do zero em um projeto, volte ao commit original (`git log -- <pasta>`; o primeiro commit do fork contém o código legado) ou use o repositório base.

**Subir e validar cada projeto refatorado**

```bash
# 1
cd code-smells-project && pip install -r requirements.txt && python app.py      # http://localhost:5000/health
# 2
cd ecommerce-api-legacy && npm install && npm start                             # exemplos em api.http (porta 3000)
# 3
cd task-manager-api && pip install -r requirements.txt && python seed.py && python app.py   # http://localhost:5000/health
```

Valide chamando os endpoints (README de cada projeto lista as rotas) e comparando com o comportamento original.

**Ordem sugerida:** (1) ler a análise manual; (2) ler a skill; (3) rodar `/refactor-arch` em um projeto; (4) subir e validar; (5) repetir nos outros.

## Pendências

- Executar `claude "/refactor-arch"` de verdade nos projetos 2 e 3 (o projeto 1 já teve a Fase 2 executada de verdade) e substituir os relatórios por saídas reais da Fase 2; a Fase 3 gerada pela skill ainda não foi executada em nenhum.
- Anexar logs/screenshots (boot e endpoints já foram verificados por comparação com o original, ver 'Verificação em execução').
- Autenticação/autorização das rotas administrativas (projetos 2 e 3) foi **recomendada, não implementada**, para não mudar o contrato.

## Verificação em execução

O que foi realmente executado (Python 3.12, Node 24, SQLite):

| Verificação | Resultado |
|---|---|
| Comparação original x refatorado, projeto 1 (38 requisições) | Mesmos status/formato/valores, exceto mudanças deliberadas. Achou e corrigiu 1 regressão (PUT /produtos validava categoria) |
| Comparação original x refatorado, projeto 2 (13 requisições) | Mesmos status/formato; diferem só ordem do relatório, mensagem e cascata do DELETE (deliberadas) |
| Comparação original x refatorado, projeto 3 (47 requisições) | Idênticos (ignorando timestamps, hash de senha e token) |
| `py_compile` / `node --check` | Passam nos 67 arquivos |
| 3 cópias da skill | Idênticas (`diff -r`) |
| `claude -p "/refactor-arch"` no projeto 1 original | Fases 1–2 executadas: 18 findings (5 CRITICAL, 5 HIGH, 5 MEDIUM, 3 LOW), formato do template, pausa em `[y/n]`, nenhum arquivo do projeto alterado |
| Fase 3 gerada pela skill | **Não executada** (a refatoração commitada foi aplicada à parte) |
| Projetos 2 e 3 com a skill | **Não executados** |
