---
paths:
  - "**/*.ts"
  - "**/*.html"
  - "**/*.scss"
  - "**/*.css"
---

> **Padrões completos, com bloco de código real:**
> [`.claude/docs/PADROES-FRONTEND.md`](../docs/PADROES-FRONTEND.md) — componente canônico, catálogo
> do kit `@app/ui`, estilo/tokens, HTTP e rotas, build e testes, specs de conformidade.
> Este arquivo é o resumo que carrega junto com a edição; o doc é a referência normativa.

### Follow the existing visual pattern

- **Mudança visual começa pela tela de referência do arquétipo**
  (`.claude/docs/padroes-frontend/09-arquetipos-de-tela.md`): listagem e solicitação copiam uma
  tela de referência, cadastro copia outra. Componente do kit sem a composição da referência é
  reprovado. A catraca `arquetipo-de-tela` cobra o que dá para cobrar no template.
- Use `ui-form-actions` inside forms, ConfirmDialogService (not native confirm)
- Reuse existing components (mapa, form-endereco, etc.)
- Modal de conteúdo usa `<ui-dialog>` (o dialeto Bootstrap está extinto); `appDialogA11y` (kit) só em
  overlay que não é modal — gaveta de navegação, painel de prefs
- Leitura assíncrona é `rxResource` + `hasValue()` — `value()` **lança** em erro
- Erro de API se lê com `extrairMensagemErro` (Problem Details); leitura crua de `error.error.*` é
  bloqueada por lint
- For audits use `/impeccable` skill (se instalada)
- **Kit único do ecossistema (regra 32):** badge é `ui-status-chip`/`ui-status-badge`, filtro é
  `ui-filter-select`/`-multi`, gaveta é `ui-dialog size="drawer"`, detalhe é `ui-detail-shell`,
  campos de leitura são `ui-field-list`, rodapé de wizard é `ui-step-footer`, copiar é
  `ui-copy-button`. Faltou API: estenda o kit (`projects/app-ui`, com spec), não a tela. A catraca
  `ui-kit-sem-duplicata` só deixa a contagem cair — regenere com
  `node src/app/shared/utils/ui-kit-scanner.js --baseline` quando ela cair.
- **Entidade se escolhe com `ui-search-select`:** registro de cadastro (cliente, produto, filial,
  fornecedor…) é busca, nunca `<select>` nativo. O select fica para
  lista fechada de valores fixos (UF, status, forma de pagamento). A catraca `entidade-usa-search-select`
  só deixa o teto cair.
- **Ícone é do kit:** `<ui-icon name="…">` com nome do catálogo `IconName`; componente do kit que recebe ícone
  (`ui-empty-state [icone]`, `ui-search-select [icon]`, `ui-timeline`) recebe o mesmo nome. Faltou
  desenho, acrescente em `ICON_PATHS`, no traço dos demais. A catraca `icone-so-do-kit` reprova `bi-*`,
  sem baseline.
- **Campo de data é do kit:** dia é `ui-data`, data e hora é `ui-data-hora`, período de filtro é
  `ui-filter-periodo`. `<input type="date">` e os demais tipos de data e hora só existem dentro desses
  componentes; faltou API, estenda o kit. A catraca `campo-de-data-do-kit` reprova qualquer input nativo,
  sem baseline.
- **Campo que muda de lugar leva o bloqueio junto (regra 34):** `required`, `podeAvancar`,
  `[disabled]` e link de correção (`?aba=`) acompanham o campo, com teste que falha se sumir.

### Frontend build must work

- After Angular changes, verify: `ng build --configuration production` doesn't error
- Common issues: null coalescing (TS2322), missing modules, wrong template types
- Use `??` for null defaults, `?.` for optional chaining
- Register all new services/providers in DI

### Angular OnPush: check change detection FIRST on stale-UI bugs

- Components use **OnPush change detection**. When the UI shows stale data after an update (preview não atualiza, filtro não reflete, prefill vazio), check **before** hypothesizing data/loading issues:
  - Missing `cdr.detectChanges()` / `markForCheck()` after async updates
  - **Mutable array/object mutations** (push/splice on the same reference) — OnPush only reacts to new references; use spread (`[...arr]`) or signals
- Causa-raiz recorrente: vários bugs de "dado nulo" (preview que não atualiza, filtro que não reflete, prefill) eram, no fim, OnPush mal tratado, diagnosticados errado de início.

### Skill oficial `angular-developer`: duas contra-regras

Se você usa a skill oficial do Angular como referência de API (Signal Forms, `resource`, `httpResource`, zoneless), duas orientações dela podem não valer no seu repositório — decida e registre:

- **Não renomear os arquivos `*.component.ts`** se o projeto já os tem em massa. A referência de nomenclatura da skill manda largar o sufixo `.component`; rename em massa contraria as Golden Rules 3 (mudança cirúrgica) e 18 (disciplina de escopo).
- **Validar com `ng build --configuration=production`, não `ng build`.** Aqui só a configuração de produção pega erro de tipo (ver "Frontend build must work" acima).
