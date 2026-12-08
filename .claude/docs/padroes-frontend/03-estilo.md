# 3. Estilo e tema

> Parte de [PADROES-FRONTEND.md](../PADROES-FRONTEND.md).

## SCSS + Bootstrap 5.3. **Sem Tailwind.**

Se o seu projeto adota Bootstrap, não misture com um segundo sistema utilitário: o tema vira
disputa de especificidade. Confirme em `package.json`, `angular.json` e `styles.scss` que não há
Tailwind; se um doc antigo disser que há, ele está errado.

O Bootstrap entra **compilado por parciais SCSS**, não como bundle: a lista curada mora no kit,
`projects/ui/src/lib/styles/_bootstrap.scss` (`@app/ui/styles/bootstrap`), e é a única do
ecossistema; o `src/styles.scss` do app e o de qualquer outro produto a importam primeiro. Parciais
mortos (accordion, carousel, popover, placeholders) ficam de fora, o que corta peso do bundle. Ao
precisar de um componente Bootstrap novo, acrescente o parcial **no kit**, não o bundle.

| Entrada do kit | Conteúdo |
|---|---|
| `@app/ui/styles/bootstrap` | lista curada de parciais do Bootstrap 5.3; `@import` antes de tudo |
| `@app/ui/styles/fonts` · `tokens` | `@font-face` · `--app-*` |
| `@app/ui/styles/theme` | overrides do Bootstrap + `listagem` + transição de rota |
| `@app/ui/styles/listagem` | vocabulário de listagem: `ui-table__strong`, `ui-row-actions`, `ui-action-btn`, `ui-table__check`, `app-table-text-sm/-xs`, `ui-check`, `app-td-muted` |

Todo produto importa só essas entradas: nenhum produto importa arquivo de `src/` do app.

## Onde o estilo mora

| Camada | O que é |
|---|---|
| Folhas globais | poucas: `_design-tokens.scss`, `_bootstrap-theme.scss`, `_shared-components.scss`, `_fonts.scss`, `_view-transitions.scss` |
| SCSS de componente | um por componente, com encapsulamento |
| `styles: []` inline | só em micro-componente |

## Tokens: `--app-*`

**Fonte única: `packages/tokens/src/tokens.json`.** Dela saem o `_tokens.gerado.scss` (`:root` e
`[data-theme="dark"]`) e o tema do aplicativo móvel, se houver. Os tokens se dividem em
**compartilhados** (cor, tipografia, raio, espaçamento, sombra: vão ao CSS e ao app) e **só da web**
(mapa, menu, tabela, dropdown). O `_tokens.scss` importa o gerado e guarda só o que a fonte não
expressa: tokens calculados com `color-mix` sobre o primário dinâmico, aliases da escala `--z-*`, o
menu `--sidebar-*` e as pontes `--bs-*`.

**Mudar uma cor:** edite `tokens.json`, rode o gerador (`node packages/tokens/tools/gerar.mjs` da
raiz) e os testes do pacote `packages/tokens`. Nunca edite o `_tokens.gerado.scss`; redefinir à mão
um token da fonte em `lib/styles/` reprova `tokens-da-fonte-unica.conformity.spec.ts`. Mantenha um
`DESIGN.md` na raiz como fonte documental do visual.

`--app-primary` / `--app-primary-hover` podem ser injetados **em runtime** por um serviço de tema
(white-label por empresa). Não hardcode a cor primária.

**A regra prática:** classe é do Bootstrap, valor é do token. É por isso que `btn btn-*` cru some
enquanto `form-control` segue dominante: a classe estrutura, o token pinta.

## Duas conformidades travadas por teste

Estas não são recomendações: são specs que reprovam o build.

### `:global(...)` é proibido

`src/app/estilos-sem-global.conformidade.spec.ts` varre todo `.ts/.scss/.css/.html` de `src/` e
`projects/`.

`:global()` é convenção de CSS Modules, **não do Angular**. O compilador emite
`[_ngcontent-%COMP%]:global(seletor)`, que nunca casa com nada. O build passa, o CSS entra no bundle
e **a regra simplesmente não vale**, com sintoma zero. Já aconteceu mais de uma vez (pinos de mapa e
os controles de um campo de formulário).

Saída correta: folha global `src/_shared-components.scss`.

### `animation-fill-mode: forwards` que anima `transform` é proibido

`src/app/estilos-sem-transform-fixado.conformidade.spec.ts`.

O fill para frente deixa `transform: translateY(0)` aplicado, e **transform ≠ `none` faz o elemento
virar containing block de todo `position: fixed` descendente**: o modal passa a se posicionar contra
o card, não contra a viewport.

Sintoma real: *"clico em buscar, a tela é sobreposta, mas tenho que rolar até o topo para ver as
opções"*. Correção: `backwards`. Há allowlist de poucos caminhos para componentes que **são** o
overlay (painel do assistente do kit, modal de preferências, menu de ação, `_view-transitions.scss`).

## Botão flutuante: o respiro é global, em `body:has(.assistant-fab)`

Um botão flutuante fixo no canto inferior direito (um assistente, um chat de suporte) cobre a
paginação e os botões de rodapé. O fim do conteúdo precisa rolar para **acima** dele, e isso se
escreve na folha global:

```scss
/* frontend/src/_shared-components.scss */
body:has(.assistant-fab) .app-shell__main {
  padding-bottom: calc(3rem + 1.35rem * 2);
}
```

O botão mora num componente do kit, diferente do casco que tem o `.app-shell__main`. Por isso a
regra é global e o seletor parte do `body`: `:host:has(...)` no SCSS do casco não funciona com o
encapsulamento emulado. A regra só vale com o botão montado. `:global(...)` no componente continua
proibido (ver acima).

## A lib `@app/ui` resolve por fonte em dev

```jsonc
// tsconfig.json
"@app/ui": [
  "./projects/ui/src/public-api.ts",
  "./dist/ui"
]
```

O `package.json` declara `"@app/ui": "file:dist/ui"`, mas o TypeScript resolve **o fonte primeiro**:
por isso `dist/` nem precisa existir num worktree novo e o vitest funciona mesmo assim.

**Se mexeu em `projects/ui/`, rode `npm run build:lib` antes** do build de produção, senão o AOT
valida contra um `dist` velho ou ausente. Ver [05-build-e-testes.md](05-build-e-testes.md).
