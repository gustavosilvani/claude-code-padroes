---
paths:
  - "**/Migrations/**"
  - "**/*Migration*.cs"
---

### Migration guidelines

- **Always create migrations with `dotnet ef migrations add <Name>`.** This generates the paired `.Designer.cs` (model snapshot) and the `[DbContext]`/`[Migration]` attributes automatically and keeps `ModelSnapshot.cs` coherent. **Do not hand-write migrations by default.**
- **Hand-written migrations only** for data-fix / backfill / idempotent / raw-SQL cases EF cannot scaffold (`UPDATE`, `ADD COLUMN IF NOT EXISTS`, `DO $$ ... $$`). When you do hand-write one, it is **MANDATORY** to put inline on the class: `[DbContext(typeof(<Db>Context))]` + `[Migration("<full_timestamp_name>")]` (exact MigrationId). Without them EF **silently ignores** the migration — `migrations list`/`GetPendingMigrations` skip it and a fresh DB breaks with `42703: column does not exist`. This is a **recurring bug** in hand-written migrations.
- Verify with `dotnet ef migrations list` (the new migration must appear). O CI cobre a ausência dos atributos em **toda** a cadeia por `MigrationDescobrivelEmTodaCadeiaConformityTests`; scripts de auditoria manual (histórico real × esperado) ficam para a homologação.
- Do **not** backfill a `.Designer.cs` for a historical hand-written migration using the current model — the snapshot would be wrong (worse than absent). To restore Designer coherence, squash to a fresh baseline instead.
- Name migrations descriptively (project-wide unique names)
- Check if columns/tables already exist before adding (idempotence)
- Prefer EF Core migrations over raw SQL unless fixing production data
- Tabela em snake_case singular: `item_do_pedido`, não `ItensDosPedidos` (confira a convenção do schema)
- **Migration de um módulo não referencia schema de outro.** Uma migration que citava tabela de outro módulo já derrubou o boot em homologação; cada módulo tem o próprio `__EFMigrationsHistory`, no próprio schema.
- **Semeadura cobre o estado intermediário do banco.** Um boot que aplica a fase de schema e morre antes de semear deixa um estado sem saída — a fase já não está pendente, a semeadura nunca roda, e o serviço reinicia para sempre no `NOT NULL`. A condição que dispara a semeadura é "as tabelas da fase **existem**", não "a fase está pendente", e isso vira teste, não comentário.

### Expand/contract — migrations destrutivas em duas releases

O rollback de produção é trocar a tag da imagem. Isso só é seguro se **nenhuma migration destrutiva sair na mesma release que o código que abandona a estrutura**:

- **Release N (expand):** adiciona o novo, o código para de usar o antigo — coluna/tabela vira órfã, mas continua existindo. Rollback para N-1 é seguro (o código velho encontra tudo que conhece).
- **Release N+1 (contract):** remove a estrutura órfã (`DROP COLUMN`/`DROP TABLE`/`RENAME`). Rollback para N é seguro (N já não usava).
- Pergunta obrigatória no review de qualquer migration: **"se a imagem voltar uma versão, o código antigo quebra contra este schema?"** Se sim, separar em duas releases.
- **Cobrado por teste** (`MigrationDestrutivaDeclaraContractConformityTests`): migration criada depois da data de adoção da regra com `DropColumn`/`DropTable`/`Rename*`/`DROP`/`RENAME` no `Up()` só passa com `// contract: <release que parou de usar>`.
- O dump pré-deploy é último recurso de catástrofe, **não** mecanismo de rollback — restaurar perde o que já foi confirmado em sistemas externos (pagamentos, notas emitidas).

### Renomear tabela (Parallel Change)

Renome seco quebra o rollback de imagem. Renomeie em duas releases:

- **Release N:** mude o `ToTable`; `dotnet ef migrations add Renomear<Modulo>ParaSnakeCase --context <X>DbContext --project <Modulo.csproj> --startup-project <Api.csproj>` (com o `.Designer.cs`). O scaffold traz `DropPrimaryKey/AddPrimaryKey` e `DropForeignKey/AddForeignKey`, que reconstroem índice: troque-os por `RenameTable` + `ALTER TABLE … RENAME CONSTRAINT` (dentro de `DO $$ … IF EXISTS`, o nome é cosmético) + `ALTER INDEX IF EXISTS … RENAME TO`, e crie a **view no nome antigo**: `CREATE VIEW "<schema>"."<NomeAntigo>" AS SELECT *, xmin FROM "<schema>"."<nome_novo>"`. `Up()` leva `// contract: <motivo>`; `Down()` faz `DROP VIEW`, desfaz os nomes e devolve a tabela. Sem `RAISE`.
- Atualize **na mesma PR** todo SQL cru, seed e script que cita o nome antigo (`git grep` em `*.cs *.sql *.sh *.py *.yml`, fora de `Migrations/`); o seed insere na tabela, nunca na view (`NomeAntigoDeTabelaNaoVazaConformityTests`).
- Registre a tabela num catálogo de renomeações e escreva o teste de persistência com linhas, imagem anterior pela view e `Down`.
- Enquanto a view existe, `ALTER COLUMN TYPE`/`DROP COLUMN` na tabela falha, e coluna nova `NOT NULL` precisa de default (a imagem N-1 não a conhece). O mesmo vale para qualquer view que leia a coluna: migration que mexe nela faz `DROP VIEW` no começo do `Up()` e recria no fim.
- **Release N+1:** remova as views de compatibilidade (`DROP VIEW`, `// contract:`), só depois que a tag da release N foi promovida.
