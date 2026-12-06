# Análise de projeto: heurísticas de detecção (Fase 1)

Objetivo: descobrir **o que o projeto é** sem depender de convenções de uma única stack. Use sempre mais de um sinal antes de concluir.

## 1. Linguagem

| Sinal | Linguagem |
|---|---|
| `requirements.txt`, `pyproject.toml`, `Pipfile`, `setup.py`, arquivos `*.py` | Python |
| `package.json`, `*.js`, `*.mjs`, `*.cjs` | JavaScript/Node.js (`tsconfig.json` ou `*.ts` => TypeScript) |
| `pom.xml`, `build.gradle`, `*.java` | Java |
| `*.csproj`, `*.sln`, `*.cs` | C# / .NET |
| `go.mod`, `*.go` | Go |
| `composer.json`, `*.php` | PHP |
| `Gemfile`, `*.rb` | Ruby |
| `Cargo.toml`, `*.rs` | Rust |

Quando houver várias linguagens, a do **backend** (onde estão as rotas) é a principal; registre as demais como secundárias. Para a versão, leia o manifesto (`engines`, `python_requires`, `<java.version>`) ou o runtime instalado.

## 2. Framework web

Procure no manifesto de dependências **e** confirme nos imports/uso:

| Framework | Manifesto | Sinais no código |
|---|---|---|
| Flask | `flask` | `Flask(__name__)`, `@app.route`, `Blueprint`, `add_url_rule` |
| FastAPI | `fastapi` | `FastAPI()`, `@app.get`, `APIRouter` |
| Django | `django` | `settings.py`, `urls.py`, `views.py`, `models.Model` |
| Express | `express` | `express()`, `app.get/post`, `Router()` |
| NestJS | `@nestjs/core` | `@Controller`, `@Injectable`, `@Module` |
| Fastify / Koa | `fastify` / `koa` | `fastify()`, `new Koa()` |
| Spring Boot | `spring-boot-starter-web` | `@RestController`, `@SpringBootApplication` |
| ASP.NET | `Microsoft.AspNetCore` | `[ApiController]`, `MapGet` |
| Gin / Echo | `gin-gonic/gin`, `labstack/echo` | `gin.Default()`, `e := echo.New()` |
| Laravel | `laravel/framework` | `routes/web.php`, `Route::get` |
| Rails | `rails` | `config/routes.rb`, `ApplicationController` |

Registre a **versão** exata do manifesto (ex.: `flask==3.1.1` => Flask 3.1.1; `^4.18.2` => Express 4.x).

## 3. Banco de dados

1. Drivers/ORMs no manifesto: `sqlite3`, `psycopg2`, `mysql`, `pg`, `mongoose`, `sqlalchemy`, `flask_sqlalchemy`, `prisma`, `typeorm`, `sequelize`, `gorm`, `hibernate`.
2. Strings de conexão: `sqlite:///`, `postgres://`, `:memory:`, `mongodb://`, `*.db`.
3. **Tabelas/entidades**: procure `CREATE TABLE`, classes que herdam de `Model`/`db.Model`, `@Entity`, `schema.prisma`, migrations. Liste os nomes.
4. Estilo de acesso: SQL cru, query builder ou ORM. Isso muda os sinais de detecção do catálogo (SQL Injection só vale para SQL montado por texto).

## 4. Domínio da aplicação

Deduza pelo vocabulário: nomes de tabelas, rotas, variáveis (`produtos`, `pedidos` => e-commerce; `courses`, `enrollments` => LMS/cursos; `tasks`, `categories` => gerenciador de tarefas). Descreva em uma linha, citando as entidades principais.

## 5. Ponto de entrada e execução

1. Arquivo chamado por `main`/`scripts.start` (`package.json`), `if __name__ == "__main__"`, `Procfile`, `Dockerfile CMD`, README.
2. Anote o comando para subir e a porta. Procure variáveis de ambiente exigidas (`.env.example`).
3. Se o projeto exige passo prévio (ex.: `seed`, migrations), anote.

## 6. Mapeamento da arquitetura atual

Classifique cada arquivo-fonte por **responsabilidade** (pode ter mais de uma, o que já é sinal de problema):

- **Rota/View**: define caminhos HTTP e serializa respostas.
- **Controller**: orquestra o fluxo de uma requisição (validação, chamada de dados, escolha da resposta).
- **Model/Repositório**: acesso a dados e consultas.
- **Serviço/Domínio**: regras de negócio.
- **Configuração**: segredos, portas, flags.
- **Infra**: conexão com banco, e-mail, cache, logger.
- **Utilitário**.

Depois classifique a arquitetura:

| Classificação | Critério |
|---|---|
| Monolítica sem camadas | poucos arquivos, rotas+SQL+regras misturadas, sem pastas por responsabilidade |
| Camadas parciais | existem pastas (`models/`, `routes/`, `services/`) mas há vazamento: regra de negócio em rotas, queries em controllers, configuração espalhada |
| MVC organizado | camadas respeitadas, dependências apontam em uma direção |

Descreva em uma frase **por que** (ex.: "tudo em 4 arquivos; models.py mistura SQL, regras e formatação").

## 7. Métricas básicas

- Número de arquivos-fonte analisados (somente código do projeto).
- Linhas de código aproximadas (`wc -l`).
- Número de rotas/endpoints (conte registros de rota).

## 8. Checklist de saída da Fase 1

- [ ] Linguagem e framework com versão
- [ ] Banco e lista de tabelas/entidades
- [ ] Domínio em uma linha
- [ ] Arquitetura atual descrita e justificada
- [ ] Contagem de arquivos e linhas condiz com a realidade
- [ ] Ponto de entrada e comando de execução
