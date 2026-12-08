# 9. Arquétipos de tela — a composição se copia da referência

> Parte de [PADROES-FRONTEND.md](../PADROES-FRONTEND.md). Os caminhos de referência abaixo são um
> exemplo do domínio de pedidos; no seu projeto, aponte para as telas que você elegeu como referência.

Usar os componentes do `@app/ui` não basta. A tela também tem de seguir a **composição** do seu
arquétipo: qual casca, onde fica o título, onde ficam as ações, os filtros, as abas e o rodapé, e se há
card. Já aconteceu de uma padronização ser reprovada mesmo usando só o kit: a solicitação estava num
`ui-form-page` (card e ícone no título) e a listagem tinha KPIs no topo, enquanto a referência usa
`ui-page-header` sem card, stepper lateral e `ui-step-footer`, e uma listagem com abas com contagem,
toolbar e tabela sem card.

**Mudança visual começa pela tela de referência do arquétipo.** Abra o arquivo de referência e copie a
composição. Só depois escreva marcação. Se a tela não cabe em nenhum arquétipo, isso é decisão de
produto: pergunte.

| Arquétipo | Como reconhecer | Referência |
|---|---|---|
| Listagem | `ui-page-header` + `ui-table` + `ui-list-toolbar` ou `ui-list-pagination` | `modules/pedidos/listar/listar-pedidos.component.html` |
| Solicitação a partir de documentos (assistente) | `ui-wizard-steps` | `modules/pedidos/novo/novo-pedido-form-expansivel.component.html` |
| Grade de lote (um valor por linha, ação em fila) | `ui-table` com campo por linha + blocos de topo + barra "Faturar todos" | `modules/faturas/lote-faturamento/lote-faturamento.component.html` |
| Cadastro (entidade) | `ui-form-page` + `<form>` + `ui-form-actions` | `modules/clientes/cadastrar/cadastrar-clientes.component.html` |
| Configuração | hub `ui-catalog-hub`, ou página de ajuste de um módulo | `modules/pagamentos/configuracoes/configuracoes-pagamentos.component.html` (hub: `modules/configuracoes/configuracoes-page.component.html`) |
| Detalhe de documento | `ui-detail-shell` | `modules/pedidos/detalhes/detalhes-pedido.component.html` (gaveta: `faturas/listar`) |

O Painel (`dashboard`) não é arquétipo de operação. É lá que KPI mora.

---

## Listagem

**Referência:** `modules/pedidos/listar/listar-pedidos.component.html`. Faturas e Pagamentos seguem a
mesma composição.

**Estrutura obrigatória, nesta ordem:**

1. **`ui-page-header`** com o título (nome do documento, sem ícone) e o subtítulo com o total. As ações
   ficam em `<div uiPageActions>`: a secundária em outline (Configurações) e a primária à direita
   (Novo pedido). Não há botão de ação fora do cabeçalho.
2. **`ui-tabs` de situação com contagem** (`count` por aba, `campo` para lembrar a escolha), **acima**
   da toolbar e fora dela. A contagem por situação mora aqui, não num KPI.
3. **`<section role="tabpanel">`** com:
   - **`ui-list-toolbar`**: busca, contagem e atualizar. **Todo filtro** (`ui-filter-periodo`,
     `ui-filter-select`, `ui-filter-multi`, `ui-filter-chip`) fica **dentro** dela;
   - carregando: `ui-skeleton` (o `div.card.ui-list-card` envolve só o esqueleto);
   - erro: `ui-alert-strip type="danger"` com "Tentar novamente";
   - **`ui-table` solta**, sem card em volta. O vazio é `ui-empty-state` dentro da linha da tabela; o
     vazio por filtro leva `rotuloLimpar` + `(limpar)` ("Limpar busca e filtros"). As ações da linha
     ficam num `ui-action-menu` na última coluna (`ui-table__actions`);
   - **`ui-list-pagination`** logo abaixo da tabela.

**Proibido:**

- KPI (`ui-kpi-card`, `ui-kpi-grid`) acima da tabela. É o "hero metric" que o documento de produto
  lista nas anti-referências. A contagem vai na aba. Vale também para KPI interativo usado como atalho
  de filtro: o atalho é a aba.
- Card (`ui-card`, `div.card`) em volta da tabela, ou card com título próprio repetindo o cabeçalho da
  página.
- Abas dentro da toolbar ou abaixo dela.
- Filtro solto fora da toolbar (na gaveta `ui-dialog` pode).

**Não há variante mestre-detalhe para cadastro.** Lista com painel de edição ao lado vira listagem com
`ui-action-menu` por linha e cadastro em rota própria (`…/novo` e `…/:id`). Cadastro de catálogo segue o
par Listagem + Cadastro. **Exceção:** tela que é conversa de chat (lista de contatos à esquerda e a
conversa ao lado), por decisão de produto; os filtros continuam no `ui-list-toolbar`.

**Variante listagem em cards** (`pedidos/lista`). Quando usar: o registro anda por etapas e **o
progresso das etapas é o dado principal** da linha, a ponto de a tabela esconder o que o operador
procura (separação, envio, entrega). O esqueleto é o mesmo da listagem (cabeçalho, abas com contagem,
`section[role=tabpanel]`, toolbar, paginação); muda o miolo:

- **cards são o padrão** e a tabela continua, intacta, como alternativa. A alternância é um
  `ui-button-group` de ícones (`grid`/`list`, `aria-pressed`) **dentro** da toolbar, e a escolha vai
  para a URL (`?visao=tabela`) junto com a situação;
- a grade é `div.lc-grid` solta, sem card em volta; cada registro é um `article` focável (Enter e Espaço
  abrem, `aria-label` com número e situação). Cabeçalho com o número em mono, badge de situação,
  progresso "Etapa N de M" com `ui-progress-bar` e a trilha compacta `ui-trilha-de-etapas` (motivo da
  etapa no `title`), metadados e rodapé;
- o hover só escurece a borda (sem sombra) e **não há botão "Abrir" dentro do card**: o card inteiro
  abre; ação secundária ("Ver cancelamento") para a propagação;
- o vazio é `ui-empty-state` ocupando a grade inteira.

Fora desse caso, listagem é tabela.

```html
<!-- modules/pedidos/listar/listar-pedidos.component.html -->
<ui-page-header
  title="Pedidos"
  [subtitle]="(state.total() | number:'1.0-0':'pt') + ' registros · valor da página ' + (valorTotalGeral() | currency:'BRL')"
  >
  <div uiPageActions>
    <a uiButton variant="secondary" appearance="outline" size="sm" [routerLink]="[paths.pedidos, 'configuracoes']">
      <ui-icon name="settings" size="13"></app-icon>
      Configurações
    </a>
    <a uiButton variant="primary" size="sm" [routerLink]="[paths.pedidos, 'novo']">
      <ui-icon name="plus" size="13"></app-icon>
      Novo pedido
    </a>
  </div>
</app-page-header>

<ui-tabs
  campo="pedidos.lista.situacao"
  label="Situação do pedido"
  [tabs]="tabsComContagem()"
  [activeId]="tabAtiva"
  panelId="listar-pedidos-panel"
  (select)="selecionarTab($event)"
></app-tabs>

<section id="listar-pedidos-panel" role="tabpanel" aria-label="Pedidos">
<ui-list-toolbar
  campoDaBusca="pedidos.lista.busca"
  placeholder="Buscar por nº do pedido ou nome do cliente…"
  [searchValue]="search"
  (searchChange)="onSearchChange($event)"
  [count]="state.total()"
  countLabel="registros"
  (refresh)="carregar()"
>
  <ui-filter-periodo campo="pedidos.lista.periodo" [inicio]="state.filterValue().dataInicio" [fim]="state.filterValue().dataFim" (aplicado)="aplicarPeriodo($event)" />
  <ui-filter-select rotulo="Status" campo="pedidos.lista.status" [opcoes]="statusOptions" [valor]="filtroStatus"
    (valorChange)="filtrarPor('status', $event)" />
</app-list-toolbar>
<!-- … @if (state.loading()) ui-skeleton · @if (state.error()) ui-alert-strip … -->
  <ui-table>
    <table class="table ui-table mb-0"> … </table>
  </app-table>

  <ui-list-pagination [currentPage]="state.page()" [totalPages]="state.totalPages()" … />
</section>
```

---

## Solicitação a partir de documentos (assistente em passos)

**Referência:** `modules/pedidos/novo/novo-pedido-form-expansivel.component.html`. A entrada é
`novo-pedido.component.ts`, onde o operador escolhe a origem (orçamento, pedido anterior ou manual). A
seleção de orçamentos é `selecionar-orcamento.component.html`, sobre um componente de seleção do kit.
Faturas e Pagamentos seguem a mesma casca.

**Estrutura obrigatória:**

1. **`ui-page-header`** com título e subtítulo, sem card em volta e sem ícone.
2. Avisos de origem (prefill, rascunho restaurado) em `ui-alert-strip`, **acima** da grade.
3. **Grade de duas colunas:** `div.row.g-3.align-items-start`. À esquerda fica `col-md-3 col-lg-2` com
   `div.ui-wizard-sidebar.p-3` e o **`ui-wizard-steps`** dentro. À direita fica `col-md-9 col-lg-10`
   com o passo atual.
4. O primeiro passo é a **seleção dos documentos de origem** quando a origem é um orçamento. Os passos
   seguintes agrupam campos em `ui-card` com `uiCardHead`. Aqui o card é seção do passo, não casca da
   página.
5. **`ui-step-footer`** no fim da coluna da direita, com Voltar e Avançar. A ação final
   (Fechar pedido/Pagar) entra como `uiStepFooterEnd` no último passo. O bloqueio de avanço passa pelo
   gate de passo (`assistente-usa-gate-de-passo`).

**Proibido:**

- `ui-form-page` envolvendo o assistente. Ele põe a página inteira num card e o título com ícone.
- Stepper solto, sem a coluna `.ui-wizard-sidebar`, ou stepper horizontal no topo.
- Rodapé de passo feito à mão. O `ui-kit-sem-duplicata` reprova `NO_RODAPE_MANUAL`.
- KPI na solicitação.

Formulário de passo único (pedido complementar, de substituição) não é assistente. Usa
`ui-page-header` e o `ui-step-footer` com `[total]="1"` como rodapé, sem stepper.

```html
<!-- modules/pedidos/novo/novo-pedido-form-expansivel.component.html -->
<ui-page-header [title]="titulo" [subtitle]="subtitulo" />
<!-- … -->
<form [formGroup]="form" (ngSubmit)="submeter()">
  <!-- … ui-alert-strip de prefill / rascunho … -->
  <div class="row g-3 align-items-start">
    <div class="col-md-3 col-lg-2">
      <div class="ui-wizard-sidebar p-3">
        <ui-wizard-steps [passos]="passosDoStepper" [atual]="passoAtivo" (irPara)="irParaPasso($event)" />
      </div>
    </div>
    <div class="col-md-9 col-lg-10">
      @if (selecaoNoWizard) {
        <div [hidden]="!emPassoSelecao">
          <app-selecionar-orcamento [embutido]="true" (concluido)="onSelecaoConcluida()" />
        </div>
      }
      <!-- … um bloco [hidden] por passo, com ui-card + uiCardHead … -->
      <ui-step-footer class="mb-4" [passo]="passoAtualEfetivo" [total]="totalPassosEfetivos"
        [carregando]="submitting()" [validando]="validandoPasso()" [mostrarAvancar]="!emPassoSelecao"
        [rotuloAvancar]="validandoPasso() ? 'Validando…' : 'Avançar'"
        (voltar)="passoAtivo === 1 ? voltar() : passoAnterior()" (avancar)="proximoPasso()">
        @if (passoAtivo === totalPassos) {
          <ui-button uiStepFooterEnd variant="primary" size="lg" type="submit" data-testid="btn-fechar-pedido" …>
            {{ submitting() ? 'Fechando…' : 'Fechar pedido' }}
          </app-button>
        }
      </app-step-footer>
    </div>
  </div>
</form>
```

**Importar documentos é uma tela só.** Planilha e XML entram no mesmo upload e o servidor detecta o
tipo (`modules/pedidos/importar/importar-pedidos.component.ts`). As rotas antigas por formato só
redirecionam para `novo/importar`. Importação nova entra nessa tela; não nasce uma segunda ao lado.

**O bloco Entrega aparece na importação, depois do upload.** É o mesmo `app-bloco-entrega` do lote (ver
"Grade de lote"): vale para todos os pedidos da importação e é opcional. A recusa que o servidor faz à
entrega (parceiro de entrega sem vínculo, endereço fora da área) aparece em `ui-alert-strip type="danger"`
**acima do bloco**, onde o operador corrige (a falha tem de chegar em quem decide).

**Voltar e sair do assistente:**

- **Voltar fica sempre embaixo**, no `ui-step-footer`. No passo 1 ele sai do assistente para a origem:
  pedido manual volta à escolha do tipo (`passoAnterior`), Importar documentos também (`voltar()`).
  Linha de lote volta ao lote.
- **Sair com dado digitado pede confirmação.** O componente expõe `get form(): { dirty }` e a rota leva
  `canDeactivate: [dirtyFormGuard]` (`core/guards/dirty-form.guard.ts`). Gravar com sucesso libera a
  saída: o componente zera a marca de alteração antes de navegar.

---

## Grade de lote (um valor por linha, ação em fila)

**Referência:** `modules/faturas/lote-faturamento/lote-faturamento.component.html`. Rota
`faturar/lote/:id`, sem item de menu, nos dois portais pelo prefixo (`ModuloBasePathService`). Abre por
**"Seguir para os valores"** (a importação cria o lote e navega) e pela aba Rascunhos da lista. Serve
para qualquer fluxo em que o operador confere e ajusta N documentos de uma vez antes de enviá-los.

**Estrutura, nesta ordem:**

1. **`ui-page-header`** "Lote nº N". Ações: "Rascunhos" (voltar, outline) e **"Faturar todos"**
   (primária).
2. **`ui-read-state`** em volta de tudo (carregando, erro com "Tentar de novo"). Faixa
   `ui-alert-strip type="info"` "Faturamento em andamento" enquanto o servidor diz `emAndamento`.
3. **Topo em duas colunas:** à esquerda o bloco **Entrega**; à direita os cards **Desconto total** e
   **Itens**. Aqui o card é seção, como no assistente.
4. **`ui-table` solta**, uma linha por pedido, sem card em volta.
5. **Barra fixa ao pé da grade** com "N pronta(s) de M · K com pendência · Total R$" e um segundo
   "Faturar todos": o operador envia sem voltar ao topo.
6. **Bloco Pagamento** no fim, e a gaveta de componentes do valor (`app-gaveta-componentes-da-linha`).

**Valor total e rateio.** O operador informa o total e o critério (Quantidade ou Valor dos itens) e o
**servidor rateia**, com a sobra de centavos na última linha rateável (regra de domínio no backend, não
na tela). A tela mostra "Soma das linhas" ao vivo e, se diverge do total, "≠ total". A divergência não
bloqueia: ela entra na confirmação de enviar.

**Grade.** Um campo de valor por linha, em ordem. **Tab desce e Shift+Tab sobe** pulando linha que não
edita (`aoTeclarNoValor`). Sair da célula grava e relê o lote, que traz o imposto calculado no servidor.
Linha já enviada fica `readOnly` (`podeEditar` vem do servidor). A soma fica visível o tempo todo.

**Editar e voltar.** "Editar" abre o assistente do pedido **na guia escolhida**
(`novo/manual?loteId&rascunhoId&guia`). Lá o rodapé oferece "Salvar e voltar ao lote", o aviso oferece
"Voltar ao lote sem salvar", e o Voltar do passo 1 também volta ao lote. O ajuste salvo prevalece no
envio da linha.

**Faturar todos, por fila, com status por linha.**

- Enviar ao emissor de nota fiscal é irreversível: **sempre confirma**, dizendo quantos pedidos saem, o
  total deles, quantas linhas ficam de fora e, se houver, a soma diferente do total.
- O botão obedece o `podeFaturarTodos` do servidor, não o status local. `enviando` trava o segundo
  clique. O toast diz "Faturamento do lote solicitado": o desfecho vem por linha, pela releitura a cada
  poucos segundos enquanto há linha em trânsito. Não existe "lote faturado" na tela, então lote parcial
  não vira sucesso.
- Cada linha tem um `ui-status-chip` e o **motivo do servidor, sem reescrever** (`TOM_POR_SITUACAO`):

| Situação | Tom | O que a linha oferece |
|---|---|---|
| Enviando / NaFila | info | nada; a releitura atualiza |
| Autorizado | success | entra no bloco Pagamento |
| Rejeitado | danger | motivo e código do emissor; **Corrigir** abre a correção daquele pedido e volta ao lote |
| ErroComunicacao | warning | o emissor não respondeu, não é recusa; **Reenviar** |
| FalhaInterna | danger | motivo e código de rastreio copiável; **Reenviar** |
| RecusadaNaPreparacao / Pendente | danger / warning | pendência com o nome da guia; **Corrigir** abre o assistente na **guia do problema** |

- A guia do problema sai do campo recusado; sem campo conhecido, da primeira pendência; sem nada, da
  guia Revisão (`guiaDoProblema`).

**Bloco Entrega** (`shared/components/bloco-entrega/`):

- A empresa escolhe o parceiro de entrega entre as **ativos e com contrato**. Trocar de parceiro zera
  os campos que dependem dele.
- No **portal do cliente** o parceiro de entrega vem fixo da sessão (campo desabilitado com cadeado).
- Só aparecem as opções **ativas do parceiro de entrega escolhido**; sem parceiro, o bloco diz para
  escolher um.

**Bloco Itens.** Categoria com o **padrão do tenant** já selecionada; **tipo "retirada" pré-marcado com
uma linha só** e desabilitado com mais de uma. Categoria gravada e depois desativada pede nova seleção.
A regra de pré-seleção que não grava sozinha está em "Decisões dentro da tela", item 2.

**Proibido:** card em volta da grade; calcular na tela o imposto, o status da linha ou o
`podeFaturarTodos`; reescrever o motivo do emissor; enviar sem confirmar; KPI no topo.

---

## Cadastro (formulário de entidade)

**Referência:** `modules/clientes/cadastrar/cadastrar-clientes.component.html`. É o mais enxuto dos que
usam a mesma casca: produtos, fornecedores, filiais e os demais em `*/cadastrar/`.

**Estrutura obrigatória:**

1. **`ui-form-page`**, a casca do cadastro (e só dele). Leva título "Novo X"/"Editar X", `breadcrumbs`
   e ícone opcional. Ela já desenha o card.
2. **`<form [formGroup]>` com `(ngSubmit)`** como filho direto.
3. **Abas quando há 3 ou mais assuntos independentes e a tela passa de 1,5 altura a 1440×900.** Assunto
   único fica junto, mesmo longo. `ui-tabs` com `[hidden]`, nunca `@if`, para não perder o digitado.
4. Campo em **`ui-form-field`** com `ajudaCampo` e `[control]`, numa grade `row g-3` de 3 ou 4 colunas.
5. **`ui-form-actions`** no fim, com `cancelRoute` e o salvar vindo do `ngSubmit`
   (`form-sem-submit-duplo`). A barra é fixa no rodapé e o Salvar fica sempre habilitado, salvo gravando.
6. Com abas, **`uiFormComAbas` no `<form>`** e `data-aba` em cada painel: o erro abre a primeira aba
   com problema, foca o campo e marca o número de erros na aba, sem toast. Mesmas abas em Novo e Editar;
   a que depende do cadastro salvo fica `disabled` com `motivo`. Aba de lista com gravação imediata não
   tem a barra: lista primeiro, "+ Adicionar" abre o formulário. **Campo que muda de aba leva a
   validação junto.**
7. Integrações do cadastro em `app-integracoes-do-cadastro`.
8. Endereço em `form-endereco`. Mapa e coordenadas (`[comMapa]`) só onde a posição é usada, recolhidos.
   UF é `select`; Cidade é busca.

**Ritmo (vale para toda tela):** 16px entre blocos da página, que a pilha do kit já dá; 28px com filete
entre seções (`ui-section-title`); 12px do título ao conteúdo; 16px entre linhas de campos; 4px do
rótulo ao campo.

**Fonte:** corpo 13px; apoio em frase 12px; rótulo curto, chip, contador e cabeçalho de tabela 11px, que
é o piso. Sempre token `--app-fs-*`, nunca `rem`: se a raiz do app é 13px, `0.8125rem` vira 10,56px. Uma
catraca (`fonte-do-kit`) cobra.

**Proibido:**

- `ui-form-page` fora de cadastro: em assistente, listagem, tela de seleção de documentos com tabela
  paginada, ou sem `<form>`.
- `ui-card` ou `div.card` novo dentro do `ui-form-page`, porque vira card dentro de card. Use seção
  com título (`ui-form-section__title`). Não copie cadastro antigo que ainda tenha sub-bloco em
  `div.card`: não é a referência.
- Atributo que a casca não conhece. Passar `icone="building"` quando o input é `icon` faz o ícone sumir
  calado.

Cadastro e configuração entram pelo **card de hub**, não por item de menu (ver
[07-navegacao.md](07-navegacao.md)).

```html
<!-- modules/clientes/cadastrar/cadastrar-clientes.component.html -->
<ui-form-page [title]="(isEditMode ? 'Editar' : 'Novo') + ' Cliente'" [breadcrumbs]="breadcrumbs">
  <form [formGroup]="form" (ngSubmit)="onSubmit()">
    @if (mostrarAbaIntegracoes()) {
      <ui-tabs [tabs]="abasDoCadastro" [activeId]="abaAtiva()" label="Seções do cadastro do cliente"
        panelId="cliente-painel" (select)="abaEscolhida.set($event)"></app-tabs>
    }
    <div id="cliente-painel" [attr.role]="mostrarAbaIntegracoes() ? 'tabpanel' : null">
    <div [hidden]="abaAtiva() !== 'dados'">
    <div class="row g-3 mb-4">
      <div class="col-md-6">
        <ui-form-field label="Nome Completo" ajudaCampo="cadastros.cliente.nomeCompleto" [required]="true" [errorMessage]="nomeError()" [control]="form.get('nome')">
          <input id="cc-nome" type="text" class="form-control" formControlName="nome" placeholder="João da Silva">
        </app-form-field>
      </div>
      <!-- … -->
    </div>
    <ui-form-actions
      [cancelRoute]="rotaLista"
      [submitText]="isEditMode ? 'Atualizar' : 'Salvar'"
      [submitDisabled]="loading()">
    </app-form-actions>
    </div>
    @if (abaAtiva() === abaIntegracoes) {
      <app-integracoes-do-cadastro tipo="Cliente" [cadastroId]="clienteId ?? null" [fontes]="fontesDeIntegracao" />
    }
    </div>
  </form>
</app-form-page>
```

---

## Configuração

**Referência da página:** `modules/pagamentos/configuracoes/configuracoes-pagamentos.component.html`.
Faturas segue a mesma composição. **Referência do hub:**
`modules/configuracoes/configuracoes-page.component.html`. Os outros hubs (`cadastros`,
`admin/configuracao`, `relatorios/catalogo`) seguem a mesma.

**Hub:** `ui-page-header` mais `ui-catalog-hub` (busca, categorias e cards). Nada mais.

**Página de configuração:**

1. **`<section>`** com **`ui-page-header`** ("Configurações · Pagamentos"), sem ações no cabeçalho e
   sem card em volta da página.
2. Estado de leitura com `ui-alert-strip` (erro, com Tentar novamente), `ui-skeleton` ou
   `ui-empty-state`.
3. Resumo do estado (`ui-alert-strip` sucesso ou aviso) logo abaixo do cabeçalho.
4. O conteúdo em **componentes do kit** (`app-provider-list`, `app-integracoes-do-cadastro`). Cada
   política fica numa **seção com `<h2>`** e descrição, e o salvar/descartar fica dentro da própria
   seção.
5. "Voltar ao módulo" embaixo, à esquerda (`border-top pt-3 mt-4`).

**Proibido:** KPI, `ui-form-page` (configuração não é entidade), e card envolvendo a página inteira.

**Divergência conhecida:** páginas de configuração do SuperAdmin antigas usam `<form class="card p-4">`
mais `ui-form-actions`: um formulário único num card, que veio antes da referência. Vale para o arquivo
que você já está tocando: padronize só ele.

```html
<!-- modules/pagamentos/configuracoes/configuracoes-pagamentos.component.html -->
<section class="cfg-pagamentos">
  <ui-page-header
    title="Configurações · Pagamentos"
    subtitle="Gateways que recebem os pagamentos da sua empresa e as credenciais de cada um." />

  @if (falhaDeLeitura()) {
    <ui-alert-strip type="danger" [assertive]="true" ctaLabel="Tentar novamente" (ctaClick)="recarregar()">
      Não foi possível carregar as configurações de pagamento.
    </app-alert-strip>
  } @else if (carregando()) {
    <!-- … ui-skeleton … -->
  } @else {
    <!-- … resumo em ui-alert-strip … -->
    <app-provider-list
      rotulo="Gateways de pagamento"
      rotuloHabilitado="Habilitado para novas cobranças"
      descricaoDisponibilidade="Gateway desabilitado não aparece no checkout."
      [provedores]="provedores()"
      [acoes]="acoes"
      [extensao]="extensaoCobranca()"
      (falha)="notificarFalha($event)" />
    <!-- … seções com <h2> … -->
  }
</section>
```

---

## Detalhe

**Referência:** `modules/pedidos/detalhes/detalhes-pedido.component.html`. É gaveta quando aberto da
lista e página na rota `:id` (`[modo]`). Faturas montam o mesmo casco como gaveta dentro de
`listar-faturas`.

**Detalhe de documento (Pedido, Fatura, Pagamento):** o **`ui-detail-shell`** é a página inteira. Ele
recebe o selo do tipo, o título, o status, a chave copiável, os fatos, as abas, a ação primária e a
secundária, o menu (`detalheMenu`) e as marcas (`detalheMarcas`). Os campos de leitura ficam em
`ui-field-list`/`ui-field`. Mesmo casco nos dois portais.

**Proibido:** montar o detalhe de documento com `ui-page-header` mais `div.card` Bootstrap, ou abrir o
"Ver detalhes" como modal.

**Detalhe que não é documento** (ficha do cliente no SuperAdmin, lote de cancelamento): usa
`ui-page-header` com ações em `uiPageActions`, `ui-tabs` e `ui-field-list`. Não há conformidade para
ele.

```html
<!-- modules/pedidos/detalhes/detalhes-pedido.component.html -->
<ui-detail-shell
  tipo="Pedido"
  [titulo]="it ? tituloExibicao(it) : ''"
  [status]="it ? pedidoStatus(it) : undefined"
  [statusLabel]="it ? pedidoStatusLabel(it) : undefined"
  chaveRotulo="Protocolo"
  [chave]="it?.protocolo"
  [fatos]="fatos()"
  [abas]="abas()"
  [aba]="activeTab"
  (abaChange)="setTab($any($event))"
  [acaoPrimaria]="acaoPrimaria()"
  [acaoSecundaria]="acaoSecundaria()"
  [modo]="modo()"
  [voltarPara]="[paths.pedidos, 'listar']"
  [carregando]="loading()"
  [erro]="mensagemDeErro()"
  (primaria)="acionarPrimaria()"
  (secundaria)="sincronizar()"
  (fechar)="fechar.emit()"
  (tentarNovamente)="carregar()">
  <!-- … ui-status-chip detalheMarcas · ui-action-menu detalheMenu · corpo por aba … -->
</app-detail-shell>
```

---

## Decisões dentro da tela: escolher, aplicar em massa, avisar

Três padrões que valem em qualquer arquétipo.

**1. Valor único com documentos divergentes: a tela sugere, o operador escolhe.** Quando o documento
declara um valor só e os itens divergem (por exemplo, a categoria fiscal do pedido, com itens de
categorias diferentes), não recuse. Use um `select` com a **lista fechada** dos valores que os
documentos trazem e o predominante **pré-selecionado**: maior valor somado; empate, maior quantidade. O
rótulo diz o critério ("Categoria do pedido (predominante)"). Se não há candidato, o campo some. Se há
um só, o campo aparece mesmo assim: o operador vê o que vai ser declarado. Referência:
`modules/pedidos/novo/novo-pedido-form-expansivel.component.html` (`#pedido-categoria`).

**2. Bloco aplicado em massa: pré-seleção não grava sozinha.** Um bloco que vale para várias linhas
(Entrega e Itens do lote) segue três regras:
- abre com o valor vigente ou o padrão **já selecionado** (Itens: a categoria padrão do cliente);
- enquanto há edição ou pré-seleção não gravada, mostra o estado ("Ainda não aplicada às linhas.");
- só grava em **"Aplicar às linhas não enviadas"**, com "Descartar" ao lado.

Gravar ao abrir passaria por cima do que já foi aplicado e do ajuste feito em cada linha. Entre o bloco
e a edição da linha pelo assistente, vale o que foi gravado por último. Referência:
`modules/faturas/lote-faturamento/lote-faturamento.component.html` (blocos Entrega e Itens).

**3. Regra que ainda não é confiável: avise, não bloqueie.** Quando o sistema só consegue dizer
"provavelmente" (por exemplo, "esta fatura provavelmente será recusada pelo gateway quando o cartão é
de outro país"), use `ui-alert-strip type="warning"` junto da ação, com o motivo vindo do servidor. O
botão continua habilitado. O bloqueio só entra quando a regra for certa, e aí ele passa pelo gate de
passo, não pela tela.

Recusa que o servidor faz antes de enviar (por exemplo, `cst_incompativel_com_regime`) chega como 422
**no campo**. A tela mostra a recusa ali, como qualquer erro de validação: não é toast genérico.

---

## Estados da tela: falha, vazio e sem leitura

Falha de leitura não pode parecer estado normal. Antes de entregar uma tela, responda cada linha:

| Pergunta | Regra | Referência |
|---|---|---|
| A leitura falhou? | Mostre o **motivo real** (o do servidor, por `extrairMensagemErro`) e **"Tentar novamente"** no lugar do conteúdo, **sem desmontar a toolbar nem os filtros**. | `modules/pedidos/listar/listar-pedidos.component.html` (`state.error()`); `shared/pagination/paged-list-state.ts`; `ui-read-state` |
| Há formulário editável depois da falha? | **Nunca** com o valor padrão. Configuração que não carregou mostra o alerta, não o formulário: o operador poderia salvar o padrão por cima do que está gravado. | `modules/pagamentos/configuracoes/configuracoes-pagamentos.component.html` (`falhaDeLeitura()`) |
| A leitura de pendências falhou? | **Nunca "Nada pendente".** O ramo de erro vem antes do vazio. | `modules/pendencias/pendencias.component.html` (`@if (erro())` antes de `@else if (vazio())`) |
| Vazio por causa do filtro? | **Nunca** "Nenhum cadastrado" nem "cadastre o primeiro": é `vazioComFiltro`, com "Limpar busca e filtros". Só `vazioSemFiltro` fala de cadastro. | `paged-list-state.ts` |
| Indicador sem leitura? | Mostra **"—" com o motivo**, nunca zero. Zero quer dizer "li e é zero". | `ui-kpi-card` (`value` nasce `—`); serviço fora do ar é "indisponível", nunca limite zero |

---

## Links que levam à lista: o filtro vai junto e o número bate

Resumo, pendência e atalho do Painel que apontam para uma lista levam o filtro na URL. O número que o
resumo mostra é o que a lista mostra ao chegar. Os dois usam a mesma definição.

- **A lista lê o filtro da URL.** A de pedidos aceita `?tab`, `?status`, `?termo`, `?dataInicio`,
  `?dataFim` e outros (`modules/pedidos/pedido-filtro-na-url.ts`, sobre `shared/pagination/filtro-na-url.ts`).
  Dia é `yyyy-MM-dd`, nunca `Date`.
- **Pendências** montam o link em `modules/pendencias/rota-da-pendencia.ts`: `?status=Atrasado` com o
  mesmo limiar que o servidor usou para contar (`atrasadoHaMaisDeDias`), `?aba=falha` no pagamento,
  `?aba=cadastro` na ficha do cliente. Sem tela no portal, o destino é `null` e o link não é oferecido.
- **O Painel** abre o relatório no mesmo período que mostra: `?dataInicio&dataFim` vêm de
  `janelaDoPeriodo`, que repete o recorte do servidor (`modules/dashboard/janela-do-periodo.ts`).
- **Link de seção do Painel** é `<a uiButton variant="secondary" appearance="ghost" size="sm">` com o
  texto ("Ver todos", "Ver relatório") e `<ui-icon name="arrow-right" size="14">` depois dele. Fica no
  `dashboard-section-header` (ou no cabeçalho do card), à direita do título, com `aria-label` que nomeia
  o destino. Referência: `modules/dashboard/dashboard/dashboard.component.html`.

---

## Checklist e tela de ação leem a mesma regra

O passo dos Primeiros passos vem pronto do servidor, pelo mesmo motor nos dois portais: título,
`obrigatorio`, `concluido`, pendências e `rotaCorrecao`. A tela ordena e desenha. **"Fazer agora" leva a
`rotaCorrecao`, a tela onde dá para agir**, e não a uma lista que só mostra o problema; depois do
clique, o balão aponta o campo (`core/services/guia-de-onboarding.service.ts`). Se a tela de destino
reimplementa a regra de "concluído", checklist e tela passam a discordar.

Referência: `modules/onboarding/primeiros-passos/primeiros-passos.component.html`. A "Dispensada" de
etapa opcional está em [02-ui-kit.md](02-ui-kit.md), "Checklist e Primeiros passos".

Conformidades que valem a pena ter:

- `minha-assinatura-nao-decide-regra.conformity.spec.ts`: a tela de assinatura apresenta o que o
  servidor decidiu, sem relógio do navegador, limiar de cota literal, crédito ÷ preço nem URL da rota
  para saber o portal.
- `guia-aponta-campos-existentes.conformity.spec.ts` (em `modules/onboarding/`): todo campo-alvo do
  balão existe na tela de destino.

Não há conformidade que cruze "checklist × tela de ação" em geral. Tela nova que lê a mesma regra do
checklist entra na revisão, e o teste de conformidade da própria tela é bem-vindo.

---

## Conta e cobrança: recusa do gateway, "ver como" e autocadastro

**Recusa honesta do gateway de pagamento.** Quando o gateway recusa a chave da plataforma, cada lado lê
a verdade que pode agir sobre:

- **SuperAdmin:** `ui-alert-strip type="danger"` assertivo **acima das abas** da tela do gateway, com
  **data e hora** da recusa (`dd/MM/yyyy HH:mm`), o efeito (nenhuma cobrança nova nasce, ninguém compra
  crédito nem contrata) e onde trocar a chave. Some quando a chave ou o ambiente é salvo pela tela.
- **Cliente:** a mensagem do servidor diz que o meio de pagamento está fora do ar por configuração da
  plataforma, que a falha ficou registrada para a equipe e que nada foi cobrado. Não promete "tente em
  instantes": repetir não resolve, só a troca da chave resolve. A tela mostra o texto do servidor, não o
  reescreve.

**"Ver como".** Faixa fixa no topo do shell (`app-faixa-ver-como`, sobre o `app-faixa-de-sessao` do kit)
com tom de aviso: quem é o alvo, "somente leitura", a **hora em que expira** e o botão **Encerrar**
(desabilita enquanto encerra). A recusa de escrita (403 em POST/PUT/PATCH/DELETE) avisa **uma vez só**
por janela e fica marcada para a tela não repetir como erro. Referências:
`shared/components/faixa-ver-como/faixa-ver-como.component.ts`, `core/interceptors/http-error.interceptor.ts`.

**Autocadastro avisa antes do envio.** A conta só nasce do clique no link de confirmação, e e-mail
errado é cadastro que nunca se conclui. O aviso (`ui-alert-strip type="info"`) fica **junto do campo de
e-mail**, ligado por `aria-describedby`, não depois do envio. Referência:
`modules/auth/register/register-cliente.component.html`.

---

## A conformidade (`shared/conformidade/arquetipo-de-tela.conformity.spec.ts`)

Ela lê os templates (`.component.html` e o `template:` inline) de `src/app/modules` e cobra o que dá
para verificar no texto sem falso positivo:

| Regra | O que reprova |
|---|---|
| `ASSISTENTE_EM_FORM_PAGE` | `ui-wizard-steps` e `ui-form-page` no mesmo template |
| `ASSISTENTE_SEM_PAGE_HEADER` | assistente sem `ui-page-header` (fora de `ui-dialog`) |
| `ASSISTENTE_SEM_STEP_FOOTER` | assistente sem `ui-step-footer` |
| `ASSISTENTE_SEM_COLUNA_LATERAL` | `ui-wizard-steps` fora de `.ui-wizard-sidebar` |
| `FORM_PAGE_FORA_DE_CADASTRO` | `ui-form-page` sem `<form>`, ou com paginação, assistente ou KPI |
| `LISTAGEM_COM_KPI_NO_TOPO` | `ui-kpi-card`/`ui-kpi-grid` antes da tabela da listagem |
| `LISTAGEM_COM_TABELA_EM_CARD` | `ui-table` dentro de `ui-card`/`div.card`, sem exceção |
| `LISTAGEM_COM_ABAS_ABAIXO_DA_TOOLBAR` | `ui-tabs` de topo dentro ou depois do `ui-list-toolbar` |
| `LISTAGEM_COM_FILTRO_FORA_DA_TOOLBAR` | `ui-filter-*` fora da toolbar (na gaveta pode) |
| `DETALHE_DE_DOCUMENTO_SEM_DETAIL_SHELL` | `detalhe*` dos módulos de documento sem `ui-detail-shell` |

O que já existe fora do padrão está em `arquetipo-de-tela.baseline.json`, uma linha por (arquivo, regra)
com o motivo. A baseline **só encolhe**:

- violação nova reprova;
- tela corrigida tem de sair da baseline no mesmo commit, porque a entrada órfã reprova;
- regra zerada não aceita linha.

Também há um piso anti-cegueira (templates, listagens, assistentes e detalhes de documento), uma
sabotagem por regra, e um teste em que **as telas de referência passam limpas**. Se a referência mudar,
o teste diz.

O que **não** é verificável no texto continua sendo revisão: a aba ter contagem, as ações estarem no
cabeçalho, o título não repetir ícone onde a referência não tem, e um card de seção não virar casca de
página.
