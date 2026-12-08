# 2. UI kit `@app/ui`

> Parte de [PADROES-FRONTEND.md](../PADROES-FRONTEND.md).

**Kit único do ecossistema.** O app principal e qualquer outro produto Angular do repositório (um
console de administração, uma lib de domínio compartilhada) usam **só** `@app/ui` para UI:
componente, tema, tokens, toast e confirmação. Componente genérico escrito dentro de um app é dívida:
nasce no kit. Uma catraca de conformidade (`src/app/shared/conformidade/ui-kit-sem-duplicata.conformity.spec.ts`)
impede o retrocesso (ver [Catraca](#catraca-kit-único)).

A lib vive em `projects/ui/` e exporta tudo por `src/public-api.ts`. Seletores do kit usam o prefixo
`ui-`; os do app, `app-`. Antes de escrever markup novo, procure aqui, e audite uma tela parecida.

## Catálogo

Os exemplos usam o domínio de pedidos. O catálogo é o ponto de partida: seu kit terá os seus
componentes, mas o **agrupamento por uso** vale para qualquer um.

| Grupo | Seletor | Serve para |
|---|---|---|
| Base | `ui-button` · `[uiButton]` · `ui-button-group` | botão do design system; a diretiva veste `<a>`/`<label>`. Não há variante `link`: toda `<a>` de tela é `<a uiButton>` (catraca `link-cru`), dentro de frase `secondary` + `ghost` |
| Base | `ui-icon` | ícone tipado (`IconName`) |
| Base | `ui-avatar` | iniciais (`nome` ou `iniciais`), `tamanho` `sm`/`md`, `tom` `neutro`/`primario`; decorativo |
| Tabela | `ui-table` | scroll + borda + overlay de loading; estiliza `th[scope=row]` |
| Form | `ui-form-field` | label + controle + erro/aviso/dica, `for`/`aria-*` ligados |
| Form | `ui-form-actions` · `ui-form-page` | rodapé Voltar + Salvar (`[cancelRoute]="null"` troca o link por botão que emite `(cancelar)`) · casca de formulário |
| Form | `ui-search-select` · `ui-switch` · `ui-checkbox` · `ui-upload-area` · `ui-documento-input` | select com busca (entidade usa este, `select` nativo só para lista fixa) · toggle · caixa de marcação · upload (soltar, aceitar e tamanho são do kit) · CPF/CNPJ |
| Form | `ui-data-hora` | data **e hora** (`datetime-local`) num fuso fixo, `ControlValueAccessor` de `yyyy-MM-ddTHH:mm`, sem hora sugerida; funções puras convertem de e para o instante com offset que a API pede. Todo campo de data e hora do produto (catraca `campo-de-data-do-kit`) |
| Form | `ui-data` | **dia** sem hora (`yyyy-MM-dd`), `ControlValueAccessor`: digitável no campo nativo e com o calendário do kit (tokens do tema). `min`/`max` desabilitam os dias fora; teclado de grade (setas, PageUp/PageDown, Home/End, Esc). `[compacto]` é o tamanho `form-control-sm`, para filtros e diálogos densos. Todo campo de dia do produto (mesma catraca) |
| Form | `[uiFieldHelp]` · `ui-field-help` | ajuda de campo, via `ui-form-field [ajudaCampo]` |
| Modal | **`ui-dialog`** · `ui-confirm-dialog` · `ui-confirm-host` | casco de modal/gaveta · confirmação · host do `UiConfirmService` |
| Detalhe | `ui-detail-shell` | "Ver detalhes" de um registro (gaveta `size="drawer"` ou página); o slot `[detalheNavegacao]` fica no lugar das abas |
| Detalhe | `ui-field-list` + `ui-field` | grade rótulo/valor (`[colunas]`, `mono`, `copiavel`, `largo`) |
| Detalhe | `ui-copy-button` · `ui-copy-field` | único ponto que escreve na área de transferência |
| Detalhe | `ui-documentos-vinculados` + `ui-documento-vinculado` | documento vinculado (Fatura, Pagamento) no detalhe de outro (Pedido): tipo, número mono, `detalhe`, status por `statusTom`/`statusRotulo` (chip), "Ver" por `destino`/`parametros` com `aria-label` do documento e `(navegar)`; `vazio` + ação projetada na mesma grade; o que não cabe na linha entra com `uiVinculadoRodape`, na largura toda embaixo. Na gaveta, lista no lugar de tabela: tabela larga corta o conteúdo |
| Pagamento | `ui-pagamento-pix` | pagamento por QR Code: imagem, "copia e cola" com `ui-copy-button`, validade, status `aguardando` → `confirmado`/`encerrado` e link do gateway como alternativa. Só apresenta: emite `(verificar)` a cada `intervaloMs` (`0` desliga) enquanto aguarda, e para ao confirmar, encerrar ou sair da tela |
| Legal | `ui-documento-legal` | documento legal em markdown seguro: leitura confortável, caixa de aceite com `(chegouAoFim)`, imprimir |
| Lista | `ui-list-toolbar` · `ui-list-pagination` | busca (`[pesquisavel]`) + contador + refresh · paginação |
| Lista | `ui-barra-de-selecao` | barra de ação em lote: sticky ao pé do conteúdo (colocar no fim da tela, depois da paginação, e o último item não é coberto), `role="region"` com `label`, contagem anunciada em `aria-live="polite"`, `singular`/`plural`, "Limpar seleção" (`(limpar)`), ações em `[uiBarraAcoes]`; some com `quantidade` 0 |
| Lista | `ui-lista-clicavel` | lista curta de botões-linha (`UiItemClicavel`: id, titulo, meta), `(selecionar)`, alvo de 44px |
| Filtro | `ui-filter-chip` · `ui-filter-select` · `ui-filter-multi` · `ui-filter-periodo` | chip cru · chip com lista (busca acima de 8 opções) · chip de caixas (`UiOpcao`) · chip De/Até que fala dia de calendário `yyyy-MM-dd` (nunca `Date`), com `rotuloDoPeriodo` |
| Filtro | `ui-chip-select` | `<select>` nativo com cara de chip que **aplica na escolha** (sem Limpar/Aplicar): trocar de fila, de módulo, de tipo. `rotulo` vira `aria-label`; "todos" é opção com `valor: ''`; ativo quando `valor` ≠ `''` |
| Estado | `ui-loading-spinner` · `ui-empty-state` · `ui-skeleton` · `ui-alert-strip` | carregando, vazio, esqueleto, faixa de alerta |
| Estado | `ui-read-state` | carregando/falhou/vazio de uma leitura; conteúdo só com dado |
| Estado | `ui-reenviar-link` | "Não recebeu? Reenviar link": espera de 60s com contagem, teto de pedidos e aviso; a tela só faz a chamada (`(reenviar)`) e escreve `[aviso]` |
| Estado | `ui-lista-de-pendencias` | pendências que impedem uma ação (por exemplo, emitir a Fatura), uma por linha: nome, problema curto, dica opcional e a ação à direita (`href` abre em nova aba; sem ele emite `(acionar)`); grupos com título, resumo e ação de grupo; `rotuloVerificar` + `(verificar)` para reconsultar |
| Estado | `ui-progress-bar` | barra de 4px: `percentual` (0–100, limitado), `tom` (`UiStatusTone`), `rotulo` (sem ele é decorativa, `aria-hidden`), `inline` (84px ao lado do número) |
| Status | **`ui-status-chip`** · `ui-status-badge` | primitiva de estado (`tone`) · catálogo `UiStatus` |
| Feedback | `ui-toast-stack` | pilha de avisos; sem `[toasts]`, desenha o `UiToastService` |
| KPI | `ui-kpi-card` · `ui-sparkline` · `ui-kpi-grid` | card de indicador (`[interativo]` vira filtro) · minigráfico · grade dos cards: `auto-fit`, coluna mínima `minimo`, uma coluna no telefone |
| Layout | `ui-card` · `ui-page-header` · `ui-breadcrumbs` | cartão (`[uiCardBody][flush]` sem respiro; `h2`–`h4` no `[uiCardHead]` com a tipografia do slot; `[uiCardNote]` dentro da cabeça é a nota de apoio) · cabeçalho de página · trilha |
| Layout | `ui-secao-recolhivel` | seção com título que abre e fecha, fechada por padrão, sobre `<details>` |
| Layout | `ui-section-title` | título de seção de formulário, com ícone e dica opcionais |
| Grid | `ui-grid-actions` · `ui-action-menu` | ações de linha (rótulos configuráveis) · menu ancorado |
| Nav | `ui-tabs` · `ui-segmented-control` | abas (`TabItem.tom` `danger`/`warning` pinta só a contagem; o rótulo continua dizendo o motivo) · alternador |
| Assistente | `ui-wizard-steps` + `ui-step-footer` · `ui-checklist` | passos + rodapé Voltar / Passo N de M / Avançar · primeiros passos |
| Hub | `ui-catalog-hub` | catálogo em cards com busca e categorias (Cadastros, Relatórios) |
| Casca | `ui-navbar` · `ui-user-menu` · `ui-login-layout` | barra superior (a busca é o gatilho da paleta de comandos) · menu do usuário · casca da tela de login |
| Casca | `ui-barra-lateral` · `ui-nav-lateral` · `ui-paleta-de-comandos` | barra lateral (marca → início, menu, empresa no rodapé; gaveta abaixo de 992px) · corpo do menu · paleta Ctrl/Cmd+K (`ProvedorDaPaleta`) |
| Casca | `[uiAtalhos]` · `ui-atalhos-ajuda` | atalhos de teclado da tela sobre o `UiAtalhosService` (abaixo); a ajuda lista os escopos ativos, abre por `?`, fecha por `Esc` devolvendo o foco |
| Casca | `ui-preferencias-visuais` | painel de preferências (tema, destaque, densidade, acessibilidade, restaurar); só apresentação: quem grava é o produto |
| Casca | `ui-meu-perfil` · `ui-trocar-senha` | casca do Meu perfil (pessoa, abas, conteúdo e rodapé projetados) · troca de senha com a política do kit, emite `salvar` |
| Charts | `ui-combo-chart` · `ui-donut-chart` | gráficos |
| Timeline | `ui-timeline` | linhas do tempo |
| Etapas | `ui-trilha-de-etapas` | etapas de um processo (`UiEtapaDaTrilha`: chave, nome, status, motivo; por exemplo, o ciclo do Pedido: criado, pago, enviado, entregue): `compacto` é a fileira de bolinhas do card, só leitura; `grande` é o stepper clicável (`selecionada`, `(selecionar)`). `aria-current="step"` na atual, nome acessível com a situação, motivo no `title` |

**Serviços e utilitários:** `UiToastService` (`sucesso/erro/aviso/info`, `dispensar`, `limpar`),
`UiConfirmService` (`confirmar` → `Promise<boolean>`, `confirmarComMotivo` →
`Promise<string | null>`), validadores e formatadores puros de documento (`validarCnpj`,
`validarCpf`, `validarDocumentoPessoa`, `formatarDocumentoPessoa`, `mascaraDeCpfEmDigitacao`,
`mascararDocumento`), `timeSpanEmMs`, `dataHoraCurta` ("26/10, 14:05"), `tamanhoLegivel` ("300 B",
"512 KB", "1,5 MB"), a política de senha (`TAMANHO_MINIMO_DE_SENHA`, `REGRA_DE_SENHA`) e
`confirmacaoDeSenhaConfere(nova, confirmacao)`. Se o app tinha uma cópia de algum validador,
escreva um spec de equivalência contra a do kit antes de apagar a cópia.

**Documento com dígito verificador: o cliente evita, o servidor recusa.** O validador do kit
recusa tamanho errado e sequência repetida, e o backend aplica o dígito verificador de novo, com a
mesma mensagem. O campo pede só dígitos: `inputmode="numeric"`, `maxlength` e placeholder que diz
quantos.

### Utilitários que moram no kit

- **Leitor de erro da API** (`lib/problem-details.util.ts`): `extrairMensagemErro`,
  `extrairErrosValidacao`, `temCodigoErro`, `extrairCorrelationId`, `ehSessaoExpirada`,
  `aplicarErrosNoForm`, `MENSAGEM_ERRO_FALLBACK`. Lê Problem Details e os envelopes que as outras
  APIs do ecossistema devolvem (`{ message, errors }`, `{ erro }`). Importe de `@app/ui`; não
  mantenha cópia no app.
- **Arquivo aceito** (`lib/arquivo-aceito.util.ts`): `motivoDeRecusa(file, { accept, maxBytes, naoVazio })`
  devolve `'vazio' | 'tipo' | 'tamanho' | null`, nessa ordem; `arquivoAceito` é o mesmo predicado em
  booleano, para quem usa `<input type="file">` cru.
- **Aparência da pessoa** (`lib/aparencia/`): `PreferenciasDeAparencia`, `APARENCIA_PADRAO`,
  `aplicarAparencia(raiz, p, { marcaPadrao? })` (único escritor de `data-theme`, `data-density`,
  `data-reduced-motion`, `--app-primary` e `--app-primary-hover`), `lerAparenciaLocal` /
  `gravarAparenciaLocal` (preservam campo desconhecido), `CORES_DE_DESTAQUE` / `hoverDoDestaque`
  (a cartela que o servidor valida) e `criarFilaDeGravacao` (gravações parciais em série).

## Estado: `ui-status-chip` é a primitiva; `UiStatus` está congelado

Tons (`UiStatusTone`): `neutral` · `info` · `warning` · `success` · `danger` · `primary` · `muted`.
Texto sempre no token `--app-*-text` (contraste 4,5:1 sobre o fundo tintado); `[dot]` e `[icone]`
acompanham o rótulo, nunca o substituem (WCAG 1.4.1).

```html
<ui-status-chip label="Aguardando pagamento" tone="warning" />
<ui-status-chip label="Bloqueado" tone="muted" icone="lock" />
```

`ui-status-badge` mantém a API (`status: UiStatus`, `label`, `customClass`) e **renderiza o chip**
pelo mapa `tomDoStatus`; as classes `.ui-badge` e `.ui-badge--<status>` continuam no elemento para
quem já as seleciona. **`UiStatus` não ganha membro novo:** estado novo entra como `tone`.

**Badge de estado feito à mão é bloqueado (`NO_BADGE_LOCAL`, `NO_APP_BADGE`, `NO_BS_BADGE`).**
Classe local `*-badge`, `ui-badge*` ou `badge` do Bootstrap, em template, em literal de `.ts` ou
definida no `.scss`, reprova a catraca `ui-kit-sem-duplicata`; a tela usa o chip, com o tom que
descreve o estado. Onde duas categorias só diferiam por matiz, o tom existente e o rótulo as
distinguem; tom categórico novo é decisão do kit, não da tela. Exceções nominais, cada uma com o
motivo em `BADGE_PERMITIDO_FORA_DO_KIT` (`shared/utils/ui-kit-scanner.js`): por exemplo o contador
numérico do menu e a página de styleguide. `ui-badge*` (classe do próprio kit) não é badge à mão.

## Tema: mora no kit

Tokens `--app-*`, `@font-face`, overrides do Bootstrap e a transição de rota vivem em
`projects/ui/src/lib/styles/` e são publicados em `dist/ui/styles/`:

| Entrada | Conteúdo |
|---|---|
| `@app/ui/styles/tokens` | `--app-*` (claro/escuro/alto contraste): a única definição do ecossistema |
| `@app/ui/styles/fonts` | `@font-face` (arquivos servidos em `/fonts`) |
| `@app/ui/styles/bootstrap` | a lista curada de parciais do Bootstrap 5.3 (a única); `@import` **primeiro** |
| `@app/ui/styles/theme` | `bootstrap-theme` + `listagem` + `view-transitions`; `@import` **depois** do Bootstrap (faz `@extend`) |
| `@app/ui/styles/listagem` | vocabulário de listagem: `ui-table__strong`, `ui-row-actions`, `ui-action-btn`, `ui-table__check`, `app-table-text-sm/-xs`, `ui-check`, `app-td-muted` |

Dentro do repositório, `angular.json` tem o load-path `projects`, então app e demais produtos
importam `ui/src/lib/styles/<entrada>` (sempre o fonte, nunca um `dist` velho). Fora dele,
`@use 'pkg:@app/ui/styles/tokens'`. Os arquivos antigos do app (`_design-tokens.scss`, `_fonts.scss`,
`_bootstrap-theme.scss`, `_view-transitions.scss`) viram `@forward`/`@import` para o kit, e o caminho
antigo continua válido. Definir `--app-*:` fora de `lib/styles` é bloqueado pela catraca
(`TOKENS_SO_NO_KIT`), e o kit não usa cor fixa nos componentes (`KIT_SEM_HEX`).

## Receitas: o kit é a fonte

A forma, a tipografia, a marca, os tons e os estados dos componentes que o aplicativo móvel também
tem (chip, botão, campo, cartão, interruptor, estado vazio, cabeçalho, faixa de erro, ícone, texto)
podem ser transcritos para `packages/tokens/src/receitas.json`: **o kit decide e o app segue**. O
SCSS do kit continua escrito à mão; um spec (`receitas.spec.ts`) lê o componente como texto e reprova
a receita que divergir dele, nomeando componente e propriedade. Mudou a forma de um desses
componentes? Atualize a receita no mesmo diff. Sem aplicativo móvel, pule esta seção.

## Contratos de componente que valem a pena copiar

Cada item é um contrato que já deu bug quando ficou implícito. Registre os do seu kit na mesma
forma.

- `ui-button`: `aria-label` estático no host vai para o `<button>` interno e sai do host;
  `[ariaLabel]` tem precedência.
- `ui-form-field`: soma seus ids ao `aria-describedby` que o controle já trazia; não substitui.
- Largura de campo: classes `ui-campo--curto|medio|longo|extenso` (max-width de 8/15/22/32rem só em
  md+) na coluna `col-12` do campo, escolhidas pelo `maxlength` do validador; no celular o campo
  ocupa a linha.
- `ui-dialog`: `size="drawer"` = gaveta na borda final, largura `var(--ui-drawer-w, min(640px, 100vw))`.
  `[modal]="false"` = gaveta lateral que convive com a tela: sem véu, sem prender o foco (Tab sai, a
  página atrás segue clicável), `aria-modal="false"`, Esc com o foco dentro fecha e devolve o foco a
  quem abriu; topo em `var(--ui-drawer-top, 0px)` (o app deixa o cabeçalho visível).
- `ui-filter-chip`: sem `[aberto]` controla a si mesmo; com ou sem, **um aberto por vez** é do kit
  (os controlados recebem `fechar`): a tela não precisa de signal `chipAberto`.
  `[aplicarDesabilitado]`: rascunho inválido, Aplicar desabilitado **e** o Enter do campo não aplica.
- `ui-confirm-dialog`: `[motivo]="{ rotulo, obrigatorio, min, max, dica }"`; `(confirmed)` emite o
  motivo aparado (ou `undefined`). Ao abrir, foco no textarea do motivo (se houver) ou no primeiro
  focável; Tab preso no diálogo; Escape cancela; ao fechar, o foco volta a quem abriu.
- `ui-kpi-card`: `[interativo]`, `[pressionado]`, `(selecionar)`: vira `role=button` com
  `aria-pressed`, Enter/Espaço e foco visível.
- `ui-grid-actions`: `[rotuloAtivar]`, `[rotuloDesativar]`, `[rotuloExcluir]`; `[rotuloContexto]` soma-se ao
  rótulo no `aria-label` de cada botão ("Desativar produto Caneta") sem mudar o texto visível.
- `ui-list-toolbar`: `[pesquisavel]="false"` esconde a busca.
- `ui-upload-area`: clicar, o botão `acao` e soltar levam ao mesmo caminho. `accept` aceita extensão,
  MIME e `tipo/*`; `maxSize` (MB) vale; `naoVazio` (padrão `true`); com `multiple=false` só vale o
  primeiro arquivo e os demais saem recusados com o motivo `excedente`; `isProcessing` bloqueia
  tudo. O arraste é interno. Saídas `(filesSelected)` (só aceitos) e `(filesRejected)`
  (`ArquivoRecusado[]`: `{ arquivo, motivo }`), emitidas nessa ordem no mesmo turno. A mensagem da
  recusa é da tela. Teclado: com `acao`, o botão; sem `acao`, a área é `role="button"` e abre com
  Enter/Espaço.
- `ui-opcao` (`UiOpcao`): `grupo?: string`: `ui-filter-select` desenha um cabeçalho de seção;
  `ui-filter-multi`, um `<fieldset>` com legenda por grupo.
- `ui-filter-periodo`: `[inicio]` `[fim]` `[rotulo]` `(aplicado)`. Entra e sai como `yyyy-MM-dd` (ou
  vazio), nunca `Date`; o texto do chip omite o ano só no ano corrente. A catraca
  `NO_FILTER_CHIP_PERIODO_A_MAO` reprova `<ui-filter-chip>` com `type="date"` dentro. Validar fim <
  início não está no componente.
- `ui-step-footer`: `[validando]` trava só o Avançar, com spinner (`aria-busy`); `[carregando]`
  (envio) trava os dois; `[mostrarAvancar]="false"` e `[mostrarPasso]="false"` escondem o botão e o
  "Passo N de M"; `data-testid="step-footer-voltar"` e `step-footer-avancar` são fixos.
- `ui-copy-button`: sem permissão de área de transferência, abre abaixo do botão o valor num campo
  somente leitura **já selecionado** ("Copie com Ctrl+C"); `(copiado)` continua só no sucesso.
- `ui-empty-state`: `icone: IconName`; `[compacto]="true"` para vazio dentro de lista curta, gaveta,
  card ou dropdown; `rotuloLimpar` + `(limpar)` para o vazio por busca ou filtro (o botão que desfaz
  o recorte, sem botão projetado à mão).
- `ui-status-chip`: `[removivel]`, `(remover)`, `[rotuloRemover]` ("x" dentro da pílula, `<button>`
  nativo, `aria-label` padrão "Remover <rótulo>"); `[mono]` para rótulo em fonte mono.
- `ui-alert-strip`: host `display:block` com margem inferior; `[rotuloDispensar]` é o nome acessível
  do "x" de `[dismissible]`.
- `ui-loading-spinner`: `[inline]="true"` para giro pequeno na linha do texto; `rotuloOculto` para
  texto só de leitor de tela.

Com isso, as regras `NO_ALERT_CRU`, `NO_SPINNER_BORDER` e `UM_NOTIFICATION_SERVICE` podem ficar em
zero.

## Documento legal: aceite com leitura até o fim

| Entrada | Uso |
|---|---|
| `[conteudo]` | o texto no subconjunto de markdown: `#`/`##`/`###`, parágrafo por linha em branco, linha simples = quebra, `**negrito**`, `*itálico*`, listas `-` e `1.`, links http(s)/mailto. **Sem HTML**: o texto vira blocos e trechos interpolados, nada de `innerHTML`; link com outro esquema fica literal |
| `[alturaMaxima]`, `(chegouAoFim)`, `[rotulo]` | caixa de rolagem (`role=region`, focável, nomeada por `rotulo`). `chegouAoFim` emite uma vez por conteúdo ao rolar até o fim (folga de 8px) ou no render, se o texto cabe inteiro. É o gate de leitura do aceite |
| `[nivelTitulo]` | `aria-level` do `#` (padrão 2); `##`/`###` descem a partir dele |
| `[linkPaginaInteira]`, `[imprimivel]` | "Abrir em página inteira" (nova aba, rota pública) e "Imprimir" (imprime só o documento: classe no `<html>` + regra `@media print`, limpa no `afterprint`) |

Regras de quem usa o `ui-documento-legal` numa tela de aceite:

- **O aceite só habilita depois de rolar cada documento até o fim.** `(chegouAoFim)` chama
  `marcarLido(id)`; `podeAceitar` exige todos os documentos lidos. A linha embaixo da caixa diz
  "Role a versão até o fim para liberar o aceite." e passa a "Você chegou ao fim desta versão.".
  Documento que cabe inteiro na caixa libera sem rolagem.
- **O documento fica aberto e legível.** Caixa visível com `alturaMaxima`, nunca recolhida em
  `<details>`, nunca em cinza ou desabilitada: quem aceita tem de poder ler o que aceita.
- **Há teste que quebra se a trava sumir** ("botão fica desabilitado até rolar o documento",
  "o clique no botão travado não chega ao POST"). Tela de aceite nova leva o mesmo par de testes.
  A trava é de interface: a validação do servidor não muda.
- **Mesmo componente em todas as telas de aceite.** Não escreva leitor de documento próprio.
- **O título diz o tipo.** O título da tela é o rótulo do tipo ("Termos de Uso") ou "Termos e
  políticas" se há mais de um; cada documento abre com `h2` de tipo e versão.
- **Reaceite (versão nova de documento já aceito):** um só texto, vindo de uma função do kit
  ("Nova versão <do documento> publicada em DD/MM/AAAA — aceite para continuar. O aceite da versão
  anterior continua registrado."). A tela não escreve texto próprio. Sem esse texto a pendência
  parece o primeiro aceite não feito, e quem assinou acha que a assinatura se perdeu.

## Checklist e Primeiros passos

`ui-checklist` é só visual: "Concluído" ou "Pendente", `opcional`, `inaplicavel` ("fora do plano"),
`pendencias` e a barra de progresso. Uma tela de Primeiros passos com marcação própria é divergência
da regra do kit único, não padrão para copiar.

Se a sua lista de passos permite **dispensar** uma etapa:

- **"Não vou usar" só em etapa opcional**, aplicável ao plano e ainda pendente. Etapa obrigatória
  não dispensa: o servidor recusa (422) e o botão escondido é conveniência.
- **Dispensada não é Concluída.** O passo mostra o selo "Dispensada", um "–" no lugar do "✓", e
  "Você marcou que não vai usar · dd/MM/yyyy por <quem>". Sai das pendências e do "próximo passo".
- **É retomável.** "Retomar" ocupa o lugar de "Fazer agora" e "Não vou usar". Passo feito depois
  aparece como Concluído: concluído vence.
- **Quem decide é a empresa**, por um papel que o servidor confere de novo.

## Import do kit: o casco usa `@app/ui/essencial`

O código do carregamento inicial (bootstrap, `app.config`, interceptors, guards, navegação e modais
globais) importa o kit por **`@app/ui/essencial`** (`projects/ui/src/essencial.ts`); as telas lazy
importam por `@app/ui`. O esbuild põe num chunk que o `main` carrega todo módulo que o grafo do
`main` alcança, e o barrel alcança o kit inteiro: um import do barrel no casco leva todos os
componentes ao bundle inicial e estoura o orçamento. Precisou de algo novo no casco? Acrescente ao
`essencial.ts`. Guarda: `casco-importa-o-kit-essencial.conformity.spec.ts`.

## Assistente embutido: a tela é do kit, o app dá o contexto

Se o produto tem um assistente (botão flutuante, painel, conversa), o botão, o painel, o histórico e
as sugestões moram em `projects/ui/src/lib/assistente/` e são os mesmos em todos os apps. O app
embute `<ui-assistente-botao>` na raiz e registra o contexto por um token (`ASSISTENTE_DO_APP`) com o
que só ele sabe: a origem da conversa, a sessão, o vocabulário das telas, as sugestões prontas e o
alcance de módulo. Nenhum app tem cópia, e um spec de conformidade reprova painel, conversa ou
histórico declarados fora do kit. O botão e a conversa ficam **fora** do `essencial` e entram por
`import()` depois do primeiro desenho, para não pesar o bundle inicial. Sem assistente, pule.

## Formatação, campo e rótulo: o kit é o dono

Peças que a tela costumava fazer à mão têm dono. Uma catraca (`kit-de-formatacao-e-campos`) guarda o
teto por categoria e por arquivo numa baseline que só encolhe.

| Em vez de | Use | API |
|---|---|---|
| `{{ v \| currency:'BRL' }}` | `{{ v \| uiMoeda }}` | `R$ 1.234,50`; nulo vira `—`. `formatarMoeda()` para `.ts` |
| `{{ d \| date:'dd/MM/yyyy' }}` | `{{ d \| uiData }}` | `02/10/2026` no fuso fixo do produto; `yyyy-MM-dd` puro é dia de calendário, sem mudar de fuso |
| `{{ d \| date:'dd/MM/yyyy HH:mm' }}` | `{{ d \| uiDataHora }}` | `02/10/2026 14:05`; compõe o util de fuso, sem Intl próprio |
| `<p class="ui-form-section__title">` | `<ui-section-title titulo icone? dica? [nivel]>` | ações em `<x uiSectionActions>`; `nivel` 2 a 6 vira `aria-level` (padrão 3) |
| `<div class="card">` com cabeça à mão | `<ui-card titulo subtitulo [nivelDoTitulo]>` | ações em `<x uiCardActions>`; sem `titulo`, nada muda |
| `modal-header`/`modal-footer` no `ui-dialog` | `<ui-dialog titulo subtitulo [nivelDoTitulo] [semBotaoFechar] [rodapePadrao] [botaoFechar]>` | `titulo` desenha cabeça e X (`aria-label` = `rotuloFechar`); rodapé em `uiDialogFoot` |
| `<input type="checkbox" class="form-check-input">` | `<ui-checkbox label ariaLabel [(checked)] [(indeterminate)] [disabled]>` | `formControlName`/`ngModel` também; sem form, `[checked]` + `(checkedChange)` |
| `title="…"` em button/span/td/th/code/a | `uiTooltip="…"` (+ `uiTooltipPosicao`, `uiTooltipAtraso`) | hover, foco e toque; Esc fecha; `aria-describedby` enquanto aberta; alvo precisa ser focável |
| `text-transform: uppercase; letter-spacing` | `.ui-eyebrow` ou `@include ui-eyebrow` | tokens `--app-eyebrow-size/-spacing/-weight/-color` |

## Catraca: kit único

`ui-kit-sem-duplicata.conformity.spec.ts` (varredura + baseline que só encolhe) varre `src/app`, os
demais projetos de `projects/` e, para `KIT_SEM_HEX`, os componentes do kit. Regras: `NO_APP_BADGE`,
`NO_BS_BADGE`, `NO_RODAPE_MANUAL`, `NO_FILTER_CHIP_CRU_COM_SELECT`, `NO_ALERT_CRU`,
`NO_SPINNER_BORDER`, `NO_EMPTY_ARTESANAL`, `NO_CLIPBOARD_FORA_DO_KIT`, `UM_NOTIFICATION_SERVICE`,
`TOKENS_SO_NO_KIT`, `KIT_SEM_HEX` (exceção com motivo em `HEX_PERMITIDO_NO_KIT`: a cartela de
acentos), `NO_DRAG_DE_ARQUIVO_A_MAO`, `NO_ESCRITOR_DE_APARENCIA_FORA_DO_KIT`, `NO_BADGE_LOCAL` e
`NO_CHIP_SELECT_CRU` (`<select class="ui-list-chip">` → `ui-chip-select`). Regra que tem falso
positivo (como `NO_EMPTY_ARTESANAL`, que pega classe com "empty" que não é estado vazio) leva linha
na baseline; as demais ficam zeradas e nenhuma linha pode assiná-las.

Pagou dívida? Regenere a baseline a partir de `frontend`: primeiro confira o total, depois regrave
(a baseline só encolhe; nunca a regrave para acomodar violação nova):

```bash
node src/app/shared/utils/ui-kit-scanner.js            # total por regra
node src/app/shared/utils/ui-kit-scanner.js --baseline # regrava a baseline
```

## Modal: `ui-dialog` é o casco, sem exceção

O dialeto Bootstrap está **extinto**: zero `class="modal"` de casco, zero `data-bs-toggle="modal"`,
zero `new bootstrap.Modal`, zero `.modal-backdrop` próprio em template.

```html
<!-- src/app/modules/pedidos/shared/pedido-acoes.component.html -->
<ui-dialog [open]="pedidoParaCancelamento() !== null" label="Cancelar pedido" size="lg" (dismiss)="fecharModalCancelamento()">
  <div class="modal-content pedido-modal__content">
    <div class="modal-header pedido-modal__header pedido-modal__header--danger">
      <h5 class="modal-title">
        <ui-icon name="alert" size="16" class="ui-icon-inline"></ui-icon>Cancelar pedido
      </h5>
      <ui-button variant="secondary" appearance="close" (click)="fecharModalCancelamento()" aria-label="Fechar"></ui-button>
    </div>
    <div class="modal-body">
```

As classes `.modal-content`/`.modal-header`/`.modal-body` continuam **dentro** do `ui-dialog`, como
vocabulário de marcação Bootstrap, não como casco. Coerente com "classe = Bootstrap, valor = token".

**`uiDialogA11y` (do kit) sobrevive em overlays**, e é legítimo: só em overlay que **não é modal de
conteúdo** (gaveta de navegação, painel de preferências, perfil, troca de senha, ajuda de tela). Para
modal de conteúdo, `ui-dialog`.

**Criar um item: modal central ou gaveta?** Criação curta (até 3 campos, sem seções) abre
`ui-dialog` central (nova visão, novo endpoint de webhook). Criação com seções, campos dependentes
ou lista de itens abre `ui-dialog size="drawer"` (um Pedido com `ItemDoPedido`). Cadastro de
entidade com mais que isso é página (`ui-form-page`). A divisão é convenção de revisão; escreva o
teste se o time discordar com frequência.

## Listagem: `ui-table` + `ui-list-pagination` + `createPagedListState`

O helper `src/app/shared/pagination/paged-list-state.ts` é o cimento: devolve os signals que a
paginação consome campo a campo e os dois vazios distintos que a tabela usa
(`vazioSemFiltro`/`vazioComFiltro`). O debounce de busca (300ms) está **dentro** do `setSearch`, não
na tela.

```ts
// src/app/modules/produtos/listar/listar-produtos.component.ts
readonly state = createPagedListState<Produto>(
  (page, pageSize, search) => this.produtoService.listarPaginado(page, pageSize, search)
);
```

```html
<!-- src/app/modules/produtos/listar/listar-produtos.component.html -->
<ui-table [loading]="state.loading()">
  <table>
    <thead><tr><th>Produto</th><th class="text-end">Ações</th></tr></thead>
    <tbody>
      @if (state.vazioSemFiltro()) {
        <tr><td colspan="7"><ui-empty-state message="Nenhum produto cadastrado" icone="box"></ui-empty-state></td></tr>
      }
      @for (p of state.items(); track p.id) { <tr>…</tr> }
    </tbody>
  </table>
</ui-table>

<ui-list-pagination
  [currentPage]="state.page()" [totalPages]="state.totalPages()"
  [pageStart]="state.pageStart()" [pageEnd]="state.pageEnd()"
  [total]="state.total()" [pageNumbers]="state.pageNumbers()"
  [perPage]="state.pageSize()" [perPageOptions]="state.perPageOptions"
  (pageChange)="state.setPage($event)" (perPageChange)="state.setPageSize($event)"
></ui-list-pagination>
```

**A API devolve a lista inteira?** Então busca, filtros e página rodam no cliente com um state de
listagem local (`BackofficeListagemState`, em `src/app/shared/utils/backoffice-listagem.util.ts`):
busca sem acento, filtros de chip, página limitada ao que existe depois de filtrar, janela "x–y de
N" e os dois vazios. A tela não refaz `totalPaginas`/`naPagina`/início/fim; liga o
`ui-list-pagination` direto no state, como acima.

## Ações da linha: `ui-grid-actions`

- **Editar é um `routerLink` do próprio componente.** Passe `[editRoute]` (a rota-base do cadastro)
  e `[entityId]`: o botão navega para `[editRoute, entityId]`. Não monte um "Editar" à mão ao lado.
  Quem não edita por rota desliga com `[showEdit]="false"`.
- **O botão Ativar/Desativar reserva a largura do maior rótulo.** O rótulo do outro estado ocupa a
  mesma célula, invisível (`::after` com `data-outro`), então o botão tem sempre a mesma largura e a
  coluna de ações fica alinhada entre linhas ativas e inativas. A tela não fixa `min-width` por
  conta própria. Rótulos do domínio entram por `[rotuloAtivar]`, `[rotuloDesativar]` e
  `[rotuloExcluir]`.
- Nome acessível por linha ("Desativar produto Caneta"): `[rotuloContexto]`.

Fonte: `projects/ui/src/lib/components/grid-actions/ui-grid-actions.component.ts`.

## Formulário: `ui-form-actions`

O par de botões é fechado dentro do componente: cancelar é `<a>` de rota à esquerda, salvar é
`type="submit"` à direita com `data-testid="form-submit"`.

```html
<!-- src/app/modules/produtos/cadastrar/cadastrar-produto.component.html -->
    <ui-form-actions cancelRoute="/produtos"
      [submitText]="modoEdicao() ? 'Salvar Alterações' : 'Salvar'"
      [submitDisabled]="salvando()">
    </ui-form-actions>
  </form>
</ui-form-page>
```

> ⚠️ A adoção costuma ser parcial (mais arquivos com `[formGroup]` do que com `ui-form-actions`). É
> um gap típico do kit: em formulário novo, use.

## Confirmação: `ConfirmDialogService`, nunca `confirm()`

Um adaptador fino (`shared/services/confirm-dialog.service.ts`) pode delegar ao `UiConfirmService`
do kit (mesma Promise, `confirmarComMotivo` incluso), e o `app.component.html` monta
`<ui-confirm-host />`, o mesmo que o `app.html` de qualquer outro produto monta (cobrado por um spec
de conformidade). Tela nova pode injetar o `UiConfirmService` direto; trocar os arquivos que ainda
injetam o adaptador é dívida que se paga ao tocar neles.

`confirm()`/`window.confirm()` nativo tem **zero** ocorrências. A ponte serviço→UI é um host global
único que lê o signal e monta o `ui-confirm-dialog`.

```ts
// src/app/modules/produtos/listar/listar-produtos.component.ts
const confirmed = await this.confirmDialogService.confirm({
  title: 'Remover Produto',
  message: 'Deseja realmente remover este produto? Esta ação não pode ser desfeita.',
  type: 'danger',
  confirmText: 'Remover',
});
if (!confirmed) return;
```

Async/await, sem `.then()`.

## Feedback: `UiToastService`

O app injeta o `UiToastService` do kit direto (`sucesso/erro/aviso/info`, `limpar`, `dispensar`),
desenhado pelo `<ui-toast-stack />` sem `[toasts]` no shell, o mesmo em todo produto. Um adaptador
local de notificação é dívida, e a regra `UM_NOTIFICATION_SERVICE` reprova serviço de aviso novo
fora do kit.

Zero biblioteca externa (`ToastrService`/`MatSnackBar`). Defina durações padrão no kit (sucesso
3000, erro 5000, aviso 4000, info 3000; `0` mantém o aviso até fechar). Specs mockam o
`UiToastService`
(`{ provide: UiToastService, useValue: { sucesso: vi.fn(), erro: vi.fn() } }`).

```ts
// src/app/modules/produtos/listar/listar-produtos.component.ts
this.acao.executar(this.produtoService.alterarAtivacao(produto.id, !produto.ativo), {
  busy: this.alternandoStatusId, valorBusy: produto.id, valorOcioso: null, apos: 'permanece',
  sucesso: inativando ? 'Produto inativado' : 'Produto reativado',
  contexto: inativando ? 'Produto não inativado' : 'Produto não reativado',
  aoSucesso: () => this.state.refresh(),
});
```

```html
<!-- src/app/modules/produtos/listar/listar-produtos.component.html -->
<ui-grid-actions [entityId]="p.id" [showToggle]="true" [ativo]="p.ativo"
                 [alternando]="alternandoStatusId() === p.id"
                 (onToggle)="alternarAtivacao(p)">
```

O trio canônico de uma ação destrutiva é esse: **confirma → age → notifica → `refresh()`**, com duas
garantias que a `AcaoAssincrona` dá e a tela não reescreve:

- **Estado ocupado.** O `busy` é o mesmo signal ligado em `[alternando]` do `ui-grid-actions`:
  enquanto a chamada não volta, o toggle da linha fica desabilitado com `aria-busy` e o duplo clique
  não chega ao servidor. Guarda manual na tela não é mais necessária. Conformidade:
  `shared/conformidade/alternar-ativacao-com-ocupado.conformity.spec.ts`.
- **Recusa do servidor visível.** O `contexto` antecede a mensagem que o servidor devolveu ("Produto
  não inativado: …"); frase genérica no lugar do motivo esconde o que o usuário precisa fazer.

**"Salvo" é toast, nunca selo fixo.** Gravou uma configuração: avise por `UiToastService.sucesso(...)`
(ou o `sucesso` da `AcaoAssincrona` com `apos: 'permanece'`) e deixe a tela como estava. Escreva o
spec que prova ("salva e avisa por toast, sem selo 'Salvo' na tela"). O "Salvo · digite para trocar"
no placeholder de segredo é outra coisa: diz que o segredo existe e não volta ao campo.

## Evento num componente do kit tem de existir

O Angular **não reclama** de `(nome)` desconhecido num `ui-*`: trata como evento do DOM, que nunca
dispara. Já aconteceu de oito botões de uma tela usarem `(clicked)` e a tela inteira ficar morta, sem
erro no console nem no build.

- No `ui-button` o evento é **`(click)`**, nunca `(clicked)`. O `click` é nativo e borbulha do host.
- Todo `(evento)` ligado num `ui-*` é uma **saída declarada** do componente (`output()`,
  `outputFromObservable()`, `model()` como `<nome>Change`, `@Output()`) ou um evento nativo da lista
  do teste.
- Conformidade: `shared/conformidade/evento-de-componente-do-kit-existe.conformity.spec.ts`. Varre
  `src/app` e `projects`, monta o mapa seletor → saídas lendo o kit, e reprova o evento que não está
  nele nem na lista de nativos. Sem lista de exceção.

## Atalhos de teclado: `UiAtalhosService`, nunca `@HostListener('keydown')` na tela

- A tela registra por escopo: `[uiAtalhos]="atalhos" uiAtalhosEscopo="Fila"` num elemento dela, ou
  `atalhos.registrar('Fila', lista, destroyRef)` no código. `UiAtalho` é `{ tecla, descricao, acao,
  valeEmCampo?, quando? }`; `tecla` é o `KeyboardEvent.key` (`'j'`, `'Enter'`, `'/'`) ou
  `Ctrl+`/`Cmd+`/`Mod+` (Ctrl ou Cmd) + tecla. Destruir a tela desfaz o registro.
- O registro **lança** com tecla repetida no mesmo escopo, com `?` (é da ajuda) e com `valeEmCampo`
  em atalho de uma tecla: o spec da tela falha, em vez de uma ação engolir a outra.
- Atalho de uma tecla não dispara com foco em campo de texto, área de texto, seleção ou elemento
  editável, com Ctrl/Cmd/Alt, com diálogo modal aberto, nem com `Enter`/espaço sobre botão ou link
  (o nativo vence). Só a combinação marcada `valeEmCampo` dispara dentro do campo (ex.: `Mod+Enter`
  envia a resposta). `quando: () => false` deixa a tecla passar.
- `<ui-atalhos-ajuda />` uma vez na tela (ou no casco): `?` abre a lista dos escopos ativos, `Esc`
  fecha e devolve o foco. Traz a preferência "Atalhos de uma tecla" (ligada por padrão,
  `localStorage`); desligada, só os de uma tecla param: Ctrl/Cmd e `?` seguem.
- Sem atalho para ação destrutiva; o atalho chama o mesmo método do botão, com as mesmas
  confirmações.
