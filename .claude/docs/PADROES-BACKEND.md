# Padrões de Backend

Documento normativo do backend .NET. Vale para **todos** os serviços do repositório: o host principal (que hospeda os
módulos Catalogo, Faturamento, Pagamentos…), o serviço de notas fiscais e a mensageria. Referência canônica: **o host
principal** (exceto onde indicado).

Cada seção vive num arquivo próprio, com **bloco de código** e o caminho do arquivo de origem. Adapte os caminhos e
nomes ao seu projeto. Um teste de conformidade (`DocPadroesCitaArquivoQueExisteConformityTests`) reprova citação de
arquivo que deixou de existir: vale a pena ter um equivalente.

> **A numeração das seções é contrato externo — não renumere.** ADRs, comentários e o `CLAUDE.md` citam "§4", "§9" e
> "§canais de erro". O nome do arquivo carrega o número da seção original; `06b` desempata o §6 que sempre foi
> duplicado (DTOs e Testes). Mesma lição da numeração das Golden Rules.

| # | Arquivo | Cobre |
|---|---|---|
| 1 | [01-cqrs.md](padroes-backend/01-cqrs.md) | markers (`ICommand`/`IQuery`), handler sem wrapper, ordem do pipeline por serviço, versões, estrutura de pastas, placement de validator |
| — | [retorno-de-handlers.md](padroes-backend/retorno-de-handlers.md) | os padrões de retorno de handler, os canais de erro, acúmulo de violações, a recusa que diz o caminho |
| 2 | [02-api.md](padroes-backend/02-api.md) | rotas em kebab-case literal e o rewrite `api/v1`, aliases com prazo, controller canônico, envelope **Problem Details (RFC 9457)**, multi-tenant, JWT |
| 3 | [03-di.md](padroes-backend/03-di.md) | onde registrar em cada serviço, composição por módulo, registro como parte da entrega, construtores |
| 4 | [04-persistencia.md](padroes-backend/04-persistencia.md) | `IEntityTypeConfiguration`, nomenclatura de schema, entidade rica, value objects, repositórios, UnitOfWork, `AsSplitQuery`, LINQ `Contains`, travessia de tenant do SuperAdmin, documento derivado (anexo comercial) |
| 5 | [05-paginacao.md](padroes-backend/05-paginacao.md) | `PagedResult<T>` (único), biblioteca de paginação, parâmetros `page`/`pageSize`, rota `/paginado`, tupla do repositório, helper do frontend |
| 6 | [06-dtos.md](padroes-backend/06-dtos.md) | sufixos `Request`/`Response`/`Dto`, proibição do arquivo `*Contracts.cs`, linguagem de negócio na API pública, o que a tela mostra o servidor decide (re-aceite, dispensa), validação dupla (CPF/CNPJ) |
| 6 | [06b-testes.md](padroes-backend/06b-testes.md) | teste por handler, `CriarHandler`, os testes de conformidade e as catracas de estilo, dívida de cobertura, dia de negócio com relógio injetado, como rodar |
| 7 | [07-integracoes.md](padroes-backend/07-integracoes.md) | as famílias de envelope, client de job usa `Token` (`Forward` só na requisição), rotas de saída versionadas da mensageria, descritor de integração, ausência de policy como decisão, credencial recusada ≠ indisponibilidade, recusar antes de transmitir |
| 8 | [08-seguranca.md](padroes-backend/08-seguranca.md) | segredo fora do appsettings base, segredos públicos + `ValidateOnStart`, comparação em tempo constante, XML só por um carregador seguro |
| 9 | [09-resiliencia.md](padroes-backend/09-resiliencia.md) | âncora de emissão, recuperação at-least-once, superfície admin, job que delega a comando, indicador sem leitura (nunca zero), lote de emissão |
| 10 | [10-arquitetura-verificavel.md](padroes-backend/10-arquitetura-verificavel.md) | catálogo da regra 26: escolas por item checável, SOLID em nível de módulo, formulações de DDD, decisão → nome do padrão, regra com um dono, a quarta obrigação e a fundação de dados |
| 11 | [11-api-publica.md](padroes-backend/11-api-publica.md) | recurso novo na API pública `public/v1`: o que o módulo publica, as peças da borda (escopo, módulo contratado, idempotência pelo efeito, snapshot, balde público), as conformidades, OpenAPI e Postman, guia do integrador e a cadeia do webhook |

## Como ler os avisos

Um bloco marcado **⚠️ Realidade** registra onde o código diverge da regra escrita, com o número
medido. Ele existe para você não copiar o legado achando que é padrão — e para não "consertar" de
carona o que a Golden Rule 3 manda deixar quieto.

A regra vale para **código novo e para o arquivo que você já está tocando**. Nenhum desses avisos é
mandato de refactor.
