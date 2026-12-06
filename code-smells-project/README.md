# code-smells-project

API de E-commerce em Python/Flask, refatorada para MVC com a skill `refactor-arch` (ver `.claude/skills/refactor-arch/`).

## Como rodar

```bash
pip install -r requirements.txt
python app.py
```

A aplicação sobe em `http://localhost:5000`. O banco SQLite (`loja.db`) é criado automaticamente no primeiro boot, com produtos e usuários de exemplo (senhas guardadas com hash).

Variáveis de ambiente opcionais (ver `.env.example`): `SECRET_KEY`, `DB_PATH`, `HOST`, `PORT`, `FLASK_DEBUG`, `ENABLE_ADMIN_ENDPOINTS`.

## Estrutura (MVC)

```
app.py                         # entry point / composition root (create_app)
src/
├── config/settings.py         # única camada que lê o ambiente + constantes de negócio
├── database/connection.py     # conexão por requisição, schema e seed
├── models/                    # produto_model, usuario_model, pedido_model (SQL parametrizado)
├── controllers/               # fluxo e validação de cada domínio
├── views/routes.py            # só roteamento (Blueprint)
├── middlewares/error_handler.py  # tratamento de erro centralizado
└── errors.py                  # exceções de domínio (AppError, NotFoundError)
```

## Endpoints

`GET /`, `GET /health`, `GET|POST /produtos`, `GET /produtos/busca`, `GET|PUT|DELETE /produtos/<id>`, `GET|POST /usuarios`, `GET /usuarios/<id>`, `POST /login`, `GET|POST /pedidos`, `GET /pedidos/usuario/<id>`, `PUT /pedidos/<id>/status`, `GET /relatorios/vendas`.

## Mudanças de comportamento (por segurança)

- As respostas de usuários não incluem mais o campo `senha`; `/health` não expõe mais chave secreta, caminho do banco nem flag de debug.
- `/admin/query` (execução de SQL arbitrário) foi removida; `/admin/reset-db` só existe com `ENABLE_ADMIN_ENDPOINTS=true`.
- Senhas passam a ser guardadas com hash; bancos antigos com senha em texto puro continuam aceitos no login.
- Corpo com tipos inválidos (ex.: `preco` como texto) agora responde 400 em vez de 500; `PUT /produtos/<id>` continua sem validar categoria nem tamanho do nome, como no original (corrigido após a verificação em execução: a refatoração tinha passado a validar).

## Verificação em execução

Subi a versão **original** (commit `6d1ce62`) e a refatorada lado a lado (portas 5101/5102, bancos separados) e chamei 38 requisições cobrindo todas as rotas, com casos de sucesso, validação e inexistência. Resultado: mesmos status e mesmo formato em todas, e mesmos valores, exceto as mudanças deliberadas acima (`/health` sem segredo, senha fora de `/usuarios`, `/admin/query` removido, `preco` inválido 500→400).
A comparação achou **uma regressão**, já corrigida: o `PUT /produtos/<id>` tinha passado a validar a categoria. `py_compile` passa em todos os arquivos. Não há testes automatizados.