# ecommerce-api-legacy

LMS API (com fluxo de checkout) em Node.js/Express, refatorada para MVC com a skill `refactor-arch` (ver `.claude/skills/refactor-arch/`).

## Como rodar

```bash
npm install
npm start
```

A aplicação sobe em `http://localhost:3000`. O banco SQLite é em memória (ou `DATABASE_FILE`) e carrega as seeds no boot. Variáveis opcionais: ver `.env.example`.

Exemplos de requisições em `api.http`.

## Estrutura (MVC)

```
src/
├── app.js                     # entry point / composition root
├── config/settings.js         # única camada que lê o ambiente
├── database/connection.js     # Database (promises + transações) e seed
├── models/                    # user, course, enrollment, payment, auditLog, report
├── services/                  # passwordService (scrypt), paymentGateway, logger
├── controllers/               # checkout, report, user
├── views/routes.js            # só roteamento
├── middlewares/errorHandler.js
└── errors.js                  # HttpError
```

## Endpoints

- `POST /api/checkout`
- `GET /api/admin/financial-report`
- `DELETE /api/users/:id`

## Mudanças de comportamento

- Pagamento recusado não cria mais o usuário antes de falhar (a cobrança acontece antes das gravações, e o restante roda em uma transação).
- `DELETE /api/users/:id` remove também matrículas e pagamentos do usuário; a mensagem de resposta mudou.
- Senhas passam a ser guardadas com scrypt + salt; o número do cartão não é mais logado por completo.
- O relatório financeiro devolve os cursos em ordem de `id` (antes a ordem dependia da ordem de callbacks).
- Chaves e senhas deixaram de ficar no código e vêm de variáveis de ambiente.

## Verificação em execução

Subi a versão **original** (commit `6d1ce62`, porta 3101) e a refatorada (porta 3102) e chamei 13 requisições: checkout aprovado, recusado, sem senha, e-mail repetido, curso inexistente, corpo vazio ou incompleto, relatório, `DELETE` de usuário existente e inexistente e rota inexistente. Mesmos status e formato em todas. As diferenças de valores são só as deliberadas acima: ordem do relatório (no original dependia dos callbacks), a mensagem do `DELETE` e a remoção em cascata (o original deixava o aluno "Unknown" no relatório). `node --check` passa em todos os arquivos. Não há testes automatizados.