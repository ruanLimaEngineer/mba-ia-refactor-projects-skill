# Guidelines de arquitetura: MVC alvo (Fases 2 e 3)

Este é o padrão-alvo da refatoração. As regras valem para **qualquer linguagem**: troque nomes de pastas conforme a convenção da stack, mas preserve as responsabilidades e o sentido das dependências.

## Camadas e responsabilidades

| Camada | Responsabilidade | NÃO deve |
|---|---|---|
| **Config** (`config/`) | Ler variáveis de ambiente, definir constantes de negócio (listas de status, limites, faixas de desconto), portas, flags. Única camada que lê o ambiente. | Conter lógica; conter segredos literais. |
| **Models** (`models/`) | Representar entidades e acessar dados: consultas parametrizadas, mapeamento linha/documento → objeto/dict, transações. Pode conter regras **do dado** (invariantes simples). | Conhecer HTTP (request/response); formatar respostas; chamar controllers. |
| **Views / Routes** (`views/` ou `routes/`) | Mapear método + caminho para um controller; serializar a resposta (JSON). Só roteamento. | Conter SQL, validação de negócio ou regras. |
| **Controllers** (`controllers/`) | Orquestrar a requisição: ler/validar entrada, chamar models/services, decidir status HTTP, devolver o resultado. Concentram o fluxo. | Montar SQL; instanciar conexões; conter regras complexas de domínio (delegue). |
| **Services** (opcional, `services/`) | Regras de negócio reutilizáveis entre controllers, integrações externas (e-mail, pagamento). Use quando houver regra que não pertence a um único model. | Conhecer HTTP. |
| **Middlewares** (`middlewares/`) | Preocupações transversais: tratamento de erro centralizado, autenticação/autorização, logging de requisição, CORS. | Conter regra de negócio. |
| **Entry point / composition root** (`app.py`, `app.js`, `main.*`) | Montar a aplicação: carregar config, criar conexão/dependências, registrar rotas e middlewares, subir o servidor. Curto. | Conter rotas, SQL ou regras. |

## Regra de dependência

```
Entry point ─▶ Views/Routes ─▶ Controllers ─▶ Services ─▶ Models ─▶ Banco
                    │               │
                    └───────────────┴──▶ Config (todos podem ler)
Middlewares: registrados no entry point; usam apenas exceções do domínio
```

- Dependências apontam **para dentro** (da borda HTTP para os dados). Models nunca importam controllers/views.
- Só a camada de Config lê `process.env`/`os.environ`.
- Só Models (ou repositórios) falam com o banco.
- Controllers não conhecem o driver/ORM; usam a API dos models.
- Exceções de domínio (`NotFound`, `Validation`, `Conflict`) nascem em models/services/controllers e são traduzidas em HTTP **pelo middleware de erro**.

## Layout de referência

### Python (Flask)
```
projeto/
├── app.py                      # entry point: create_app() e run
└── src/ (ou diretamente na raiz)
    ├── config/settings.py
    ├── database/connection.py  # conexão, init, seed
    ├── models/<entidade>_model.py
    ├── controllers/<entidade>_controller.py
    ├── views/routes.py         # Blueprint com todas as rotas
    ├── middlewares/error_handler.py
    └── errors.py               # exceções de domínio
```

### Node.js (Express)
```
projeto/
├── package.json
└── src/
    ├── app.js                  # composition root
    ├── config/settings.js
    ├── database/connection.js
    ├── models/<entidade>Model.js
    ├── services/<servico>Service.js
    ├── controllers/<entidade>Controller.js
    ├── views/routes.js         # (ou routes/) só roteamento
    ├── middlewares/errorHandler.js
    └── errors.js
```

### Projetos já em camadas (ex.: `models/`, `routes/`, `services/`, `utils/`)
Não recrie o que está bom. Faça: (1) criar `controllers/` e mover para lá a lógica que está dentro das rotas; (2) deixar `routes/` só com roteamento; (3) mover regras repetidas para os models/services; (4) criar `config/` e `middlewares/`; (5) corrigir fronteiras (models sem segredos, serialização que não vaza senha).

## Critérios de "MVC organizado" (usados na validação)

- [ ] Existe módulo de config e nada de segredo/porta/limite hardcoded fora dele
- [ ] Models abstraem os dados e usam consultas parametrizadas
- [ ] Views/Routes só roteiam
- [ ] Controllers concentram o fluxo da requisição
- [ ] Error handling centralizado (um único ponto converte exceções em resposta)
- [ ] Entry point curto e claro
- [ ] Nenhum import circular; nenhuma camada importa uma camada "acima" dela
- [ ] A aplicação sobe e todos os endpoints originais respondem como antes

## Convenções

- **Nomes:** arquivos por entidade (`produto_model`, `ProdutoController`); funções com verbo (`listar`, `criar`, `buscarPorId`); sem variáveis de 1 letra fora de laços curtos; sem sombrear builtins (`id`, `type`).
- **Respostas de erro:** formato único. Preserve o formato atual do projeto (ex.: `{"erro": "..."}`) para não quebrar clientes.
- **Constantes:** listas de status/categorias, limites e faixas ficam em `config`.
- **Logs:** use o logger da linguagem, com nível; nunca registre senhas, cartões ou tokens.
- **Transações:** operações multi-passo atômicas, com rollback em falha.
- **Testabilidade:** funções de model e service recebem dependências (conexão, relógio) em vez de buscá-las globalmente quando possível.
