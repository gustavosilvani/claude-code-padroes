# Padrões de Frontend

Documento normativo do app Angular em `frontend/`, com a lib própria `@app/ui` em
`projects/ui/`. Requer uma versão LTS atual do Node (ajuste ao seu `engines`).

Cada seção vive num arquivo próprio, com **bloco de código real** e o caminho do arquivo de origem.
Os exemplos usam um SaaS multi-tenant de pedidos (`Empresa`, `Cliente`, `Produto`, `Pedido`,
`ItemDoPedido`, `Fatura`, `Pagamento`). Troque pelos nomes do seu domínio e **meça os números do
seu repositório**: onde o texto cita uma contagem, ela é uma pergunta para você responder com
`grep`, não um dado.

| # | Arquivo | Cobre |
|---|---|---|
| 1 | [01-componente.md](padroes-frontend/01-componente.md) | componente canônico, standalone/OnPush/`inject()`, signals vs decorators, `rxResource` + `hasValue()`, control flow novo, por que não renomear os arquivos |
| 2 | [02-ui-kit.md](padroes-frontend/02-ui-kit.md) | catálogo `@app/ui` por uso, `ui-dialog` como casco de modal, tabela+paginação+`createPagedListState`, `ui-form-actions`, `ConfirmDialogService`, `UiToastService`, aceite de documento legal com leitura até o fim, `ui-grid-actions`, evento de componente do kit, atalhos de teclado, a catraca "kit único" |
| 3 | [03-estilo.md](padroes-frontend/03-estilo.md) | SCSS + Bootstrap (**sem Tailwind**), tokens `--app-*`, as duas conformidades de estilo, botão flutuante e respiro do conteúdo, resolução da lib |
| 4 | [04-http-e-rotas.md](padroes-frontend/04-http-e-rotas.md) | `ApiService`, base URL, interceptors, **Problem Details** e o lint que bloqueia leitura crua, tipagem de DTO, lazy routes, guards, portais |
| 5 | [05-build-e-testes.md](padroes-frontend/05-build-e-testes.md) | build AOT como único gate de tipo, Vitest, TestBed + `HttpTestingController`, nomes de teste, helpers |
| 6 | [06-conformidade.md](padroes-frontend/06-conformidade.md) | os specs que varrem o fonte, o comando que roda todos antes do push, o padrão de exceção assinada, a lacuna conhecida |
| 7 | [07-navegacao.md](padroes-frontend/07-navegacao.md) | onde uma tela nova mora (menu, dentro de outra, hub), limite de itens e grupos, alcance, paridade, badges, módulo fora do plano, busca Ctrl+K e breadcrumbs do mesmo modelo |
| 8 | [08-aplicativo.md](padroes-frontend/08-aplicativo.md) | o aplicativo móvel (`mobile/`), quando existir, como segundo cliente: tokens e cliente da API de fonte única, tela sem regra, a conformidade do app |
| 9 | [09-arquetipos-de-tela.md](padroes-frontend/09-arquetipos-de-tela.md) | os arquétipos de tela (listagem, solicitação em passos, grade de lote, cadastro, configuração, detalhe), a tela de referência de cada um, a composição obrigatória, o que é proibido, a catraca de arquétipo e os padrões transversais (decisões dentro da tela, estados de falha e vazio, links com filtro) |

## Os números que resumem o app (meça os seus)

| | Como medir |
|---|---|
| Componentes standalone e OnPush | `grep -rL "ChangeDetectionStrategy.OnPush" src --include=*.component.ts` deve voltar vazio |
| Control flow legado (`*ngIf`/`*ngFor`) | zero; a migração é completa |
| Testes com nome em português | `grep -rhoE "\bit\('[^']+" src` e conte |
| Chamadas sem o prefixo de versão da API | uma contagem que só deve cair |

## Como ler os avisos

Um bloco marcado **⚠️** registra onde o código diverge da regra escrita, para você não copiar o
legado achando que é padrão. A regra vale para **código novo e para o arquivo que você já está
tocando**; nenhum aviso é mandato de refactor (Golden Rule 3).

Os maiores gaps costumam ser a adoção parcial de `ui-form-actions` nos formulários e a borda dos
componentes (`@Input`/`@Output`) ainda em decorator.

## Antes de mexer em UI

1. Abra a tela de referência do arquétipo ([09-arquetipos-de-tela.md](padroes-frontend/09-arquetipos-de-tela.md)): a composição se copia, não se inventa.
2. Procure no catálogo `@app/ui` antes de escrever markup novo.
3. Para auditoria de qualidade visual, use uma skill de design (por exemplo `/impeccable`), se você tiver uma.
