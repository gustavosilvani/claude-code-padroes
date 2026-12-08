# 2. Camada de API

> Parte de [PADROES-BACKEND.md](../PADROES-BACKEND.md).

## Estilo e rotas

Controllers com atributos. Minimal API só para serviço de endpoint único.

Rotas em `api/v1/<recurso>`, kebab-case:

- **Serviços fora do host principal** (notas fiscais, mensageria) declaram `api/v1/...` nativamente — o
  `AuthController` e o `AuthClientsController` do serviço de notas também (`api/v1/auth`, `api/v1/auth-clients`).
- **O host principal** declara `api/<recurso>` em **literal kebab-case** (nenhum `[controller]`) e um rewrite no
  `Program.cs` (`ApiVersaoRewrite.TryReescrever`) expõe tudo também em `api/v1/...`. **Não hardcode `api/v1`
  em controller novo do host** — o rewrite cobriria errado. Controller novo com `[Route("api/[controller]")]`
  é reprovado por `RotaDoControllerConformityTests`.
- **API pública** do host é família própria em `public/v1/...`, não `api/v1`.

O `app.UseRouting()` vem **depois** do rewrite de propósito (`Program.cs`) — sem isso, o roteamento
automático casa o path original e a família `/api/v1/*` inteira dá 404.

> ⚠️ **Aliases com prazo:** o caminho antigo continua respondendo por uma release, para quem está em campo, e sai
> numa data combinada — por exemplo `api/auth` e `api/authclients` no serviço de notas, o webhook do gateway de
> pagamento (a URL cadastrada no gateway; sai quando a URL nova for confirmada) e as rotas da mensageria sem `v1`
> (contadas numa métrica, `mensageria_rota_legada_total{rota}`; saem com o medidor em zero por um ciclo de release).
> Alias é dívida com data: não copie o padrão.

## Controller canônico

```csharp
// src/Pedidos.Api/Controllers/CategoriasController.cs:14-31
[ApiController]
[Route("api/categorias-de-produto")]
[Authorize(Roles = "Admin,Operador,Vendedor")]
public class CategoriasController : ControllerBase
{
    private readonly IMediator _mediator;

    public CategoriasController(IMediator mediator) => _mediator = mediator;

    [HttpGet]
    [ProducesResponseType(typeof(List<CategoriaResponse>), StatusCodes.Status200OK)]
    public async Task<IActionResult> Listar()
    {
        var result = await _mediator.Send(new ListarCategoriasQuery());
        return result.ToActionResult();
    }
}
```

Quatro pontos de uma vez: rota kebab-case sem `v1` hardcoded, `[Authorize]` por papel, `Send` sem
try/catch, e `ToActionResult()` derivando o status do motivo — o controller **nunca escolhe status**.

> `[Authorize]` na classe e no método é **AND**. Antes de pôr `Roles` numa classe existente, conte as
> leituras que o papel excluído perderia.

## Contrato do aplicativo: `[UsadoPeloAplicativo]`

Ação (ou controller) que o aplicativo móvel consome leva `[UsadoPeloAplicativo]`
(`Pedidos.Shared.Borda`, para os módulos também marcarem). Ela entra num documento OpenAPI próprio (`app`), de onde
sai o cliente TypeScript de `packages/cliente-api`:

- Cada deployável que o aplicativo chama publica o próprio documento `app` (dono único): o host principal grava
  `openapi.app.json`; o serviço de identidade, `openapi.identidade.json` (entrar, renovar, o código do segundo fator
  e sair). Todos usam um kit compartilhado (`backend/platform/openapi/`, `DocumentoDoAplicativo.cs`), sem cópia por
  host.
- O documento `app` só é registrado com `SWAGGERGEN=true`: o Swagger serve todo documento registrado, e em
  homologação isso exporia a API interna. O predicado decide por documento — o `v1` e o `openapi.public.json` não
  mudam.
- Toda ação marcada é operação HTTP autenticada (anônima só com motivo escrito) e declara o tipo do
  corpo de sucesso: `[ProducesResponseType(typeof(X), StatusCodes.Status200OK)]`; 204 sem tipo; arquivo
  como `typeof(FileContentResult)` com o content type; `Result` sem dado como
  `typeof(RespostaDeSucessoSemDado)`. Sem o tipo, o cliente gerado recebe `unknown`.
  Guarda: `DocumentoDoAplicativoConformityTests`.
- Mudou assinatura de ação marcada? Regenere o contrato e versione junto:

```bash
ARTIFACTS_PATH=<pasta-de-build> ./tools/openapi/gerar-app.sh   # grava packages/cliente-api/openapi.*.json
```

`ARTIFACTS_PATH` é opcional (build com `--artifacts-path`); sem ele o script usa o `bin/` do projeto.

## Envelope de erro: Problem Details (RFC 9457)

`ExceptionMiddleware` global, sem try/catch genérico em controller. A recusa de regra de negócio chega como
`Result` do handler e a borda a traduz (`ToActionResult()`); exceção de negócio no handler é o que sobra
(ver [retorno-de-handlers.md](retorno-de-handlers.md)). O corpo é Problem Details —
**não** um envelope próprio do tipo `{success, message, errors, correlationId}`:

```csharp
// backend/platform/problem-details/ProblemDetailsPayload.cs (Platform.ProblemDetails)
public record ProblemDetailsPayload(
    string Type,
    string Title,
    int Status,
    string Detail,
    [property: JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)] string? CorrelationId,
    [property: JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)]
    [property: JsonConverter(typeof(ErrosDeCampoJsonConverter))] IReadOnlyList<IErroDeCampo>? Erros);
```

JSON camelCase `{ type, title, status, detail, correlationId?, erros[]? }`, `Content-Type:
application/problem+json`. `type` é URI derivada do código de negócio (base
`https://pedidos.exemplo/erros/`); **não existe `instance`**, por decisão anti-IDOR (registre num ADR).

O envelope mora numa biblioteca de plataforma (`Platform.ProblemDetails`) para que a mensageria fale o mesmo dialeto
sem referenciar o host; o item é `IErroDeCampo`, implementado pelo `ErroValidacao` do host e serializado pelo tipo real.
`ExceptionMiddleware` e a taxonomia de exceção ficam no host. Adotado nos serviços via
`AddPlatformProblemDetails`/`UsePlatformProblemDetails`. Fitness function:
`Pedidos.Arquitetura.Tests/Arquitetura/EnvelopeErroConformidadeTests.cs`.

## Ordem do pipeline HTTP: Serilog antes do middleware de exceção

`UseSerilogRequestLogging()` tem de vir **antes** do `UseMiddleware<...ExceptionMiddleware>()`.
Registrado depois, ele fica por dentro: enxerga a exceção subindo e loga o status default (**500**,
nível `Error`), enquanto o middleware, mais externo, converte para **400** e responde. Saem dois logs
contraditórios no mesmo trace, e o `Error` é o que dispara alerta — já aconteceu de um 400 de validação
virar um diagnóstico inteiro apontado para um bug de 500 que não existia.

Guardrail: `LogDeRequestAntesDoMiddlewareDeExcecaoConformityTests`, que deriva a lista de serviços do disco — serviço
novo entra na varredura no dia em que registra os dois.

## Multi-tenant

Claim JWT `EmpresaId` lida pelo `TenantMiddlewareBase`, que popula o
`ITenantService`; consumidores leem o adapter read-only `ITenantContext`. `SuperAdmin` é cross-tenant.

Header `X-Tenant-Id` **só** para chamada service-to-service, e **nunca** sobrepõe a claim — ele não é
autenticado (`Pedidos.Api/Middleware/TenantMiddleware.cs`).

## JWT

`Issuer`/`Audience` fixos por produto nos serviços de tenant. `Secret` **sempre vazio** no appsettings base — vem de
`JwtSettings__Secret`.

> ⚠️ **Exceção real:** o serviço de notas pode ter vocabulário próprio (issuer/audience e chave `SecretKey`),
> coerente com a autenticação client-credentials dele. Nenhum `appsettings*.json` base carrega segredo preenchido:
> `AppsettingsBaseSemSegredoConformityTests` barra.
