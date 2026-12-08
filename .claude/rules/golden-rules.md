---
paths:
  - "**/*.cs"
  - "**/*.ts"
  - "**/*.html"
  - "**/*.scss"
  - "**/*.css"
  - "**/*.csproj"
  - "**/*.json"
  - "**/*.yml"
  - "**/*.yaml"
  - "**/*.sql"
  - "**/*.ps1"
  - "**/*.sh"
  - "**/Dockerfile*"
---

> A numeração é histórica e pode estar citada em specs e PRs — não renumere.
> O índice completo das regras está no `CLAUDE.md`.

## Princípios

### Regra 2 — Simplicity First: o mínimo de código que resolve, nada especulativo

- Nada além do que foi pedido.
- Sem abstração para código de uso único.
- Sem "flexibilidade"/"configurabilidade" que ninguém pediu.
- Sem tratamento de erro para cenário impossível.
- Se escreveu 200 linhas e dá para fazer em 50, reescreva.
- Pergunte: "um engenheiro sênior diria que isso está complicado demais?"

### Regra 3 — Mudança cirúrgica: toque só no necessário, limpe só a sua sujeira

- Não "melhore" código, comentário ou formatação adjacente; não refatore o que
  não está quebrado.
- Siga o estilo existente, mesmo que você fizesse diferente.
- Se notar código morto não relacionado, **mencione** — não apague de carona.
- Remova imports/variáveis/funções que **a sua** mudança orfanou.
- Teste: toda linha alterada deve rastrear direto até o pedido.

### Regra 4 — Execução orientada a meta: defina o critério de sucesso e itere até verificar

- Transforme a tarefa em meta verificável: "adicionar validação" → "escrever
  testes para entrada inválida e fazê-los passar"; "corrigir o bug" → "escrever
  o teste que reproduz e fazê-lo passar".
- Em tarefa multi-etapa, declare um plano curto com um `verify:` por etapa.

---

## Regra 1 — Verificar TODOS os testes antes de terminar

Nunca presuma que passa. Rode de verdade.

**Backend** — a solução raiz tem todo projeto, inclusive os de teste:

```bash
dotnet test <Projeto>.slnx
```

Para uma área só, use a solução dela (`backend/<área>/<Area>.slnx`). Cada módulo tem o próprio
projeto de teste (`src/<Modulo>/<Projeto>.<Modulo>.Tests`): rode os que a sua mudança toca. Testes de
persistência e de integração precisam de Postgres (Testcontainers) ou de um serviço externo em
sandbox.

`--no-restore` só depois de um restore bem-sucedido: com assets desatualizados
ele quebra em `NETSDK1004` num projeto transitivo.

**O projeto `<Projeto>.Arquitetura.Tests` não segue a regra "os que a sua mudança toca": ele varre o
código de produção INTEIRO por reflexão e por arquivo.** Mudança em log, enum, índice,
namespace ou registro de DI em *qualquer* módulo cai nele, mesmo com a suíte do módulo
100% verde. Rode-o **depois** do último commit, não antes — já aconteceu de rodá-lo
antes de uma mudança de log, a suíte do módulo passar, e quem reprovar ser o CI porque um
teste de conformidade exigia classificar um placeholder novo.

**Frontend** (Vitest, não Karma). A partir de `frontend/`:

```bash
node node_modules/vitest/vitest.mjs run
```

Use esse caminho direto em vez de `npx vitest run`: o `node_modules/.bin/` some com
frequência quando sessões concorrentes rodam install, e aí `npx`, `npm test` e `ng` falham
com "'vitest' não é reconhecido" mesmo com o pacote instalado — o `.mjs` funciona nos dois
estados. Quando o `.bin` sumir (ou faltar pacote, como `@angular/cli`), `npm install` na pasta
do app restaura.

- Backend **e** frontend precisam passar — "ajustar tudo" inclui o Vitest 100% verde.
- Confira o CI após o push.
- Teste falhando → corrija. Não commite teste quebrado.
- Se um teste pré-existente quebrar com a sua mudança, **corrija-o** antes de commitar.
- Ao consertar CI, conserte **todos** os erros até o pipeline ficar verde.

## Regra 8 — Erro de tipo só aparece no build de produção

`vitest` e `ng lint` passam com erro de tipo. Só o build AOT pega:

```bash
node node_modules/@angular/cli/bin/ng.js build --configuration=production
```

Se mexeu em `.ts`/`.html` do Angular, rode isso antes de declarar concluído — é
o job `angular` do CI e a causa recorrente de pipeline vermelho pós-merge.
Se o kit de UI é uma lib local (`file:dist/app-ui`) e você mexeu nela, `npm run build:lib` antes.

## Regra 7 — Nomenclatura deste projeto

Defina o vocabulário do projeto e mantenha-o em todo lugar. Exemplos (troque pelos seus):

- `pedido`, não `ordem` (já renomeado no projeto inteiro)
- `empresa`, não `companhia`, em coluna de banco (confira o schema)
- Testes nomeados no idioma do projeto: `Handle_ComClienteInativo_DeveRecusarPedido`
- Commits com conventional commits: `fix:`, `feat:`, `test:`, `chore:`
- Commands são `*Command.cs`, Queries são `*Query.cs`

## Regra 23 — Comentário sucinto: documente o contrato, não o histórico

O problema de comentário, em geral, não é ruído — é **longo demais**: justificativa que
vira ensaio dentro do arquivo.

**O corte:**

- `<summary>`: **1–2 linhas**. O que é e como se usa. Nada mais.
- `<remarks>`: só para **armadilha real** — efeito colateral, unidade, ordem
  obrigatória, nulabilidade não óbvia. Passou de ~5 linhas, o conteúdo não é
  de `<remarks>`: vai para o corpo do commit, a descrição da PR ou um ADR.
- **Não resuma o ADR — referencie.** `(ADR-NNNN)` basta; o ADR é a fonte.
- **Histórico de refactor não mora no código.** "Estava copiado em 55 pontos e
  já tinha divergido" é mensagem de commit. Quem lê a classe daqui a um ano
  quer o contrato, não a arqueologia.
- `//` solto só para o **porquê** que o código não consegue mostrar. Se o
  comentário descreve o que a linha faz, apague o comentário.
- Sem `///` que só repita o nome do membro.

**Não corte** doc que carrega informação que o nome não dá: unidade de medida,
política de retry, o que acontece em caso de falha, exceção lançada.

Vale para código novo e para o arquivo que você já está tocando — não abra PR
só para podar comentário (Regra 3). Uma catraca (`ComentarioSucintoConformityTests`) impede
crescer (`<summary>` > 2 linhas e `<remarks>` > 5, por módulo, só caem) e define um corte
duro de **10 linhas** em qualquer bloco, sem teto de legado.

## Regra 22 — Um tipo por arquivo, com o nome do arquivo

Cada arquivo declara **um único tipo de topo** (`class`, `record`, `interface`,
`struct`, `enum`), e o arquivo se chama como ele: `CriarPedidoCommand.cs` declara
`CriarPedidoCommand`, e nada mais.

Vale para C# e TypeScript. Escreva os handlers novos em arquivo próprio, não grudados no
arquivo do Command.

**Por quê:** arquivo com N tipos é invisível na busca (você acha
`GatewayEnvelope` procurando por `GatewayModels.cs`?), gera conflito de merge
entre mudanças que não se tocam, e esconde crescimento — um arquivo de "modelos" que acumula
dezenas de tipos sem ninguém perceber.

**Exceções legítimas** (não precisam de justificativa):

- tipos **aninhados** dentro do tipo principal (`private`/`internal` de apoio);
- `partial` da mesma classe;
- gerado por ferramenta (scaffolding EF, cliente de serviço).

**Não é exceção:** DTO/record de request-response, enum, validador
FluentValidation, modelo de serialização. Cada um no seu arquivo.

**Escopo — isto não é mandato de refactor.** Aplique em **código novo e no arquivo que você já
está mexendo**; não abra PR só para quebrar arquivo legado, que isso colide com a Regra 3
(mudança cirúrgica). Se um arquivo grande atrapalhou o seu trabalho, **mencione** — não fatie
de carona. Uma catraca (`UmTipoPorArquivoConformityTests`) impede crescer e define um corte
duro (ex. 10 tipos); a divisão em massa continua fora de escopo (Regra 3).

## Regra 15 — Remover código e config morto/duplicado

- Apague código morto **dentro do escopo da tarefa** em vez de deixá-lo. Fora do
  escopo vale a Regra 3: mencione, não apague de carona.
- Ao remover um arquivo de config, **procure outros parecidos** que criariam duplicação.
- **Duplicação aparente costuma ser deliberada** — antes de "consolidar",
  leia os dois lados e confirme que a regra é *a mesma*. Exemplos: a factory que cria um
  histórico versus a correção que o muta; um documento validado só por formato (contrato do
  parceiro) versus com dígito verificador no resto. O contra-exemplo também existe: uma
  cópia "leniente" que tinha perdido regras da original merecia uma decisão única para todas
  as origens. O *deletion test* (colapsar **concentra** ou só **move** a complexidade?)
  sinaliza candidatos, não veredictos.
