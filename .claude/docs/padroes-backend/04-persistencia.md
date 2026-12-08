# 4. Persistência / EF Core

> Parte de [PADROES-BACKEND.md](../PADROES-BACKEND.md).

## Mapeamento

Via `IEntityTypeConfiguration<T>` em `Persistence/Configurations/` — **nunca inline no
`OnModelCreating`**. O host aplica as configurações por
`ApplyConfigurationsFromAssembly` (`PedidosDbContext.cs`); o serviço de notas e cada módulo
seguem o mesmo.

Inline aceitável no `OnModelCreating` é só o que não é mapeamento de coluna: `HasQueryFilter` de
tenant (`PedidosDbContext.cs`) e `ExcludeFromMigrations`.

> Nenhum `DbContext` mapeia entidade inline: cada módulo mantém uma `IEntityTypeConfiguration<T>` por entidade em
> `Persistence/Configurations/`. Ao mover um mapeamento para lá, o corpo vai sem reescrever e
> `ModelSnapshotDriftGuardTests` tem de ficar verde (`dotnet ef migrations add` sai vazia).
> Cobrado por `MapeamentoForaDoDbContextConformityTests`.

## Nomenclatura de schema

- **Colunas:** snake_case, via `HasColumnName` explícito. Se não houver convenção global
  (`UseSnakeCaseNamingConvention`), propriedade sem `HasColumnName` cai no PascalCase default do EF.
- **Tabelas novas:** snake_case **singular** (`cliente_endereco`, `aceite_documento`,
  `pedido_historico`, `marca_da_empresa`).
- **Tabelas legadas minúsculas no plural** (`cidades`, `clientes`, `usuarios`, `produtos`) **não
  renomear** — cumprem o formato, e o custo/risco de migração não compensa.
- **Tabelas PascalCase** (`Chamados`, `FilaDeEnvio`, `ApiKeys`…) **se renomeiam** para snake_case singular
  por Parallel Change com view de compatibilidade no nome antigo, em duas releases (registre num ADR).
  Receita em `.claude/rules/migrations.md` ("Renomear tabela"). Lista de pendentes em
  `NomeDeTabelaSnakeCaseConformityTests`; ninguém cita o nome antigo em SQL cru, seed ou script
  (`NomeAntigoDeTabelaNaoVazaConformityTests`).

> ⚠️ **Realidade:** se você herdou um legado grande, meça. Uma parte das propriedades não declara `HasColumnName` e cai
> no PascalCase do EF (`ValorDescontoTotal`, `CNPJDoEmissor`). `PropriedadeSemNomeDeColunaConformityTests` fixa o teto por
> módulo (só cai): propriedade nova declara a coluna. As **colunas** não são renomeadas: a view de compatibilidade só é
> trivial com coluna inalterada.
>
> As tabelas PascalCase se renomeiam para snake_case singular, uma migration por módulo, com **view de compatibilidade
> no nome antigo** (release N) e `DROP VIEW` na release seguinte (ver "Renomear tabela" em
> `.claude/rules/migrations.md`). `NomeDeTabelaSnakeCaseConformityTests` reprova qualquer `ToTable` com maiúscula e
> `NomeAntigoDeTabelaNaoVazaConformityTests` reprova SQL, seed ou script que cite o nome antigo.

## Entidades

Setters privados, construtor sem parâmetros para o EF, comportamento em métodos, base `BaseEntity`
ou `IAuditableEntity`.

```csharp
// src/Pedidos.Domain/Entities/Catalogo/AliquotaDeImposto.cs:19-45
public class AliquotaDeImposto : BaseEntity, IAuditableEntity
{
    public string Uf { get; private set; } = string.Empty;
    public decimal Aliquota { get; private set; }

    private AliquotaDeImposto() { }

    public static AliquotaDeImposto Criar(string uf, decimal aliquota, string? createdBy = null)
    {
        Validar(uf, aliquota);
        return new AliquotaDeImposto { Uf = uf.Trim().ToUpperInvariant(), Aliquota = aliquota, CreatedBy = createdBy };
    }

    public void AtualizarAliquota(decimal aliquota, string? updatedBy = null)
    {
        if (aliquota < 0 || aliquota > 100)
            throw new ArgumentException("Alíquota deve estar entre 0 e 100.", nameof(aliquota));

        Aliquota = aliquota;
        UpdateTimestamp(updatedBy);
    }
}
```

O ctor do EF é `private` no padrão dominante — `protected` só quando há herança. O EF
aceita os dois.

## Value objects

`sealed` com factory `Criar(...)`, e no mapping o helper **`HasValueObjectConversion`** (não
`HasConversion` cru — esse é para enum):

```csharp
// src/Pedidos.Infrastructure/Persistence/Configurations/ClienteConfiguration.cs:19-25
builder.Property(c => c.Cnpj)
    .HasValueObjectConversion(
        cnpj => cnpj.Numero,
        numero => Cnpj.Criar(numero))
    .HasColumnName("cnpj")
    .HasMaxLength(14)
    .IsRequired();
```

Há `HasValueObjectConversionNullable` para VO opcional. Exemplo de VO: `ValueObjects/Cnpj.cs`.

## Repositórios

Interface em `Domain/Interfaces/Repositories/`, implementação em `Infrastructure/Repositories/`, e
nenhum método em inglês. O contrato base (`Pedidos.Domain/Interfaces/Repositories/IRepository.cs`) é:

`ObterPorIdAsync` · `ObterTodosAsync` · `AdicionarAsync` · `Atualizar` (síncrono) · `Remover`
(síncrono)

`ListarAsync` e `ExisteAsync` existem só em interfaces específicas. Para listagem paginada, ver
[05-paginacao.md](05-paginacao.md).

## Unit of work — o commit é do pipeline

A regra, as formas do efeito externo e a exceção escrita devem estar num ADR (por exemplo "o commit é do pipeline e o
efeito que atravessa vem depois dele"); aqui fica o que cada peça faz no código:

- **Quem grava:** o `UnitOfWorkBehavior` ao fim do comando e a `EntregaPorTratador` ao fim do tratador de
  evento, uma vez, no contexto do módulo dono (o do assembly do request ou do tratador). Handler, serviço e
  repositório só mudam o rastreado — não há `SalvarAsync`, `CommitOnAdd` nem unidade de trabalho de módulo
  para injetar. Falha de negócio e exceção não gravam nada.
- **Outro módulo:** mudança pendente num contexto que não é o do dono faz a conferência final
  (`ContextosDoEscopo`) lançar `MudancaNaoGravadaEmOutroContextoException` antes de gravar. O efeito
  em outro módulo é evento no outbox do módulo de origem, com tratador no dono; o tratador levanta
  evento por `IEventosDoTratador`.
- **Efeito externo:** depois do commit — notificação de tela e enfileiramento por `IAposOCommit`,
  chamada ao gateway por intenção gravada + evento com tratador.
- **Exceção transacional:** gravar mais de um contexto numa transação só é `[InvarianteTransacional]`,
  lista fechada com motivo em `ExcecaoTransacionalDeclaradaConformityTests`. SQL fora do change
  tracker atômico com o commit do mesmo contexto é `[TransacaoDoComando]`.
- **Job e hosted service** despacham comando pelo `IDespachoPorItem` (um escopo e um commit por item).

**Serviço de notas:** mesma regra. Reconciliação é comando; o `Result<T>` dele é `IOperationOutcome` (grava em
sucesso, rejeição do emissor e sem veredito; recusa local não grava); a âncora de emissão é a exceção declarada.
Guardrail textual: `NinguemGravaForaDoPipelineConformityTests` no projeto de testes do serviço.

Guardrails: `NinguemGravaForaDoPipelineConformityTests` (pelo IL, ninguém chama `SaveChanges*`,
`BeginTransaction*` ou `Commit*` fora do pipeline; âncoras, varreduras de retenção, sementes e o outbox
entram com motivo por entrada), `ModuloNaoGravaNoNucleoConformityTests`,
`ComandoNaoDespachaComandoConformityTests` e a conferência final em tempo de execução.

## Leitura sem tenant: a travessia declarada

O filtro de tenant do contexto é falha-fechado: com tenant resolvido, só as linhas do dono; **sem tenant, a leitura é
recusada** com `LeituraSemTenantException` (`PedidosDbContext.cs`), que a taxonomia trata como erro de programação (500),
não como erro do cliente. Quem roda sem tenant lê pela **travessia**: um método nomeado `…ParaTravessiaDePlataformaAsync`,
com `[TravessiaDeTenant("motivo")]` (`TravessiaDeTenantAttribute.cs`) e `IgnoreQueryFilters` dentro dele, e só chamado por
job, hosted service, tratador de outbox, request `INaoExigeTenant` ou rota restrita a `SuperAdmin`
(`TravessiaDeTenantDeclaradaConformityTests`).

**Comando do SuperAdmin sobre o tenant da rota lê pela travessia com o id do alvo.** O SuperAdmin não tem tenant: o
`ListarAsync` do repositório lança `LeituraSemTenantException`, e se tivesse um, leria a empresa **dele**, não a do
alvo. Exemplo: `GerarAnexoComercialCommand` (rota `SuperAdmin`) chega em `PublicacaoDoAnexoDaAssinatura.cs`, que lê os
vínculos com `ListarDaEmpresaParaTravessiaDePlataformaAsync(assinatura.TenantId)`. Sem isso, "Gerar anexo comercial"
respondia 500.

- A travessia recebe o id do alvo como parâmetro explícito: não é a mesma operação sem escopo, é outra operação
  (`OperacaoDeTravessiaDeTenantConventionTests`). Procure uma existente pelo sufixo antes de criar a sua.
- Alternativa legítima, quando o comando usa vários repositórios do tenant: definir o tenant do alvo na sessão antes de
  ler. O que não vale é ler com o tenant corrente do SuperAdmin.

## Documento derivado: guarda a versão, regenera pelo evento

O anexo comercial é **derivado** do snapshot da `Assinatura`; não existe campo de texto livre para valor. É o que
impede o papel e o sistema de divergirem. O padrão vale para todo documento que deriva de dado:

- **Função pura do dado.** `AnexoComercialBuilder.cs` monta o texto de assinatura, plano, termos vigentes, nomes dos
  módulos e preços. A ordem é fixa (módulos, preços) e o espaço da moeda é normalizado: o hash do texto
  decide se algo mudou, então o mesmo dado tem de dar o mesmo texto em qualquer plataforma.
- **Evento a cada mudança comercial.** A `Assinatura` levanta `TermosComerciaisDaAssinaturaAlterados` (no máximo um por
  gravação) ao nascer ou mudar plano, preço ou módulo; `PublicarAnexoComercialDaAssinaturaHandler.cs` republica pelo
  outbox. Publica da assinatura **vigente da empresa**, não da do evento. Nasce sem re-aceite e fora da superfície de
  bloqueio: publicar não trava o cliente.
- **Texto igual reaproveita a versão.** `AnexoComercialService.cs` compara o hash do texto novo com o do anexo vigente;
  igual, devolve o vigente e não grava versão. Evento repetido ou reenviado não cria anexo.
- **Job cobre quem ficou sem.** `GerarAnexosComerciaisFaltantesJob.cs` (recorrente, `Attempts = 0`) despacha o **mesmo**
  `GerarAnexoComercialCommand` da rota do SuperAdmin para quem tem assinatura não cancelada e nenhum anexo vigente.
  Só age em quem não tem anexo: varrer todos republicaria a cada renovação da validade. É idempotente: quem foi gerado
  sai da lista na rodada seguinte.
- **O texto só promete o que o sistema faz.** Cada número do contrato sai da mesma fonte que o job aplica, nunca de uma
  cópia: a tolerância de inadimplência vem do mesmo resolvedor do bloqueio, o ciclo de um método da `Assinatura` e a
  validade do crédito de `ValidoAte`. Declarar o que não consome ou não cobra prometeria cobrança que não acontece.
  Número novo no contrato nasce como constante ou método da regra e é lido pelos dois lados.

## SQL cru: só com motivo da lista, no módulo dono

Registre a regra inteira num ADR. Em resumo:

- **Aceito** só por motivo da lista fechada: upsert/`RETURNING` atômico, claim com `SKIP LOCKED`, operador do Postgres que
  o EF não traduz sobre o mapeamento (jsonb por conversão, `LIKE` em value object), streaming de `bytea`, tabela fora do
  modelo, desempenho medido.
- **Quando usado:** em `Infrastructure`, no repositório do dono da tabela; valor parametrizado; tabela do modelo
  (`GetSchemaQualifiedTableName()`) ou de constante do módulo; tenant composto, em cláusula ou travessia declarada; enum
  pela conversão do mapeamento; teste no projeto de persistência.
- **Subconsulta de outro módulo** é `SubconsultaDeIds`: o dono gera o SQL do próprio LINQ (`CreateDbCommand`) e o
  consumidor compõe `IN (SELECT …)` (por exemplo `PagamentoRepository.ContarPedidosComEstornoParadoAsync`).
- **Não aceito:** o que o EF traduz (`ExecuteUpdateAsync`, `EF.Functions.ILike`, `Contains`, join no mesmo contexto),
  SQL com schema de outro módulo, string montada com dado de entrada. Migrations ficam fora.

Catraca: `Pedidos.Arquitetura.Tests/Architecture/SqlCruDeclaradoConformityTests.cs` (lista de pontos por
arquivo com motivo, `Infrastructure` e schema de outro módulo).

## `AsSplitQuery`: só com 2+ coleções irmãs

O produto cartesiano acontece entre coleções **no mesmo nível** —
`.Include(p => p.Itens).Include(p => p.Pagamentos)` devolve N×M linhas.

**Não** acontece quando os `Include` descem em cadeia:
`.Include(c => c.Enderecos).ThenInclude(ce => ce.Endereco).ThenInclude(e => e.Cidade)` tem **uma**
coleção e o resto é reference navigation. Nesse shape o `AsSplitQuery` **piora**: cada query repete
os joins, custa um roundtrip a mais e perde a consistência da query única.

O critério é "coleções irmãs", nunca "`Include` em listagem". Medido em homologação num `ListarPorClienteComEnderecosAsync`:
fan-out 1:1, single e split empatados dentro do ruído.

## LINQ: `Contains`, nunca vários `||`

Filtro por múltiplos valores de enum/estado usa `.Contains()` com array — gera `IN (...)`, sargable e
que usa índice:

```csharp
var status = new[] { StatusPedido.Faturado, StatusPedido.Cancelado };
query.Where(x => status.Contains(x.Status));
```

Encadear `||` gera cascata de `OR`: pior de ler, pior de estender, plano potencialmente ruim. Vale
para LINQ-to-Entities; em memória a diferença é cosmética, mas padronizar evita decisão ad-hoc.
