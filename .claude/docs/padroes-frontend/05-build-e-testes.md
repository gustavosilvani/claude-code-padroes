# 5. Build e testes

> Parte de [PADROES-FRONTEND.md](../PADROES-FRONTEND.md). Adapte caminhos e nomes ao seu projeto.

## Erro de tipo só aparece no build de produção

`vitest` e `ng lint` **passam com erro de tipo**. Só o AOT pega:

```bash
node node_modules/@angular/cli/bin/ng.js build --configuration=production
```

É o job do Angular no CI e a causa recorrente de pipeline vermelho pós-merge. Se mexeu em
`.ts`/`.html` do Angular, rode antes de declarar concluído.

**Se mexeu em `projects/ui/`, `npm run build:lib` primeiro** — a lib é consumida como
`file:dist/ui`.

Erros comuns: null coalescing (TS2322), módulo faltando no `imports`, tipo errado no template. Use
`??` para default e `?.` para acesso opcional.

> A skill oficial `angular-developer` manda rodar `ng build` no fim. **Aqui não serve** — tem que ser
> `--configuration=production`.

## Vitest (não Karma)

```bash
node node_modules/vitest/vitest.mjs run
```

A partir de `frontend/`. Use o caminho direto ao `.mjs`: o `node_modules/.bin/` some com frequência
quando sessões concorrentes rodam install, e aí `npx`, `npm test` e `ng` falham com "'vitest' não é
reconhecido" mesmo com o pacote instalado. O `.mjs` funciona nos dois estados; `npm install` na
pasta do app restaura o `.bin`.

Config: `jsdom`, `globals: true`, `maxWorkers` baixo (2), thresholds de cobertura (por exemplo
statements 90 / branches 85 / functions 89 / lines 91) que só sobem. O `src/test-setup.ts` faz
`initTestEnvironment` com `provideZonelessChangeDetection()` + `LOCALE_ID: 'pt-BR'`, e, se o projeto
veio de Karma/Jasmine, **shimma a API do Jasmine sobre `vi.fn()`** (`jasmine.createSpyObj`,
`spyOn(...).and.returnValue`) — herança da migração, não copie para código novo.

## Input com máscara: digite tecla a tecla, com detecção a cada tecla

`input.value = '5000'` com um único evento `input` não pega defeito de máscara. Digite um caractere por
vez e chame `fixture.detectChanges()` depois de cada um: é no ciclo de detecção que um `[value]` ecoando
o próprio signal reescreve o DOM. Já aconteceu de o valor total do pedido ir de 1200 para "12" e
"1,20" com a spec verde.

```ts
for (const ch of '120000') {
  input.value += ch;
  input.dispatchEvent(new Event('input'));
  fixture.detectChanges();
}
expect(input.value).toBe('R$ 1.200,00');
```

A máscara de moeda (`uiDecimalRtl`) é da **direita para a esquerda**: `1200` dá R$ 12,00. É o
comportamento de todas as telas. Se alguém reclamar da escala, explique antes de mudar.

## Padrão de teste: TestBed + função `setup` local

Não há mounting helper próprio: `TestBed.configureTestingModule`, `TestBed.createComponent` e
`TestBed.inject` direto.

Para HTTP: **`HttpTestingController`** + `provideHttpClientTesting`. Mock manual com `vi.fn()` é
para **serviços**, não para HTTP.

```ts
// src/app/core/services/aceite-vigente.service.spec.ts
describe('AceiteVigenteService', () => {
  let service: AceiteVigenteService;
  let httpMock: HttpTestingController;
  let userSignal: ReturnType<typeof signal<Usuario | null>>;

  function setup(usuarioInicial: Usuario | null = usuario()): void {
    userSignal = signal<Usuario | null>(usuarioInicial);
    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        { provide: AuthService, useValue: { currentUserSignal: userSignal.asReadonly() } },
      ],
    });
    service = TestBed.inject(AceiteVigenteService);
    httpMock = TestBed.inject(HttpTestingController);
  }
```

Fábricas de dados (`function usuario(over: Partial<Usuario> = {})`) são **locais por spec**, não
compartilhadas; cada spec tem o próprio `function setup(...)`.

## Nomes de teste: frase declarativa

Escreva o nome na língua do time. O formato **não** é `deve...` obrigatório como no backend: é
**frase na 3ª pessoa do presente descrevendo comportamento observável** — a maioria começa com verbo
de ação (`redireciona`, `bloqueia`, `libera`, `exibe`, `ignora`, `mantém`).

```ts
// src/app/modules/pedidos/services/pedido.service.spec.ts
it('usa endpoint administrativo para usuarios que nao sao do portal do cliente', () => {
  const { service, http, baseUrl } = setup(false);

  service.listar().subscribe((resultado) => expect(resultado).toEqual([pedido()]));
  let req = http.expectOne(baseUrl);
  expect(req.request.method).toBe('GET');
  req.flush([pedido()]);
});
```

`describe` leva o nome do símbolo, **com o ADR/ticket entre parênteses** quando existe:
`'aceiteVigenteGuard (ADR do aceite)'`, `'podeFecharGuard (ticket)'`.

**A marca do estilo: o nome carrega a razão, não só o fato.**

```
it('FAIL-CLOSED: falha de rede bloqueia em vez de liberar')
it('não aparece na navegação rápida — barra piscando é ruído, não informação')
it('compara hostname, não host — porta não faz o desvio disparar')
```

Escreva assim. Um nome que só diz o fato obriga quem lê a reconstruir o porquê a partir do corpo.

## Helpers compartilhados: poucos, e use-os

| Arquivo | Uso |
|---|---|
| `src/app/core/testing/portal-atual.double.ts` | double do `PortalAtualService` |
| `src/app/core/testing/recurso-http.ts` | `responderRecurso`, `falharRecurso`, `recarregarRecurso` |

O segundo existe justamente para spec de `rxResource`/`httpResource`. Ao escrever spec de tela com
recurso, use-o:

```ts
// src/app/core/testing/recurso-http.ts
/** Responde a busca do recurso e espera ele propagar. */
export async function responderRecurso<T>(
  fixture: ComponentFixture<unknown>,
  http: HttpTestingController,
  url: string,
  corpo: T,
): Promise<void> {
  http.expectOne(url).flush(corpo as object);
  await fixture.whenStable();
}
```

Não crie um diretório `test-utils/` paralelo: novo helper vai em `core/testing/`.
