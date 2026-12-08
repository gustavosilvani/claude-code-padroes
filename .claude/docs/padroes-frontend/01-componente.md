# 1. Componente

> Parte de [PADROES-FRONTEND.md](../PADROES-FRONTEND.md).

## O componente canônico

```ts
// src/app/modules/pedidos/detalhe-drawer/pedido-detalhe-drawer.component.ts
@Component({
    selector: 'app-pedido-detalhe-drawer',
    imports: [UiButtonComponent, UiStatusChipComponent, UiDialogComponent],
    changeDetection: ChangeDetectionStrategy.OnPush,
    templateUrl: './pedido-detalhe-drawer.component.html',
    styleUrl: './pedido-detalhe-drawer.component.scss'
})
export class PedidoDetalheDrawerComponent {
  readonly pedido = input.required<Pedido>();

  readonly fechado            = output<void>();
  readonly decisaoRegistrada  = output<{ id: string; action: string; obs: string }>();

  private readonly svc = inject(PedidoService);

  readonly obs     = signal('');
  readonly obsErr  = signal(false);
  readonly saving  = signal<'aprovar' | 'rejeitar' | null>(null);
}
```

Sete decisões de uma vez: standalone implícito, `imports` explícito, OnPush, template e estilo em
arquivos separados, `input.required()`, `output()`, `inject()`, `signal()`.

## As regras e como conferir cada uma

| Regra | Como conferir |
|---|---|
| **Standalone**, sem `NgModule` | zero `@NgModule` em `src/`; bootstrap por `bootstrapApplication` (`main.ts`) |
| **OnPush sempre** | zero `ChangeDetectionStrategy.Default` |
| **`inject()`**, não constructor | constructor injection só onde `inject()` não alcança (um serviço de base, por exemplo) |
| **Control flow novo** | `@if`/`@for`/`@switch`; zero `*ngIf`/`*ngFor`/`ngSwitch` |
| **`templateUrl` + `styleUrl`** | template separado; inline só em micro-componente (chip, badge) |
| **Sufixo `.component.ts`** e seletor `app-` | todos os componentes do app |

**Não escreva `standalone: true`.** O default do Angular moderno já é standalone, então a opção só
aparece em código novo se alguém copiou legado. Os arquivos que ainda a declaram são resíduo.

**Use `styleUrl` (singular).** `styleUrls:` (array) sobrevive como legado; `styleUrl` é a forma
canônica do v17+.

## Signals são o alvo; decorators são o resto a migrar

| API | Signal | Decorator |
|---|---|---|
| entrada | `input()` / `input.required()` | `@Input()` |
| saída | `output()` | `@Output()` |
| view | `viewChild()` | `@ViewChild` |

O estado interno do componente já nasce em `signal()` e `computed()`. O que costuma sobrar migrar é
a **borda** do componente (input/output/viewChild), concentrada nos módulos mais antigos.

Em componente novo: `input()`/`output()`. Não misture os dois estilos no mesmo componente.

## Três famílias de ciclo de requisição

Os `.subscribe(` do app **não são uma coisa só**. Registre num ADR a decisão de partir em famílias,
cada uma com a sua primitiva:

| Família | Primitiva |
|---|---|
| **Leitura** (carregar lista, entidade por id, catálogo) | `rxResource` |
| **Ação imperativa** (salvar, emitir, cancelar, baixar) | um util de ação assíncrona (`acao-assincrona.util.ts`) |
| **Stream** (`router.events`, `valueChanges`, `currentUser$`, SSE) | `takeUntilDestroyed` / `toSignal` |

**Stream não é requisição**: é evento contínuo. Nem `rxResource` (que modela *uma* busca derivada de
signals) nem o util de ação (que modela *um* disparo) servem, e forçar qualquer um dos dois seria uma
costura que mente. Ficam como estão.

O critério é o mesmo do backend: **duas costuras com contrato próprio valem mais que uma costura que
mente sobre as duas.** Não tente um executor único.

### Ação: `AcaoAssincrona` é obrigatória em componente

`shared/utils/acao-assincrona.util.ts` resolve o liga/desliga do `busy` nos dois desfechos, a
notificação de falha e a continuação (`permanece`, `navega`, `fecha`). Duas entradas: `submeter`
(formulário, aplica as violações nos campos) e `executar` (o resto).

**`subscribe({` cru em `*.component.ts` reprova o build.** A conformidade
`core/services/acao-passa-pelo-module.conformity.spec.ts` varre os componentes de `src/app`:

- ação nova assinada na mão, em componente novo ou num arquivo que não estava na lista, reprova;
- a lista `PENDENTE_DE_MIGRACAO` guarda o que sobrou, **um motivo por arquivo que nomeia os
  membros** ("2 ações cruas em iniciarPolling, onSubmit"). Uma ação crua num membro novo de um
  arquivo da lista muda o motivo e reprova também;
- migrou o arquivo? Tire a entrada no mesmo diff, porque a entrada órfã reprova;
- stream de infraestrutura (`queryParamMap`, `valueChanges`, `router.events`, SSE) não é ação: o
  detector ignora pelo receptor e não precisa de entrada.

A lista só encolhe. **Não abra PR só para migrar a lista**: migre o arquivo quando você já está
nele, e leve a entrada da lista junto.

### Leitura: `rxResource` + `hasValue()`

O padrão é **serviço devolve `Observable`, componente embrulha em `rxResource`**.

```ts
// src/app/modules/pedidos/listar/listar-pedidos.component.ts
/** `rxResource`; o template guarda `@if (error() && !loading())`. */
readonly pedidosRecurso = rxResource({
  stream: () => this.svc.listar(),
  defaultValue: [] as PedidoDto[],
});

// `hasValue()` porque `value()` LANCA em estado de erro e estas telas leem a lista FORA do
// ramo de erro (KPI de cabecalho, contagem de aba, filtro). Engolir a falha com `catchError`
// esvaziaria o `error()` e o banner sumiria: aqui a lista cede, a mensagem fica.
readonly pedidos = computed(() => this.pedidosRecurso.hasValue() ? this.pedidosRecurso.value() : []);
readonly loading = this.pedidosRecurso.isLoading;
```

**`value()` lança em erro.** Toda leitura passa por `hasValue()` ou `catchError`, e depender da
ordem dos ramos do template deixa a tela a uma leitura nova de distância de quebrar. Travado por
`leitura-de-recurso-nao-lanca.conformity.spec.ts`.

`httpResource` **não é o padrão**: ele recebe URL e exigiria furar a camada de serviço. A maioria
das leituras chama por método de serviço, e só uma minoria por `api.get` inline. Os dois são a mesma
família; muda a porta de entrada, não a decisão. Quem usar `httpResource` deixa um comentário
dizendo por quê.

### A leitura que NÃO vira recurso: a que semeia formulário

Quando o `next` escreve num signal que o **formulário depois edita** (`config.update(...)` numa tela
de configuração), o recurso passaria a ser dono do valor, e um `reload()` **descartaria o que o
usuário digitou**. Ali a leitura é semente de rascunho, não recurso.

Detectar isso automaticamente **não funciona**: varreduras sucessivas classificaram errado. Ao
migrar leitura para `rxResource`, leia o site; o custo real da migração é esse, não a troca em si.

## OnPush: cheque a detecção ANTES de culpar o dado

Quando a UI mostra dado velho depois de uma atualização (preview não atualiza, filtro não reflete,
prefill vazio), verifique **primeiro**:

- falta `cdr.detectChanges()`/`markForCheck()` depois de update assíncrono;
- **mutação de array/objeto** (`push`/`splice` na mesma referência): OnPush só reage a referência
  nova; use spread (`[...arr]`) ou signals.

É causa raiz recorrente: vários bugs de "preview não atualiza" e "filtro não reflete" já foram
diagnosticados no começo como dado nulo e eram OnPush.

## Nomenclatura: não renomear os arquivos

A referência `naming-conventions.md` da skill oficial do Angular (v20+, "intent over role") manda
largar o sufixo `.component`. **Não vale aqui**: o rename em massa de centenas de arquivos contraria
as Golden Rules 3 (mudança cirúrgica) e 18 (disciplina de escopo). Se o seu projeto é novo, decida
isso antes do primeiro componente.

Detalhe de estilo sem padrão consolidado: a indentação do bloco `@Component` (2 ou 4 espaços). Siga o
arquivo que você está tocando.
