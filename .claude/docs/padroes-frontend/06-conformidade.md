# 6. Testes de conformidade do frontend

> Parte de [PADROES-FRONTEND.md](../PADROES-FRONTEND.md). Os nomes abaixo são exemplos de como organizar;
> adapte aos módulos e ao kit do seu projeto.

Estes specs varrem o **fonte** (`readFileSync`) e reprovam o build. São o equivalente frontend dos
testes de arquitetura do backend: regra escrita em texto depende de quem lembra dela; regra em teste
não depende de ninguém.

| Spec | O que trava |
|---|---|
| `estilos-sem-global.conformidade.spec.ts` | `:global(...)` em qualquer SCSS — o Angular compila para um seletor que nunca casa, com sintoma zero |
| `estilos-sem-transform-fixado.conformidade.spec.ts` | `animation-fill-mode: forwards\|both` em keyframe que anima `transform` — o transform residual vira containing block e quebra todo overlay `position: fixed` descendente |
| `core/ajuda-campo/ajuda-campo-cobertura.conformidade.spec.ts` | cobertura de ajuda de campo: rótulo de wizard tem a diretiva de ajuda; `input/select/textarea` com `aria-label` idem; `<ui-form-field>` dos cadastros tem `ajudaCampo`; código usado ⊆ declarado; declarado ⊆ usado; sem duplicata entre módulos |
| `core/services/telemetria-de-comportamento.conformity.spec.ts` | só o serviço de telemetria importa o SDK de analytics; `identify` nunca carrega nome/e-mail; a CSP do proxy libera os domínios; init guardada por sessão |
| `core/services/papel-nao-responde-por-portal.conformity.spec.ts` | arquivo novo não decide por papel onde o portal já decide; toda pergunta de papel assinada tem motivo; sem assinatura órfã |
| `core/services/leitura-de-recurso-nao-lanca.conformity.spec.ts` | toda tela protege a leitura de `resource` com `hasValue()` ou `catchError`; nenhuma expõe `value()` cru (ele lança quando o recurso está em erro); tratamento próprio assinado. Varre o app e os demais aplicativos |
| `modules/portal-cliente/portal-reusa-telas-do-backoffice.conformity.spec.ts` | nenhum `loadComponent` do portal aponta para componente próprio fora das telas exclusivas; cadastros compartilhados consomem a árvore do módulo |
| `shared/forms/assistente-usa-gate-de-passo.conformity.spec.ts` | assistente (posição de passo + método de avanço) não consulta o gate por conta própria — passa por `executarGateDePasso`. Descobre por forma, não por lista; âncora de universo não-vazio impede verde por ausência |
| `shared/conformidade/ui-kit-sem-duplicata.conformity.spec.ts` | catraca sobre o que o `@app/ui` já resolve — badge próprio ou do Bootstrap, alerta/spinner/vazio artesanal, filtro de chip com `<select>`, rodapé de passo manual, `navigator.clipboard` fora do kit, segundo `NotificationService`, token `--app-*` fora do kit, hex no kit, tela de entrada fora do componente do kit. Varre o app e os demais aplicativos. Baseline só encolhe (há um script `--baseline` no scanner) |
| `core/services/navegacao-regras.conformity.spec.ts` | ≤6 itens por grupo e ≤5 grupos por portal, ids únicos, toda rota folha alcançável (menu, hub, `rotasRelacionadas`, ação da busca, detalhe) ou listada com o caminho, paridade entre portais, rótulo em todo segmento. Ver [07-navegacao.md](07-navegacao.md) |
| `shared/conformidade/destino-de-tela-existe.conformity.spec.ts` | todo destino da tabela `core/navegacao/destinos-de-tela.ts`, nos dois portais, casa com uma rota da árvore (`:id` como segmento) — um curinga `**` engole o erro e leva ao dashboard. Piso de destinos e de rotas, amostra plantada de destino inexistente |
| `shared/conformidade/destino-de-tela-so-pelo-modulo.conformity.spec.ts` | tela montada nos dois portais não escreve literal de rota de portal nem de topo do backoffice como destino; sai de `ModuloBasePathService.destino()`. Baseline zero, dispensas por trecho nominal com motivo (a obsoleta reprova, a lista só encolhe); piso e amostra plantada |
| `shared/conformidade/arquetipo-de-tela.conformity.spec.ts` | composição: assistente (`ui-wizard-steps`) fora de `ui-form-page`, com `ui-page-header`, `ui-step-footer` e coluna `.ui-wizard-sidebar`; `ui-form-page` só em cadastro; listagem sem KPI no topo, sem card em volta da tabela, abas acima da toolbar e filtros dentro dela; detalhe de documento no `ui-detail-shell`. Baseline com motivo por linha que só encolhe (a órfã reprova), e as telas de referência passam limpas. Ver [09-arquetipos-de-tela.md](09-arquetipos-de-tela.md) |
| `shared/conformidade/campo-de-data-do-kit.conformity.spec.ts` | `<input>` nativo de `date`, `datetime-local`, `month`, `week` ou `time`, no app e no kit, só dentro dos componentes de data do kit. Sem baseline. Pisos dos donos e dos usos, e sabotagem no spec |
| `shared/conformidade/icone-so-do-kit.conformity.spec.ts` | ícone é `<ui-icon name="…">` com nome do catálogo `IconName`. Glifo de pacote de ícones solto, a classe `bi` (em template, `.ts`, `.scss` e spec) e o pacote de ícones em `angular.json`/`package.json` reprovam, sem baseline. Faltou desenho: entra em `ICON_PATHS` |
| `shared/conformidade/select-nao-e-entidade.conformity.spec.ts` | `<select>` nativo cujo controle (`formControlName`/`id`/`name`/`ngModel`/`[value]`) nomeia cliente, produto, fornecedor, empresa ou outra entidade de cadastro usa `ui-search-select`. Lista fixa (UF, tipo, categoria, enum) passa. Baseline com teto por arquivo e motivo, só encolhe; piso de templates e sabotagem no spec |
| `shared/conformidade/estilo-de-tela-sem-escape.conformity.spec.ts` | `::ng-deep` e `!important` em `.scss`/`.css` e cor hex literal em `.ts`, no app e nos demais aplicativos, fora do kit e de arquivos de tema/tokens. Baseline: teto por arquivo com motivo, só encolhe, arquivo novo nunca entra; piso e sabotagem no spec |
| `shared/conformidade/componente-no-padrao.conformity.spec.ts` | todo `*.component.ts` tem `ChangeDetectionStrategy.OnPush`, sem `standalone: false` nem `@NgModule`; nenhum `.html` usa `*ngIf`/`*ngFor`/`*ngSwitch` (`ngModel` é permitido). Baseline vazia; piso e sabotagem no spec |
| `shared/conformidade/link-cru.conformity.spec.ts` | tela logada não tem link cru: toda `<a>` de `modules/` e `shared/` veste `uiButton` — ação isolada `secondary` + `outline`, dentro de frase `secondary` + `ghost`. Exceções com motivo por pasta, por classe do kit e por cartão; exceção órfã reprova. Piso de templates e de âncoras, sabotagem |
| `shared/conformidade/form-sem-submit-duplo.conformity.spec.ts` | nenhum template liga `(ngSubmit)` e `(submitClick)` do `ui-form-actions` ao mesmo tempo — um clique gravava duas vezes. Dentro de `<form>` o salvar vem do `ngSubmit` |
| `shared/conformidade/padroes-das-telas-dos-produtos.conformity.spec.ts` | (se há mais de um aplicativo no ecossistema) a mesma régua de tela em todos: `ui-page-header`, sem `<h1>`, sem respiro de página, sem selo à mão (`.selo`, `.badge`, `*-badge`), `ui-read-state` quando há `recurso.isLoading()`. Piso de telas por aplicativo e sabotagem por regra |
| `shared/conformidade/produtos-consomem-so-o-kit.conformity.spec.ts` | aplicativo satélite não importa arquivo do app principal, não usa `!important` nem token `--app-*` que o kit não define, e **não repete trecho de outro aplicativo** (janela de 8 linhas significativas). Dispensa de clone por par com motivo, e trava de assinatura órfã |
| `shared/conformidade/evento-de-componente-do-kit-existe.conformity.spec.ts` | `(evento)` ligado num `app-*` é saída declarada do componente (`output`, `outputFromObservable`, `model` → `<nome>Change`, `@Output`) ou evento nativo da lista. O Angular trata `(clicked)` como evento do DOM que nunca dispara: botões ficam mortos sem erro nenhum. Varre `src/app` e `projects`; sem exceção. Ver [02-ui-kit.md](02-ui-kit.md) |
| `core/services/acao-passa-pelo-module.conformity.spec.ts` | `subscribe({` cru em `*.component.ts` reprova; ação passa pelo `AcaoAssincrona`. Lista `PENDENTE_DE_MIGRACAO` com um motivo por arquivo que nomeia os membros crus; entrada órfã ou motivo desatualizado reprova; stream de infraestrutura é ignorado. Ver [01-componente.md](01-componente.md) |
| `modules/portal-cliente/minha-assinatura/minha-assinatura-nao-decide-regra.conformity.spec.ts` | tela de assinatura apresenta o que o servidor decidiu. Reprova `Date.now()`, `new Date()` sem argumento, limiar de cota literal, cálculo de crédito ÷ preço na tela e oferta de planos decidida pela tela. Teto de exceção assinada: zero |

**A tabela acima é a lista dos principais, não o universo.** Os specs de conformidade
(`*.conformity.spec.ts` e `*.conformidade.spec.ts`) moram em `shared/conformidade/` quando são
transversais e **ao lado do código que guardam** quando são de um módulo (`core/services/`,
`modules/**`, `projects/**`). Uma pasta só não basta.

**Antes do push, rode todas as pastas de conformidade**, a partir de `frontend/`:

```bash
npx vitest run conformity conformidade
```

Os dois filtros casam pelo nome do arquivo e pegam as duas grafias. Rodar só `shared/conformidade/`
deixa de fora os que moram ao lado do código.

As raízes dos aplicativos e os pisos anti-cegueira moram num arquivo único
(`shared/conformidade/raizes-de-produto.ts`: `RAIZ_DO_APP`, `RAIZES_DE_PRODUTO`). Os specs que varrem o
app e os satélites (`leitura-de-recurso-nao-lanca`, `form-sem-submit-duplo`, `par-rotulo-controle-tem-dono`,
`mensagem-de-erro-de-campo-aparece`, `tela-nao-expoe-arquitetura`) usam esse arquivo, com piso por raiz.

## O padrão de exceção assinada

Os guardrails que aceitam exceção exigem **motivo escrito por entrada**, mais uma trava contra
**assinatura órfã** (entrada que já não corresponde a nada no código).

É o mesmo contrato do backend: guardrail com lista de exceção sem justificativa por item deixa de ser
revisável. Se você precisa entrar numa dessas listas, escreva por quê — o teste reprova sem isso, e a
próxima pessoa vai ler a sua linha.

Todo spec de conformidade novo leva três coisas, para não passar verde por cegueira:

1. **piso**: o universo varrido não é vazio (`expect(arquivos.length).toBeGreaterThan(N)`);
2. **sabotagem**: um trecho plantado que a regra tem de reprovar;
3. **baseline que só encolhe**, quando já existe débito: violação nova reprova, tela corrigida sai da
   lista no mesmo commit.

## A lacuna comum

Costuma faltar teste para os padrões de **componente** — standalone, OnPush, signals, `inject()`,
prefixo do seletor, control flow novo —, que ficam em convenção sustentada em revisão. Se um deles
regredir, nada avisa. É o candidato óbvio a virar spec de conformidade (o `componente-no-padrao` acima
é a forma): regra de arquitetura nova nasce como teste.

O `assistente-usa-gate-de-passo` valida um padrão de *fluxo*, não de componente: garante que um
assistente novo consulte o gate pelo caminho compartilhado em vez de reimplementar o sequenciamento
(reentrância → prontidão → consulta → veredito) e voltar a tratar `consultado: false` como "liberado".

## Duas travas que só deixam o débito encolher

**1. Ação passa pelo `AcaoAssincrona`: lista com teto congelado.**
`acao-passa-pelo-module.conformity.spec.ts` barra `subscribe({` cru em `*.component.ts`. Se a lista
`PENDENTE_DE_MIGRACAO` aceita tela nova, basta acrescentar a linha e a regra morre. Por isso um
`TETO_CONGELADO` guarda os arquivos que podiam estar na lista no dia em que a trava entrou: chave fora
dele reprova, e entrada sem violação também (limpeza forçada). Tela nova migra no primeiro commit; não
se acrescenta chave ao teto. O detector pega `subscribe(` + quebra de linha + `{`. Fora do alcance:
`subscribe(next => ...)` posicional, quase todo de stream; o ESLint `no-restricted-syntax` de erro cru é
a rede para o lado `error`.

**2. Lint.**
- **Erro cru:** `eslint.config.mjs` barra `<obj>.error.detail`, `<obj>.error.error` e variantes com `?.`
  (envelope `{ error: msg }` do controller). `extrairMensagemErro` lê esses envelopes na ordem certa.
- **Template (`@angular-eslint/template` recommended + accessibility)** em todo `.html` de `src` e
  `projects/*`, também nos `lintFilePatterns` do `angular.json`. O débito vive em
  `eslint-legacy-template-a11y.json` (por regra, os `.html` que ainda violam). O `ng lint` **não aplica**
  o `eslint-suppressions.json` do ESLint 9.24+ (supressão em massa é recurso da CLI `eslint`, não da API
  que o builder usa), por isso o baseline é por par regra+arquivo. Limite assumido: granularidade de
  arquivo, não de contagem — violação nova de uma regra num arquivo que já a violava passa.
  - Corrigiu um template? `node tools/gerar-legado-template.mjs --podar` tira o par do JSON.
  - Violação nova (arquivo novo ou regra nova no arquivo) falha o `ng lint`; o baseline não cresce.
  - Template que o parser do angular-eslint ainda não lê (sintaxe nova do Angular) entra em
    `naoParseavel` e sai da lista quando o parser atualizar.
