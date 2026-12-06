# Relatório de auditoria - projeto 1

> **Origem: execução real da skill.** Saída da Fase 2 de `claude -p "/refactor-arch"` (modo não interativo, Fases 1 e 2) executado sobre uma cópia do projeto **original** (commit `6d1ce62`) com a skill deste repositório. A execução terminou na pergunta de confirmação `[y/n]` e **não modificou nenhum arquivo do projeto**. A Fase 3 deste projeto foi aplicada à parte, seguindo o playbook (ver README). Linhas referem-se aos arquivos **originais**. Substitui a versão anterior, feita por análise estática.

================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python 3 + Flask 3.1.1 (flask-cors 5.0.1)
Files:   4 analyzed | ~780 lines of code

## Summary
CRITICAL: 5 | HIGH: 5 | MEDIUM: 5 | LOW: 3

## Findings

### [CRITICAL] Credenciais e segredos hardcoded (AP-01)
File: app.py:7, controllers.py:289
Description: `app.config["SECRET_KEY"] = "minha-chave-super-secreta-123"` está escrito no código-fonte, e o mesmo literal é devolvido na resposta JSON de `/health` (`"secret_key": "minha-chave-super-secreta-123"`).
Impact: Qualquer cliente que chame `GET /health` recebe a chave secreta da aplicação; vazamento por repositório e por API, impossível rotacionar sem novo deploy.
Recommendation: Playbook P-01 — mover para variável de ambiente (`SECRET_KEY` via `os.environ`), nunca devolver em resposta HTTP.

### [CRITICAL] SQL Injection via concatenação de string (AP-02)
File: models.py:28, 48-50, 57-61, 68, 92, 109-111, 126-129, 140, 148-151, 155, 157-161, 163-166, 174, 188, 192, 220, 224, 279-281, 289-297; app.py:61-69
Description: Praticamente toda query em `models.py` é montada por concatenação de strings com entrada do usuário (ex.: `"SELECT * FROM produtos WHERE id = " + str(id)` em models.py:28; `"SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'"` em models.py:109-111; filtro de busca em models.py:289-297 concatena `termo`, `categoria`, `preco_min/max` direto na query). Em `app.py:59-78`, o endpoint `/admin/query` recebe uma string SQL completa do corpo da requisição (`dados.get("sql", "")`) e executa com `cursor.execute(query)` sem nenhuma sanitização.
Impact: Leitura, alteração ou destruição arbitrária dos dados; o endpoint `/admin/query` é injeção de SQL trivial e intencional (equivalente a um console SQL exposto publicamente).
Recommendation: Playbook P-02 — reescrever todas as queries com parâmetros (`?`) e tuplas de valores; remover ou eliminar completamente o endpoint que executa SQL arbitrário (ver próximo finding).

### [CRITICAL] Endpoints administrativos perigosos e sem proteção (AP-03)
File: app.py:47-57, app.py:59-78
Description: `POST /admin/reset-db` apaga todas as linhas de `itens_pedido`, `pedidos`, `produtos` e `usuarios` sem nenhuma autenticação. `POST /admin/query` executa qualquer SQL enviado no corpo da requisição, incluindo `DROP TABLE`, sem autenticação nem allowlist.
Impact: Qualquer pessoa na rede pode apagar o banco de produção inteiro ou executar comandos arbitrários no banco — tomada total do sistema.
Recommendation: Playbook P-03 — remover esses endpoints do código de produção; se forem necessários para desenvolvimento, protegê-los por autenticação de admin + flag de ambiente (`ENABLE_ADMIN_TOOLS`), nunca habilitados por padrão.

### [CRITICAL] Senhas em texto puro e expostas pela API (AP-04)
File: database.py:75-79; models.py:72-87, 89-103, 105-120, 122-131; controllers.py:128-134, 136-144
Description: As senhas de seed (`database.py:75-79`, incluindo a conta `admin`) são texto puro. `login_usuario` (models.py:109-111) compara senha em texto puro direto na query SQL. `criar_usuario` (models.py:126-129) grava a senha sem hash. `get_todos_usuarios` (models.py:72-87) e `get_usuario_por_id` (models.py:89-103) incluem o campo `senha` no dict retornado, e os controllers `listar_usuarios` (controllers.py:128-134) e `buscar_usuario` (controllers.py:136-144) devolvem esse dict diretamente via `jsonify` — ou seja, `GET /usuarios` e `GET /usuarios/<id>` devolvem a senha de todo usuário em texto puro.
Impact: Comprometimento total de contas em caso de vazamento de banco ou de log; qualquer cliente da API já consegue ler todas as senhas hoje, sem precisar de vazamento algum.
Recommendation: Playbook P-04 — hash com `werkzeug.security.generate_password_hash`/`check_password_hash` (ou bcrypt/argon2); nunca incluir `senha` nos dicts/serializações devolvidos pela API.

### [CRITICAL] God Module em models.py (AP-05)
File: models.py:1-315
Description: Um único módulo de 314 linhas concentra acesso a dados cru (SQL concatenado) para 4 tabelas de 3 domínios distintos (produtos, usuários, pedidos/itens de pedido) e também regras de negócio — verificação de estoque e cálculo de total em `criar_pedido` (133-169), faixas de desconto em `relatorio_vendas` (256-262) — tudo misturado, sem nenhuma separação por domínio ou camada de serviço.
Impact: Qualquer mudança em uma entidade arrisca romper as outras; impossível testar uma regra isoladamente do SQL; nenhuma reutilização das regras fora deste arquivo.
Recommendation: Playbook P-05 — separar em `models/produto_model.py`, `models/usuario_model.py`, `models/pedido_model.py`, cada um só com acesso a dados parametrizado; mover as regras de negócio (estoque, desconto) para uma camada de serviço ou para dentro do controller correspondente.

### [HIGH] Lógica de negócio na camada errada (AP-06)
File: models.py:133-169; controllers.py:208-210
Description: `models.criar_pedido` (133-169) mistura, na mesma função de acesso a dados, verificação de estoque (144-145), cálculo de total (146), inserções e atualização de estoque — regra de negócio dentro da camada de dados. Em `controllers.py:208-210`, o controller de criação de pedido "envia" e-mail/SMS/push só com `print(...)`, sem nenhuma integração real, dentro do fluxo HTTP.
Impact: Regra de estoque/total não é reaproveitável nem testável sem montar o banco; a "notificação" é uma ilusão de funcionalidade (ver também finding AP-19 abaixo).
Recommendation: Playbook P-06 — mover a validação de estoque/cálculo de total para um service de pedidos; extrair o envio de notificação para uma camada própria (ou removê-lo/documentá-lo como stub, já que não há integração real).

### [HIGH] Estado global mutável e acoplamento forte sem injeção de dependência (AP-07)
File: database.py:4, 7-11
Description: `db_connection = None` é uma variável global de módulo, mutada via `global db_connection` dentro de `get_db()`. Toda a aplicação depende dessa única conexão compartilhada obtida por import, nunca injetada.
Impact: Testes não conseguem isolar o estado do banco entre execuções; comportamento sob concorrência depende inteiramente de `check_same_thread=False`, sem controle explícito.
Recommendation: Playbook P-07 — encapsular a conexão numa factory/contexto por requisição (ex.: `app.config`/`flask.g`) em vez de global de módulo.

### [HIGH] Falta de transação e atomicidade (check-then-act) (AP-08)
File: models.py:133-169
Description: `criar_pedido` lê o estoque (140-144), decide se há saldo suficiente, e só bem mais tarde atualiza o estoque (163-166) — sem transação explícita nem lock entre a leitura e a escrita. O `commit()` só ocorre uma vez no fim (168), depois de inserir o pedido e todos os itens em sequência.
Impact: Duas requisições concorrentes podem passar a verificação de estoque para a mesma última unidade e ambas decrementarem o estoque, gerando overselling; uma falha no meio do loop deixa o pedido inserido sem todos os itens, sem rollback.
Recommendation: Playbook P-08 — envolver a operação completa numa transação com `BEGIN`/`COMMIT`/`ROLLBACK` explícitos (ou `with db:`), e tratar a leitura+decremento de estoque de forma atômica (ex.: `UPDATE ... WHERE estoque >= ?` checando linhas afetadas).

### [HIGH] Configuração insegura de execução (AP-09)
File: app.py:8, 9, 88; controllers.py:264-290
Description: `app.config["DEBUG"] = True` e `app.run(host="0.0.0.0", port=5000, debug=True)` deixam o debugger interativo do Werkzeug exposto publicamente. `CORS(app)` (app.py:9) libera todas as origens sem necessidade declarada. `health_check` (controllers.py:264-292) devolve, além da secret key (já citada no AP-01), `"debug": True`, `"ambiente": "producao"` e `"db_path": "loja.db"` — detalhes internos de infraestrutura.
Impact: Com debug ligado em produção, um erro não tratado abre o console de debug do Werkzeug, permitindo execução remota de código; CORS aberto facilita exploração a partir de qualquer site; o health check vaza topologia interna.
Recommendation: Playbooks P-01/P-09 — ler `DEBUG`/`CORS_ORIGINS` de variáveis de ambiente com padrão seguro (`False` / lista restrita); reduzir o `/health` a status + contagens, sem segredos nem flags internas.

### [HIGH] Autenticação/autorização ausente (AP-14)
File: app.py:47, 59; controllers.py:167-186, 229-262
Description: Não existe, em todo o projeto, qualquer verificação de identidade ou papel. `login` (controllers.py:167-186) apenas confirma email/senha e devolve o usuário — nenhum token/sessão é emitido. Como consequência, não há mecanismo possível para proteger `/admin/reset-db`, `/admin/query` (app.py:47,59), `/pedidos` (listagem completa de todos os pedidos de todos os usuários, controllers.py:229-235) ou `/relatorios/vendas` (dados financeiros, controllers.py:257-262) — qualquer cliente acessa tudo.
Impact: Dados administrativos e financeiros de todos os usuários ficam acessíveis a qualquer chamador não autenticado.
Recommendation: Playbook P-14 — este projeto não possui sistema de autenticação; proponho introduzir emissão de token (ex.: JWT assinado com a secret key vinda de ambiente) no login e middleware de autorização para rotas administrativas/financeiras. **Não implementado na Fase 3** por mudar o contrato (chamadores atuais não enviam token); fica registrado como recomendação para decisão do time do produto.

### [MEDIUM] Queries N+1 em listagens e criação de pedidos (AP-10)
File: models.py:139-146, 171-201, 203-233
Description: `criar_pedido` executa um `SELECT` por item dentro do loop (140, depois 155 de novo). `get_pedidos_usuario` (171-201) e `get_todos_pedidos` (203-233) abrem um cursor por pedido para buscar itens (188/220) e, dentro desse loop, mais um cursor por item para buscar o nome do produto (192/224) — 1 + N + M consultas.
Impact: Latência cresce linearmente com o número de pedidos/itens; em produção com muitos pedidos, listagens ficam lentas.
Recommendation: Playbook P-10 — substituir por `JOIN` entre `pedidos`, `itens_pedido` e `produtos` (ou `SELECT ... WHERE produto_id IN (...)`) para montar o resultado em poucas consultas.

### [MEDIUM] Duplicação de código (AP-11)
File: controllers.py:28-50, 64-90; models.py:9-21, 31-40, 302-313; models.py:171-201, 203-233
Description: A validação de `nome`/`preco`/`estoque`/`categoria` em `criar_produto` (28-50) é quase idêntica à de `atualizar_produto` (64-90). O mapeamento linha→dict de produto (8 campos) se repete em `get_todos_produtos` (9-21), `get_produto_por_id` (31-40) e `buscar_produtos` (302-313). `get_pedidos_usuario` (171-201) e `get_todos_pedidos` (203-233) têm a mesma lógica de montagem de pedido+itens, diferindo só no filtro.
Impact: Uma correção (ex.: novo campo de produto, nova regra de validação) precisa ser replicada em vários lugares e é fácil esquecer um deles.
Recommendation: Playbook P-11 — extrair um `_produto_to_dict(row)` e um `_validar_produto(dados)` reutilizáveis; extrair um `_montar_pedido(row, cursor)` comum para as duas listagens de pedidos.

### [MEDIUM] Error handling repetido e vazamento de detalhes internos (AP-12)
File: controllers.py:5-12, 14-22, 24-62, 64-96, 98-109, 111-126, 128-134, 136-144, 146-165, 167-186, 188-220, 222-227, 229-235, 237-255, 257-262, 264-292
Description: Todas as 16 funções de `controllers.py` repetem o mesmo padrão `try: ... except Exception as e: return jsonify({"erro": str(e)}), 500`, sem nenhum handler central. `str(e)` devolve a mensagem crua da exceção (que pode incluir fragmentos de SQL ou de stack) direto na resposta ao cliente.
Impact: Qualquer mudança na forma de reportar erro precisa ser replicada 16 vezes; mensagens de exceção internas (inclusive de banco) chegam ao cliente final.
Recommendation: Playbook P-12 — criar exceções de domínio (`NotFound`, `ValidationError`) e um `@app.errorhandler` central que as traduz para o formato `{"erro": "..."}` já usado, preservando o contrato.

### [MEDIUM] Validação de entrada incompleta (AP-13)
File: controllers.py:37-46, 118-121, 146-158, 237-245
Description: `criar_produto`/`atualizar_produto` comparam `preco < 0` e `estoque < 0` (43-46, 87-90) sem checar antes que sejam números — um valor string no JSON gera `TypeError` não tratado como 400, mas capturado genericamente como 500. `buscar_produtos` (118-121) converte `preco_min`/`preco_max` com `float(...)` sem `try/except` — um valor inválido também cai em 500. `criar_usuario` (146-158) não valida formato de e-mail nem tamanho mínimo de senha. `atualizar_status_pedido` (237-245) atualiza o status sem antes checar se o `pedido_id` existe, respondendo sucesso mesmo para pedido inexistente.
Impact: Entradas inválidas geram 500 (erro de servidor) em vez de 400 (erro do cliente); updates "bem-sucedidos" em recursos que não existem.
Recommendation: Playbook P-13 — validar tipo/faixa antes de operar (ex.: `isinstance(preco, (int, float))`), envolver conversões de query string em validação explícita, checar existência do pedido antes de atualizar status.

### [MEDIUM] Efeito colateral incompleto: estoque não é devolvido no cancelamento (AP-19)
File: controllers.py:249-250; models.py:275-283
Description: Ao cancelar um pedido, o controller imprime `"NOTIFICAÇÃO: Pedido {id} cancelado. Devolver estoque."` (controllers.py:250), mas `models.atualizar_status_pedido` (275-283) só executa um `UPDATE pedidos SET status = ...` — o estoque dos produtos do pedido nunca é incrementado de volta.
Impact: Estoque fica permanentemente "perdido" após qualquer cancelamento, apesar da mensagem indicar que a devolução ocorre — comportamento real diverge do que o log promete.
Recommendation: Ver Playbook P-08 — ao mudar status para `cancelado`, somar de volta `quantidade` de cada item de `itens_pedido` ao `estoque` do respectivo produto, na mesma transação.

### [LOW] `print` como logging (AP-16)
File: controllers.py:8, 11, 57, 61, 106, 161, 179, 182, 208-210, 219, 248, 250; app.py:56, 83-86
Description: Toda a aplicação usa `print(...)` para registrar eventos (produtos listados, erros, login, pedidos, reset do banco), sem níveis, formato ou destino configurável.
Impact: Impossível filtrar por severidade ou redirecionar para um coletor de logs; em produção, mistura-se com a saída padrão do servidor.
Recommendation: Playbook P-16 — substituir por `logging` da stdlib com níveis (`info`, `warning`, `error`) e formato consistente.

### [LOW] Magic numbers e strings mágicas (AP-17)
File: controllers.py:52, 242; models.py:257-262; app.py:88; database.py:5
Description: Lista de categorias válidas hardcoded (controllers.py:52), lista de status de pedido hardcoded (controllers.py:242), faixas/percentuais de desconto hardcoded (models.py:257-262: 10000/0.1, 5000/0.05, 1000/0.02), porta fixa (app.py:88: `5000`) e caminho do banco fixo (database.py:5: `"loja.db"`).
Impact: Mudar uma regra de negócio (nova categoria, novo status, nova faixa de desconto) ou de ambiente exige editar código-fonte em vários pontos.
Recommendation: Playbook P-17 — mover essas listas/faixas/constantes para um módulo de configuração único, lido no boot.

### [LOW] Imports sem uso e nomes que sombreiam builtins (AP-18)
File: database.py:2; models.py:2; controllers.py:14, 64, 98; models.py:24, 43, 54, 65, 89
Description: `database.py:2` importa `os` sem usar. `models.py:2` importa `sqlite3` sem usar (a conexão já vem pronta de `database.get_db()`). O parâmetro `id` sombreia o builtin `id()` em várias funções (`controllers.py:14,64,98`; `models.py:24,43,54,65,89`).
Impact: Ruído de leitura; risco pequeno de confusão caso o builtin `id()` seja necessário dentro dessas funções no futuro.
Recommendation: Playbook P-18 — remover os imports não usados; renomear o parâmetro para `produto_id`/`usuario_id` conforme o contexto.

## Deprecated APIs
Nenhuma encontrada. (Flask 3.1.1 e sqlite3 da stdlib; não foram identificados usos de APIs marcadas como obsoletas pelo framework ou pela linguagem nos arquivos analisados.)

================================
Total: 18 findings
================================
Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
