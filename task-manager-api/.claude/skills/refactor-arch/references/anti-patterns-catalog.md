# Catálogo de anti-patterns (Fase 2)

Cada entrada tem: **ID**, **severidade**, **o que é**, **sinais de detecção acionáveis** (o que buscar no código), **impacto** e **correção** (ponteiro para o playbook). Os sinais são exemplos de texto/estrutura: adapte à sintaxe da stack.

## Escala de severidade

| Nível | Critério |
|---|---|
| **CRITICAL** | Falha grave de segurança ou de arquitetura: expõe dados sensíveis, permite execução/injeção de código, ou viola por completo a separação de responsabilidades (God Class com banco + regras + rotas). |
| **HIGH** | Forte violação de MVC/SOLID que dificulta manutenção e testes: regra de negócio em controller/model errado, acoplamento forte sem injeção de dependência, estado global mutável, falta de transação. |
| **MEDIUM** | Padronização, duplicação, performance moderada: N+1, validação ausente/duplicada, error handling repetido, middleware mal usado. |
| **LOW** | Legibilidade: nomes ruins, magic numbers, `print` no lugar de logger, imports sem uso. |

---

## AP-01 Credenciais e segredos hardcoded: CRITICAL
- **O que é:** chave secreta, senha de banco/e-mail, token de gateway ou chave de API escritos no código-fonte.
- **Sinais:** atribuições a nomes como `SECRET_KEY`, `password`, `pass`, `senha`, `token`, `apiKey`, `paymentGatewayKey`, `*_KEY` com string literal; strings começando por `pk_live_`, `sk_`, `AKIA`; credenciais de SMTP em construtor; retorno desses valores em respostas HTTP (ex.: endpoint de health que devolve a chave).
- **Impacto:** vazamento por repositório/logs; impossível rotacionar sem deploy.
- **Correção:** Playbook P-01 (config via ambiente).

## AP-02 SQL Injection / execução de consulta montada por texto: CRITICAL
- **O que é:** query SQL construída por concatenação ou interpolação de entrada do usuário.
- **Sinais:** `"SELECT ... " + variavel`, `f"... {x}"` dentro de `execute`, `` `...${x}...` `` em query, `.format(` em SQL, `LIKE '%" + termo + "%'`; ORMs com `text()`/`raw()` interpolados.
- **Impacto:** leitura/alteração/destruição arbitrária de dados.
- **Correção:** Playbook P-02 (queries parametrizadas).

## AP-03 Endpoints administrativos perigosos e sem proteção: CRITICAL
- **O que é:** rotas que executam SQL arbitrário, resetam o banco ou expõem operações destrutivas sem autenticação.
- **Sinais:** rotas `/admin/...`, `/reset`, `/query`, `/debug` que chamam `execute(request...)`, `DELETE FROM` em massa, `eval`/`exec` de entrada do usuário; ausência de middleware de autorização na rota.
- **Impacto:** tomada total do sistema.
- **Correção:** Playbook P-03 (remover ou proteger por flag + autenticação).

## AP-04 Senhas em texto puro ou hash fraco: CRITICAL
- **O que é:** senhas armazenadas ou comparadas sem hash adequado, ou devolvidas nas respostas.
- **Sinais:** colunas `senha`/`password` preenchidas com literais; comparação `senha = '...'` em SQL; `md5`, `sha1`, `base64` usados como "criptografia"; funções caseiras `badCrypto`; `to_dict` que inclui `password`; resposta de listagem de usuários contendo a senha.
- **Impacto:** comprometimento de contas em vazamento; exposição pela API.
- **Correção:** Playbook P-04 (hash com salt/KDF, nunca serializar).

## AP-05 God Class / God Module: CRITICAL
- **O que é:** um arquivo/classe concentra rotas, regras de negócio, acesso a dados e configuração de vários domínios.
- **Sinais:** arquivo com mais de ~250 linhas misturando `route`/`app.get` + SQL + validação; classe que recebe o `app` e registra rotas dentro de si (`setupRoutes(app)`) e também abre o banco; funções de acesso a dados que também formatam resposta HTTP; um único módulo de "models" com 3+ domínios.
- **Impacto:** impossível testar isoladamente; toda mudança afeta tudo.
- **Correção:** Playbook P-05 (separar em camadas por domínio).

## AP-06 Lógica de negócio na camada errada: HIGH
- **O que é:** regras (preço, desconto, estoque, status, notificações) dentro de controller/rota ou de função de acesso a dados.
- **Sinais:** cálculo de total/desconto dentro de função que também faz `INSERT`; `if status == ...` com efeitos colaterais dentro da rota; rotas com mais de ~40 linhas; `print("ENVIANDO EMAIL...")` no controller; loops de negócio dentro de handlers.
- **Impacto:** regra duplicada, difícil de testar e reutilizar.
- **Correção:** Playbook P-06 (mover para service/model de domínio).

## AP-07 Estado global mutável e acoplamento forte sem injeção de dependência: HIGH
- **O que é:** conexão de banco, cache ou contadores em variáveis globais de módulo; classes que instanciam suas dependências internamente.
- **Sinais:** `global x`, `let cache = {}` exportado e mutado por outros módulos, `db_connection = None` no topo, `new Database()` dentro do construtor de serviço, módulo exportando objeto mutável (`globalCache`, `totalRevenue`).
- **Impacto:** testes interferem entre si; concorrência não segura.
- **Correção:** Playbook P-07 (injeção de dependência/factory/escopo por requisição).

## AP-08 Falta de transação e atomicidade (check-then-act): HIGH
- **O que é:** operações multi-passo que precisam ser atômicas (pedido + itens + estoque; usuário + matrícula + pagamento) executadas sem transação ou com leitura e escrita separadas.
- **Sinais:** várias escritas em sequência sem `BEGIN`/`commit` único nem `rollback`; leitura de estoque seguida de `UPDATE` sem trava; deleção sem remover dependentes (órfãos).
- **Impacto:** dados inconsistentes e condições de corrida.
- **Correção:** Playbook P-08.

## AP-09 Configuração insegura de execução (debug em produção, host aberto): HIGH
- **O que é:** modo debug ligado fixo, CORS aberto a tudo sem necessidade, exposição de detalhes internos.
- **Sinais:** `debug=True`, `DEBUG = True`, `app.run(host="0.0.0.0", debug=True)`, resposta 500 devolvendo `str(e)`/stack trace, health check que revela caminhos, flags ou chaves.
- **Impacto:** execução remota via console de debug, vazamento de informações.
- **Correção:** Playbook P-01 e P-09.

## AP-10 Queries N+1 e loops com acesso a dados: MEDIUM
- **O que é:** uma consulta por item de uma lista dentro de laço.
- **Sinais:** `execute`/`.get`/`.query.get`/`findById` dentro de `for`/`forEach`/`.map`; cursores aninhados (`cursor2`, `cursor3`); callbacks aninhados de banco dentro de `forEach`; acesso a relacionamento lazy em loop (`len(u.tasks)` por usuário).
- **Impacto:** latência cresce com o volume (1 + N queries).
- **Correção:** Playbook P-10 (JOIN, `IN`, eager loading).

## AP-11 Duplicação de código (DRY): MEDIUM
- **O que é:** mesmo bloco repetido em vários pontos.
- **Sinais:** conversão linha→dict repetida campo a campo; mesma condição "vencida" (`due_date < now and status not in (...)`) em 4+ lugares; validação de produto/tarefa repetida entre criar e atualizar; mesmo bloco `try/except` em todo handler.
- **Impacto:** correção em um lugar e esquecimento em outros.
- **Correção:** Playbook P-11 (extrair função/serializer/validator).

## AP-12 Error handling ausente ou repetido (sem tratamento centralizado): MEDIUM
- **O que é:** cada handler faz seu `try/except`, `except:` genérico, respostas de erro inconsistentes, mensagens internas vazando.
- **Sinais:** `except:` sem tipo; `except Exception as e: return ... str(e)`; `res.status(500).send("Erro DB")` repetido; ignorar `err` em callback (`(err) => { res.send("ok") }`); ausência de middleware/handler global.
- **Impacto:** respostas inconsistentes, erros engolidos, vazamento de detalhes.
- **Correção:** Playbook P-12 (exceções de domínio + handler global).

## AP-13 Validação de entrada ausente ou incompleta: MEDIUM
- **O que é:** dados da requisição usados sem checar presença, tipo, faixa ou formato.
- **Sinais:** `data['priority'] < 1` sem checar tipo; `int(request.args[...])` sem tratar erro; corpo JSON `None` acessado direto; `request.get_json()` sem verificar; regex de e-mail fraca; confiança em `body.x` sem validar.
- **Impacto:** 500 em vez de 400, dados inválidos persistidos.
- **Correção:** Playbook P-13 (validadores centralizados).

## AP-14 Autenticação/autorização falsa ou ausente: HIGH
- **O que é:** token fake, rotas sensíveis sem checagem de identidade/papel.
- **Sinais:** `'fake-jwt-token-' + id`; rotas de relatório financeiro/administração sem middleware; papel do usuário não verificado.
- **Impacto:** qualquer cliente acessa dados administrativos.
- **Correção:** Playbook P-14 (token assinado + middleware). Se o projeto não possui sistema de autenticação, registre o finding e **proponha**; só implemente se couber sem mudar o contrato.

## AP-15 APIs deprecated / obsoletas: MEDIUM (LOW se apenas aviso)
- **O que é:** uso de APIs marcadas como obsoletas pelo framework, biblioteca ou linguagem.
- **Sinais e equivalentes modernos:**
  | Obsoleto | Moderno |
  |---|---|
  | Python: `datetime.utcnow()` / `utcfromtimestamp()` (3.12+) | `datetime.now(timezone.utc)` |
  | SQLAlchemy: `Model.query.get(id)` (2.0) | `db.session.get(Model, id)` |
  | SQLAlchemy: `Query.all()` legado em novos códigos | `db.session.execute(select(...)).scalars()` |
  | Flask: `@app.before_first_request` (removido 2.3) | inicialização no factory / `with app.app_context()` |
  | Flask: `flask.json.JSONEncoder` | `app.json` provider |
  | Python: `hashlib.md5` para senha | `werkzeug.security`/`bcrypt`/`argon2` |
  | Node: `new Buffer(x)` | `Buffer.from(x)` |
  | Node: `url.parse()` | `new URL()` |
  | Node: `crypto.createCipher` | `crypto.createCipheriv` |
  | Express: `bodyParser` (pacote separado) | `express.json()` |
  | Express: `res.send(status)` com número | `res.sendStatus()` / `res.status().send()` |
  | Node: callbacks aninhados de banco | `async/await` com Promises |
  | Java: `new Date()` / `Calendar` | `java.time` |
  | PHP: `mysql_*` | PDO/MySQLi |
  Pesquise também avisos de deprecação ao subir a aplicação (`DeprecationWarning`).
- **Impacto:** quebra em upgrade, avisos, riscos conhecidos.
- **Correção:** Playbook P-15.

## AP-16 `print`/`console.log` como logging e dados sensíveis em log: LOW (MEDIUM se loga segredo)
- **Sinais:** `print(`, `console.log(` em controllers/models; log de cartão, senha, token, query inteira.
- **Impacto:** sem níveis nem formato; vazamento de dados.
- **Correção:** Playbook P-16 (logger estruturado, mascarar dados).

## AP-17 Magic numbers e strings mágicas: LOW
- **Sinais:** limites (`> 10000`, `0.1`), listas de status/categorias inline, tamanhos (`< 3`, `> 200`), nomes de papéis repetidos como literais, portas fixas.
- **Correção:** Playbook P-17 (constantes nomeadas na configuração).

## AP-18 Nomenclatura ruim, imports e código mortos: LOW
- **Sinais:** variáveis de 1-2 letras (`u`, `e`, `p`, `cc`, `cid`) fora de laços; `id` sombreando builtin; imports não usados (`import os, sys, json`); funções/variáveis nunca referenciadas (`totalRevenue`); dependências declaradas e não usadas; mistura de idiomas nos nomes.
- **Correção:** Playbook P-18.

## AP-19 Efeito colateral incompleto ou comentário/doc que mente: LOW a MEDIUM
- **Sinais:** mensagem diz "devolver estoque" mas só imprime; remoção que deixa registros órfãos mas responde sucesso; README descreve comportamento inexistente.
- **Correção:** implementar o efeito ou documentar; ver P-08.

---

## Como aplicar o catálogo

1. Percorra os AP-01 a AP-19 em ordem; para cada um, busque os sinais em **todos** os arquivos-fonte.
2. Um mesmo trecho pode gerar findings distintos (ex.: SQL concatenada é AP-02; se estiver no mesmo arquivo que as rotas, também AP-05).
3. Agrupe ocorrências do mesmo anti-pattern em **um finding** com todas as localizações, mas separe quando a severidade ou a correção diferem.
4. Para projetos já em camadas, preste atenção especial a AP-06, AP-10, AP-11, AP-12, AP-13, AP-15 e AP-04 (segredos e hashing costumam sobreviver à organização em pastas).
5. Não relate o que não existe: se uma categoria não ocorre, ignore-a (e diga "não aplicável" apenas para APIs deprecated).
