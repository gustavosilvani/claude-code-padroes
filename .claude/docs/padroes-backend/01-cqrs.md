# 1. CQRS / MediatR

> Parte de [PADROES-BACKEND.md](../PADROES-BACKEND.md).

## Markers do request

Todo request implementa um marker de `Pedidos.Shared.Abstractions` — **nunca `IRequest<T>` direto**,
porque o `UnitOfWorkBehavior` só persiste para `ICommand`.

| Marker | Quando |
|---|---|
| `ICommand` / `ICommand<T>` | escrita; o pipeline comita |
| `IQuery<T>` | leitura |

Não há marker de "comando que grava sozinho": o commit é sempre do pipeline (registre a decisão num ADR). O que o
handler não pode fazer no mesmo commit (chamar o gateway de pagamento, enviar e-mail) tem forma própria — ver
[04-persistencia.md](04-persistencia.md), §Unit of work. O serviço de mensageria segue a mesma regra com marcadores,
`IAposOCommit` e guardrails próprios nos testes dele, porque não referencia o host principal.

Guardrails: uma base de teste compartilhada (`CqrsConformityTestBase.cs`, em `Pedidos.Shared.TestArchitecture`),
herdada pelos assemblies de módulo (nenhum `IRequest<T>` direto em produção), e
`NinguemGravaForaDoPipelineConformityTests` (ninguém chama `SaveChanges*`/`BeginTransaction*`/`Commit*` fora do
pipeline).

## Handler implementa `IRequestHandler<,>` direto

**Não criar wrapper** `ICommandHandler<>`/`IQueryHandler<>`: a intenção command/query já vive no
*request*, e o wrapper seria redundante sem desacoplar do MediatR. É decisão consciente, não dívida a
"corrigir". Zero ocorrências de wrapper no repo.

```csharp
// src/Pedidos.Application/Commands/Produtos/CriarProdutoCommand.cs
public record CriarProdutoCommand(
    string Descricao,
    CategoriaProduto Categoria,
    string Sku,
    string? CodigoDeBarras,
    string? CodigoIntegracao = null,
    string? CodigoFiscal = null) : ICommand<Result<ProdutoResponse>>;

// src/Pedidos.Application/Commands/Produtos/CriarProdutoCommandHandler.cs
public class CriarProdutoCommandHandler
    : IRequestHandler<CriarProdutoCommand, Result<ProdutoResponse>>
```

## Ordem do pipeline

Registre nesta ordem. O que cada serviço tem:

| Serviço | Ordem real | Onde |
|---|---|---|
| **Host principal** (todos os módulos: Catalogo, Faturamento, Pagamentos…) | recusas de sessão e de origem (sessão somente leitura, autorização por origem…) → Validation → **Idempotency** → TenantResolution → alcance da sessão → UnitOfWork → consumo de plano → Auditoria → Logging → **ArgumentException** | `Pedidos.Api/Extensions/CatalogoDeBehaviors.cs` |
| Serviço de notas fiscais | Validation → UnitOfWork → Logging (sem Tenant) | `Pedidos.Notas.Api/Startup.cs` |
| Mensageria | UnitOfWork | `Mensageria.Infrastructure/ServiceCollectionExtensions.cs` |

A lista do catálogo é a fonte e `PipelineBehaviorRegistrationTests` compara o contêiner contra ela; os módulos
do host não montam pipeline próprio (cada um entra por `ComposicaoDoModulo<X>`, ver [03-di.md](03-di.md)).

`TenantResolutionBehavior` só em serviço com tenant de usuário — o serviço de notas não usa (autenticação
client-credentials).

Versões (Central Package Management em `Directory.Packages.props`, nenhum `.csproj` sobrescreve): fixe a
versão de MediatR e de FluentValidation num lugar só.

## Estrutura de arquivos

- Um tipo por arquivo: `<Acao><Entidade>Command.cs` e `<Acao><Entidade>CommandHandler.cs`. Idem Query.
- Pastas `Commands/<Feature>/` e `Queries/<Feature>/` no núcleo do host; módulo de agregado único pode usar
  `Commands/` plano.
- Commands/Queries **novos** nascem `sealed record`.

> ⚠️ **Realidade:** parte do que existe é `record` não-selado ou `class`. A regra vale para código novo — não abra PR
> só para selar os legados (Golden Rule 3).

## Retorno de handlers

Mais de um padrão pode coexistir, cada um fixado por ADR. **Não migrar um serviço para outro padrão sem
decisão equivalente** — ver [retorno-de-handlers.md](retorno-de-handlers.md).

## Validação

- **Estrutural** (obrigatório, formato, limite): `AbstractValidator<TCommand>` rodando no
  `ValidationBehavior`.
- **Dependente de dados persistidos**: fica no handler ou domain service — não tente pôr no pipeline.
- Não duplique regra estrutural num `throw` manual se já existe validator.

**Placement:** validator de uso único fica junto do command em `Commands/<Feature>/` (é o dominante; `Validators/` é a exceção);
validator de DTO reutilizado por 2+ commands vai para
`Validators/<Feature>/` e é composto via `SetValidator`.

```csharp
// src/Pedidos.Application/Commands/Clientes/CriarClienteCommandValidator.cs:27
RuleFor(x => x.Endereco).SetValidator(new EnderecoDtoValidator());
```

> ⚠️ **Exceção real:** um validator de dados de emissão reusado por 3 validators pode ter ficado em
> `Commands/Faturas/`. Pelo critério acima deveria estar em `Validators/Faturas/`.
