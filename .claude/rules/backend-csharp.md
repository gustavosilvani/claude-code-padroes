---
paths:
  - "**/*.cs"
  - "**/*.csproj"
---

Checklist do backend. Cada item aponta para o detalhe normativo em
`.claude/docs/padroes-backend/` — abra o arquivo quando o item se aplicar à mudança.

### Every handler MUST have a test (xUnit + Moq)

- `HandlerTemTesteConformityTests` cobra **existência** de teste por handler (teto por módulo que
  só encolhe); o teste mora no projeto de teste do módulo dono ou no projeto de testes da camada
  de aplicação.
- `Handle_[Cenario]_[Resultado]` no idioma do projeto, caminho feliz **e** de falha, factory
  `CriarHandler(mocks...)`, **95% de branch** no mínimo → `06b-testes.md`.

### CQRS: ICommand/IQuery — never IRequest

`ICommand<T>`/`ICommand` para escrita, `IQuery<T>` para leitura. `IRequest<T>` pula o
`SaveChangesAsync` do `UnitOfWorkBehavior` em silêncio. Handler é fino: valida → repositório →
resposta → `01-cqrs.md`.

### Security: never hardcode secrets

- **`appsettings.json` base nunca carrega segredo com valor** — nem "de dev"; o base fica `""`
  (é assim que chave de criptografia vaza). Conveniência só em `appsettings.Development.json`/User Secrets.
- Default público entra em `SegredosPublicos` (recusado no startup), comparação de segredo por
  `ComparacaoDeSegredo.SaoIguais` → `08-seguranca.md`.

### Backend DI registration

Registre serviço/handler/`DelegatingHandler` na mesma PR que o cria (falta compila e quebra em
runtime). Módulo: no `AddModulo<X>` da composição do módulo, nunca no `Program.cs`; módulo
novo = uma linha em `ModulosDoHost.Todos` → `03-di.md`. HttpClient: retry/SSRF só pelo
`IntegracaoDescriptor` → `07-integracoes.md`.

### CORS: check after adding/updating microservices

API exposta ao browser precisa de CORS (`AllowCredentials()` + `WithOrigins(...)`). Ao criar API ou
mudar auth, confira o preflight `OPTIONS`.

### Canais de erro e o `Result` que declara o motivo

- Tenant alheio → `NaoEncontradoFail` opaco (404), nunca 403 nem exceção. Permissão/módulo →
  `ForbiddenException` (403) em short-circuit. Negócio → `Result` com motivo do enum fechado
  `ResultadoStatus`; não existe `ForbiddenFail`.
- `Result.Fail(string)` é `RegraDeNegocio` (422); "não existe" é `NaoEncontradoFail`.
  `FalhaComunicacao` (503) **persiste** a transação — nunca na fase de preparação;
  `FuncionalidadeIndisponivel` (503) não persiste. Sinal vem do desfecho tipado, nunca de
  `result.Message`.
- Detalhe, os motivos e os guardas → `retorno-de-handlers.md`.

### Acumular erros de regra de negócio independentes — não parar no primeiro

2+ checagens independentes → acumule `ErroValidacao(codigo, campo, mensagem)` e devolva
`Result<T>.FalhaValidacao(erros, mensagem)` uma vez; pré-requisito e 403 seguem short-circuit.
Teste `Handle_ComMultiplosErrosDeNegocio_DeveRetornarTodosOsErros`. Nunca `CascadeMode.Stop` →
`retorno-de-handlers.md`.

### Controllers: traduza `Result` com `ToActionResult()`; request-DTOs em `Contracts/`

O controller **nunca escolhe status**: `result.ToActionResult()` (sucesso não-padrão por lambda);
API pública usa `result.ToRespostaPublica()` e `PublicApiUpsert`. Faltou status? Falta motivo no
handler, não ramo na borda. Request-DTO em `<Projeto>.Api/Contracts/` → `02-api.md`,
`retorno-de-handlers.md`. Se um serviço separado tem o próprio `Result` com outro mapeamento de
status, é de propósito — não unifique sem uma decisão registrada.

### API pública: nome e descrição são linguagem de NEGÓCIO, não de implementação

`[Tags("<negócio>")]`, schema sem sufixo `Publico`, `<summary>`/`<remarks>` escritos para o
integrador ("sua empresa", nunca "tenant", classe interna, ADR ou arquitetura); nota técnica em `//`;
nada de `<see cref>` para tipo interno. `PublicApiLinguagemNegocioTests` reprova → `06-dtos.md`.

### LINQ: `Contains` over multiple `||`

Ver regra 20 do CLAUDE.md e `04-persistencia.md`.

### Job em background: despacha comando, um por item — nunca grava

Job despacha comando pelo MediatR, nunca resolve `IUnitOfWork` nem chama `SaveChangesAsync`;
item a item via `IDespachoPorItem`; mesmo caso de uso da borda HTTP = mesmo comando.
Retry é do agendador: `[AutomaticRetry]` explícito e a exceção sobe → `04-persistencia.md`,
`09-resiliencia.md`.

### Domínio

Multi-tenant: cada `Empresa` é um tenant, e toda leitura filtra por ela (`ITenantService`).
As invariantes do seu domínio ficam em `.claude/rules/dominio.md`.
