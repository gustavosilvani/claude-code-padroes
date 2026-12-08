# 5. Paginação

> Parte de [PADROES-BACKEND.md](../PADROES-BACKEND.md).

## Tipo canônico: `PagedResult<T>`

```csharp
// src/Shared/Pedidos.Shared.Resultado/PagedResult.cs
public record PagedResult<T>(List<T> Items, int Total, int Page, int PageSize)
{
    public int TotalPages => PageSize > 0 ? (int)Math.Ceiling(Total / (double)PageSize) : 0;
}
```

Serializa em camelCase: `items`, `total`, `page`, `pageSize`, `totalPages`. Em uso em toda rota paginada do host que
passava pelo tipo legado de lista paginada, que **não existe mais** (uma conformidade em `Pedidos.Arquitetura.Tests`
impede a volta). O formato público (`public/v1`) é outro contrato e não depende deste tipo: o controller remapeia.

**Dívida conhecida:** se algumas respostas de listagem ainda trazem `pageNumber`/`totalCount` ou `itens`/`total`/
`pagina`/`tamanho`, anote a lista aqui. Os parâmetros de entrada dessas rotas já devem ser `page`/`pageSize`; a saída
migra para `PagedResult` com o front junto, em change própria.

## Rota

`GET api/<recurso>/paginado?page=1&pageSize=14&search=termo`, parâmetros por `[FromQuery]`.

**Um nome só:** `page` e `pageSize`. Rota que devolve as N primeiras linhas sem paginar chama o parâmetro `limite` e
declara o teto no handler. `pageNumber`, `pagina`, `tamanho`, `tamanhoPagina` e `take` não existem nas rotas do
host (`ParametroDePaginacaoPadraoConformityTests`, por reflexão sobre as ações e os objetos ligados à query). A
mensageria usa `page`/`pageSize` em `api/v1`; `pagina`/`tamanho` só sobrevivem no alias sem `v1`, que sai com data
combinada.

**O handler normaliza antes do repositório**, num ponto só: `Paginacao.Normalizar(page, pageSize, teto, padrao)`
(`Pedidos.Shared.Resultado`, alcançável por todo módulo). Página mínima 1; tamanho em `[1, teto]`; tamanho menor que 1 vira
o `padrao` da rota. O teto e o padrão são da rota (cadastros: 100/14; pedidos: 100/20; faturas e pagamentos: 200/20;
API pública: 200). Repasse cru de `request.Page`/`request.PageSize` reprova o build
(`PaginacaoNormalizadaAntesDoRepositorioConformityTests`, todos os módulos, sem teto: zero).

```csharp
// src/Pedidos.Api/Controllers/CategoriasController.cs:32-42
[HttpGet("paginado")]
[ProducesResponseType(typeof(PagedResult<CategoriaResponse>), StatusCodes.Status200OK)]
public async Task<IActionResult> ListarPaginado(
    [FromQuery] int page = 1,
    [FromQuery] int pageSize = 14,
    [FromQuery] string? search = null)
{
    var query = new ListarCategoriasPaginadoQuery(page, pageSize, search);
    var result = await _mediator.Send(query);
    return result.ToActionResult();
}
```

## Repositório

Método dedicado devolve a tupla nomeada `(List<T> Items, int Total)`; a página sai de
`PaginarAsync` (`using Platform.Paginacao;` — `backend/platform/paginacao/PaginacaoDeConsulta.cs`, biblioteca de
plataforma que todos os serviços usam do mesmo jeito),
que conta o recorte filtrado e lê a página na mesma chamada (duas queries, aceito para volume de cadastro).
Métodos por cliente: `ListarPaginadoPorClienteAsync(clienteId, page, pageSize, search?)`.

**Regra: ordem total, com desempate por `Id` no banco.** `OFFSET/LIMIT` só devolve cada linha uma vez se a
ordenação for total. Chave que repete (`CreatedAt` de lote gravado num `SaveChanges`, data anulável) deixa
o Postgres devolver a mesma linha em duas páginas e esconder outra, sem erro nenhum. Por isso
`PaginarAsync` recebe o desempate como parâmetro **obrigatório** (`e => e.Id`, sempre `Guid`) e o apensa
depois da ordem do chamador; o desempate **não** é em memória (o `uuid` do Postgres não ordena como o
`Guid` do .NET). `page < 1` vale 1; `pageSize` vai direto ao `Take` (o teto é do handler).

```csharp
// src/Core/Pedidos.Infrastructure/Repositories/RegistroAuditoriaRepository.cs:80-92
public async Task<(IEnumerable<RegistroAuditoria> Registros, int Total)> ObterHistoricoPorTipoAsync(
    string nomeEntidade, Guid empresaId, int page, int pageSize, CancellationToken cancellationToken = default)
{
    var query = _context.Set<RegistroAuditoria>()
        .Where(r => r.NomeEntidade == nomeEntidade && r.EmpresaId == empresaId);

    return await query.PaginarAsync(
        q => q.OrderByDescending(r => r.CriadoEm), r => r.Id, page, pageSize, cancellationToken);
}
```

A tupla `(List<T>, int)` converte para `(IEnumerable<T>, int)` e `(IReadOnlyList<T>, int)`, então o
repositório devolve o `await` direto. Consulta que materializa só colunas estreitas usa a sobrecarga com
projeção (`PaginarAsync(ordem, desempate, projecao, page, pageSize)`), que projeta só a página, no banco
(ex.: `ListarRejeitadosAsync` de faturas). A tela pede a direção e as chaves compostas em `ordem`
(`q => q.OrderByDescending(f => f.DataEmissao).ThenByDescending(f => f.CreatedAt)`).

Quem recebe a janela pronta em deslocamento (`Skip`/`Take`) usa
`JanelaOrdenada(ordem, desempate, skip, take)`: a ordem total é a mesma, sem a contagem. Entidade de chave
composta, sem `Id` (o vínculo `ClienteProduto`), leva as chaves que faltam na `ordem` e o `Guid` que sobra
como desempate.

**Não escreva `.Skip((page - 1) * pageSize)` à mão** em consulta de banco. A catraca
`PaginacaoComOrdemEstavelConformityTests` (`Pedidos.Arquitetura.Tests`) varre todos os serviços e
reprova qualquer `.Skip(` fora das dispensas — em arquivo de acesso a dados (`/Infrastructure/`, `/Repositories/`,
`*Repository*.cs`) vale **todo** `Skip` de argumento não literal, mesmo sem `page` no nome. O teto por módulo
deve chegar a zero e a tabela sair. Paginação em memória sobre coleção já materializada é dispensada por entrada, com
motivo escrito.
A convenção `ListagemEscopadaEPaginadaConventionTests` exige que toda interface de repositório com
`Listar*Paginad*` devolva `(… Items, int Total)` e receba `page` e `pageSize`. Teste de repositório que pagina
semeia linhas com a **mesma** chave de ordenação e `Id`s inseridos em ordem decrescente: no InMemory o
empate sai na ordem de inserção, então só o desempate produz a ordem esperada.

## Frontend

O helper `createPagedListState<T>` (`src/app/shared/pagination/paged-list-state.ts`) encapsula os
signals (page, pageSize, search, loading, error, items, total), o debounce de busca (300ms) e o ciclo
via `DestroyRef`. Componentes usam `ui-table [loading]` + `ui-list-pagination`.
