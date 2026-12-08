# 7. Navegação: menu, hubs, busca do cabeçalho e breadcrumbs

Uma fonte só: o modelo do menu em `src/app/core/services/navegacao.service.ts`
(`MENU_EMPRESA`, `MENU_CLIENTE`, `MENU_SUPER_ADMIN`). A barra lateral, a barra superior, a busca do
cabeçalho (Ctrl+K) e os breadcrumbs leem dele — menu divergente entre elas é bug.

As regras abaixo são cobradas por `src/app/core/services/navegacao-regras.conformity.spec.ts`. Regra
nova de navegação nasce ali.

## Onde uma tela nova mora — três perguntas

| A tela é… | Mora em | Exemplo |
|---|---|---|
| lista de trabalho diário | **item de menu**, no grupo da intenção de uso | Pedidos, Faturas, Pagamentos |
| ação sobre algo que já existe | **dentro dele**: botão, ação da linha, gaveta | Cancelamentos (lista de Pedidos), Motivos de devolução |
| ajustar e esquecer | **card de hub** (Cadastros, Configurações, Configuração da plataforma) | Alçadas, Webhooks, Provedores de entrega |

Não existe "dois caminhos para a mesma tela": o que virou card de hub sai do menu e acende o item do
hub por `rotasRelacionadas`.

## Tamanho

- **Até 6 itens por grupo e 5 grupos por portal.** Estourou: o grupo racha por domínio ou o conteúdo
  vira hub.
- Acima de 5 grupos o menu deixa de ser lista: passa a **trilha de domínios + painel** (decisão de
  desenho a registrar em ADR antes).
- Cadastros, Configurações e Suporte ficam no **rodapé fixo** da barra; a assinatura do plano fica no
  menu do avatar (é conta, não operação).

## Alcance

Toda rota folha é alcançável por menu, hub, ação da busca ou um botão declarado em
`ALCANCAVEIS_POR_OUTRO_CAMINHO` (com o caminho que leva até ela). Detalhe e formulário (`:id`, `novo`,
`editar`, `listar`…) de uma tela alcançável contam como alcançáveis. Rota que só abre digitando a URL
reprova o teste.

## Paridade entre portais

Item do backoffice da empresa cuja tela existe no portal do cliente está no menu do portal, com o mesmo
rótulo. Só um ADR dispensa um lado.

## Badges

Só contagem que pede ação (recusados, vínculos pendentes, pendências). Total de documento não é badge.

## Módulo fora do plano

O item principal do módulo (`contratavel`) não some: aparece esmaecido com o selo "contratar" e leva a
`modulo-nao-contratado/:modulo`, que explica o módulo e manda para a assinatura. Itens derivados somem.

**Só o contratável fora do plano aparece com "contratar".** Quem decide é o servidor, por
`capacidades.contratavel(...)`: o estágio do módulo governa a venda e o `Ativo` governa o acesso.

| Situação do módulo para o tenant | No menu | Na assinatura / contratação |
|---|---|---|
| No plano (ou piloto habilitado pelo SuperAdmin) | item normal | já contratado |
| Fora do plano e **Disponível** | esmaecido, selo "contratar", leva a `modulo-nao-contratado/:modulo` | oferecido |
| **Em implantação** e fora do plano | **some** | **some** como oferta |

Regras para a tela:

- **Não ofereça "contratar" para módulo em implantação**, nem em menu, nem em banner, nem em card de
  contratação. O servidor já o tira da lista de contratáveis; a tela não decide isso sozinha.
- **Quem recebe o módulo como piloto o usa normalmente**: o item aparece sem "contratar", porque o
  acesso sai do `Ativo`.
- Antes de a capacidade carregar (`carregadas()`), o item fora do plano some, para não piscar
  "contratar" num módulo que o cliente tem (`aplicarFiltro` em `core/services/navegacao.service.ts`).
- A página explicativa só abre para módulo contratável: `core/guards/modulo-contratavel.guard.ts`.

## Orientação do usuário novo: só os Primeiros passos

**Não recrie tour guiado.** Tour de 4 a 6 passos no primeiro acesso escurece a tela e anda pelos passos
sem destacar nada; já saiu uma vez por pedido do produto. A orientação é uma só: a tela **Primeiros
passos** (`modules/onboarding/primeiros-passos/`), com o banner de pendência e, ao clicar em "Fazer
agora", um balão que aponta o campo na tela de destino
(`core/services/guia-de-onboarding.service.ts`). Outro caminho de orientação por cima desse é decisão
de produto: pergunte.

## Busca do cabeçalho e breadcrumbs

- A busca (Ctrl+K abre a paleta de comandos) é gerada do modelo: telas do menu e dos hubs, **ações**
  (`core/navegacao/acoes-rapidas.ts`), documentos (`GET /global-search`, a partir de 3 letras) e
  recentes — sempre filtrada por portal, papel e módulo contratado. Rota de módulo compartilhado sai de
  `destino()` do `ModuloBasePathService`, ou `null` quando a tela não existe no portal — e então o link
  não é oferecido. Nunca de caminho absoluto de backoffice nem de rota de portal escrita à mão (a
  catraca `destino-de-tela-so-pelo-modulo` cobra).
- Breadcrumb tira o rótulo da tela do mesmo modelo (`core/navegacao/telas-conhecidas.ts`) ou de
  `SEGMENT_LABELS` (`breadcrumb.service.ts`); todo segmento de rota precisa de rótulo (o teste cobra).
  Migalha intermediária só é link se for tela de verdade.

## Componentes

Os componentes visuais não injetam serviço do app — recebem tudo por `input()`/`output()`. O menu
lateral, a barra que o envolve (`ui-barra-lateral`: marca, menu, rodapé) e a paleta moram no `@app/ui`
e são os mesmos nos outros aplicativos (`app-console-shell`, `ui-navbar [searchProvider]`); só a barra
superior (`nav-barra-superior`) segue em `src/app/shared/components/nav-shell/`, porque só o app
principal tem menu superior:

| Componente | Recebe | Emite |
|---|---|---|
| `ui-nav-lateral` | `grupos` (grupo sem `titulo` = lista plana), `rodape`, `destaque`, `rotaAtiva`, `recolhida`, `permiteFixar` | `escolher` |
| `app-nav-barra-superior` | `grupos`, `rodape`, `destaque`, `rotaAtiva` | `escolher` |
| `ui-paleta-de-comandos` | `aberta`, `provedor` (`ProvedorDaPaleta`), `consultaInicial` | `escolher`, `fechar` |

Fixados e grupos recolhidos passam pela classe injetável `PreferenciasDeNavegacao`; o app a implementa
com as preferências do usuário no servidor (`PreferenciasDoMenuService`). Os containers do app
(`app-sidebar`, `app-topnav`, `app-casca`) fazem a ponte com `NavegacaoService`, `MenuVisualService` e
`BuscaDoCabecalhoService`.
