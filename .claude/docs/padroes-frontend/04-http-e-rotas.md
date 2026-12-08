# 4. HTTP, erro e rotas

> Parte de [PADROES-FRONTEND.md](../PADROES-FRONTEND.md). Adapte caminhos e nomes ao seu projeto.

## A camada: serviço devolve `Observable` via `ApiService`

Todo serviço de dados injeta um `ApiService` (embrulho fino do `HttpClient`); `HttpClient` cru fica
só para casos de exceção. O componente embrulha o serviço em `rxResource` (ver
[01-componente.md](01-componente.md)).

```ts
// src/app/modules/pedidos/services/pedido.service.ts
obterPorId(id: string): Observable<Pedido> {
  return this.api.get<Pedido>(`${this.apiUrl}/${id}`);
}

criar(request: CriarPedidoRequest): Observable<Pedido> {
  return this.api.post<Pedido>(this.apiUrl, request);
}

atualizar(id: string, request: AtualizarPedidoRequest): Observable<Pedido> {
  return this.api.put<Pedido>(`${this.apiUrl}/${id}`, request);
}

ativar(id: string): Observable<void> {
  return this.api.post<void>(`${this.apiUrl}/${id}/ativar`, {});
}

desativar(id: string, inativarEmTodos = false): Observable<void> {
  const query = inativarEmTodos ? '?inativarEmTodos=true' : '';
  return this.api.post<void>(`${this.apiUrl}/${id}/desativar${query}`, {});
}
```

Ativação de cadastro é sempre o par explícito `POST {id}/ativar` e `POST {id}/desativar`, idempotente.
Não há rota de alternar: quem escolhe o verbo é a tela, pelo estado da linha.

## Base URL

`environment.apiUrl` — URL absoluta em dev, `/api` relativo em produção (o proxy reverso roteia).
Sem token de injeção para a URL e sem `proxy.conf.json`.

> Se a API tem versões (`api/v1`) e o front usa a família sem versão, registre isso num ADR como o
> estado atual, não como "migração em andamento". Escolha uma família e use só ela.

## Dois interceptors

Registrados em `src/app/app.config.ts`:

```ts
provideHttpClient(withXhr(),
  withInterceptors([authInterceptor, httpErrorInterceptor])
),
```

**`authInterceptor`** (`core/interceptors/auth.interceptor.ts`) — não é JWT em header: é **cookie
HttpOnly**. Põe `withCredentials: true` em tudo, injeta um cabeçalho próprio (`X-App-Request: '1'`)
em POST/PUT/PATCH/DELETE (CSRF via preflight) e discrimina 401 de sessão vs 401 de aplicação.

**`httpErrorInterceptor`** — toast global **só** para status 0 (rede), 403 em mutação e 5xx, com
dedupe de alguns segundos. **4xx de domínio fica com a tela** — é ela que sabe o que dizer. Opt-out
por `HttpContextToken IGNORAR_ERRO_HTTP_GLOBAL`, usado em poucos lugares.

Não existe interceptor de tenant nem de loading: o tenant vem no cookie e o loading é da tela.

## Erro: Problem Details, lido por util — nunca cru

O backend devolve Problem Details (RFC 9457) e o front lê isso por um util do kit, em todo lugar.

```ts
// projects/ui/src/lib/problem-details.util.ts (importado de '@app/ui')
export function extrairMensagemErro(error: unknown): string {
  const corpo = corpoDoErro(error);
  const erros = corpo?.erros ?? [];

  let mensagem = corpo?.detail?.trim();

  if (MENSAGENS_GENERICAS_DE_VALIDACAO.has(mensagem ?? '') && erros.length > 0) {
    const especifica = juntarViolacoes(erros);
    if (especifica) {
      mensagem = especifica;
    }
  }

  if (!mensagem && erros.length > 0) {
    mensagem = juntarViolacoes(erros);
  }
  if (!mensagem) {
    mensagem = corpo?.erro?.trim();
  }
  if (!mensagem) {
    mensagem = MENSAGEM_ERRO_FALLBACK;
  }

  const correlationId = corpo?.correlationId?.trim();
  return correlationId ? `${mensagem} (ref. suporte: ${correlationId})` : mensagem;
}
```

Os utilitários: `extrairMensagemErro`, `extrairErrosValidacao`, `aplicarErrosNoForm`,
`temCodigoErro`. O util também desembrulha o `ResourceWrappedError.cause` do `rxResource` — é o que
faz `rxResource` e Problem Details conviverem. Mora no `@app/ui` para alcançar também os outros
aplicativos do ecossistema (consoles internos), e lê envelopes legados (`{ message, errors }`,
`{ erro }`) se existirem.

**Ler `error.error.detail`/`.erros`/`.message` na mão é bloqueado por regra de lint custom**
(`eslint.config.mjs`), com allowlist congelada dos arquivos legados num JSON
(`eslint-legacy-raw-error-access.json`). Arquivo novo não entra na lista; a lista só encolhe.

Resíduo aceito: o `authInterceptor` lê `error.error.success === false` como discriminador de 401 —
**intencional**, não dívida. Comente assim todo resíduo que a lint deixa passar.

## Tipagem dos DTOs

Duas casas: a interface **dentro do próprio `*.service.ts`**, colocalizada com quem consome (padrão
dominante), e arquivos `*.model.ts` sob `shared/models/` e `core/models/` para o que várias telas
compartilham. Não use `*.dto.ts`/`*.types.ts`.

Se não há geração a partir do OpenAPI, o espelhamento é manual, e se anota em comentário:

```ts
/** Resposta do gating de fechamento — espelha PodeFecharPedidoDto do backend. */
```

## Rotas: lazy 100%

Toda rota é `loadComponent` ou `loadChildren`; **zero `component:` eager**. Preload próprio:
`withPreloading(PreloadNoOciosoStrategy)`, com opt-out por `data: { preload: false }`.

```ts
// src/app/app.routes.ts
{
  path: 'pedidos',
  canMatch: [requerCapacidade(CAPACIDADES.Pedidos)],
  loadChildren: () => import('./modules/pedidos/pedidos.routes').then(m => m.PEDIDOS_ROUTES),
  canActivate: [authGuard, aceiteVigenteGuard, backofficeGuard]
},
```

A ordem importa: `canMatch` decide se a rota **existe** para esse tenant (capacidade do plano
contratado), `canActivate` decide se **este** usuário entra.

## Guards típicos

Todos funcionais (`CanActivateFn`/`CanMatchFn`) em `src/app/core/guards/`:

| Guard | O que faz |
|---|---|
| `dirtyFormGuard` | `CanDeactivateFn` — confirma saída com form sujo; libera se a sessão expirou |
| `roleGuard` | lê `route.data['roles']`, redireciona `/unauthorized` |
| `backofficeGuard` | manda o usuário do portal do cliente para o portal dele; o admin da plataforma para `/admin` |
| `authGuard` | exige autenticação, preserva `returnUrl` |
| `aceiteVigenteGuard` | gate de aceite vigente dos termos, **fail-closed** |
| `escritaDeCadastroGuard` | papel de escrita por portal |
| `requerCapacidade` | `CanMatchFn` fábrica — capacidade do plano |
| `podeFecharGuard` | consulta o backend, **fail-open** deliberado |
| `superAdminGuard` | protege `path: 'admin'` |
| `devOnlyGuard` | `!environment.production` (styleguide) |

**Não existe `tenantGuard`** — o eixo de tenant vem por cookie + um `PortalAtualService`.

Repare que `aceiteVigenteGuard` é fail-**closed** e `podeFecharGuard` é fail-**open**: a escolha é
por guard, e está assinada no código de cada um. Ao criar guard novo, declare qual das duas você
escolheu e por quê.

**Fail-closed do aceite não é "mandar para o aceite".** Não conseguir verificar não é ter pendência:
o serviço repete a consulta quando a falha é indisponibilidade passageira (status 0, 500, 502, 503,
504, com espera crescente entre as tentativas), e se persistir — ou se a falha for de outro tipo
(403 sem código, 400…) — o guard leva a `/servico-indisponivel?returnUrl=…`. Essa tela não libera
nada (o destino passa de novo pelo guard), diz que o servidor está indisponível, tenta de novo
sozinha e volta à URL pretendida quando a verificação responde; só vai a `/aceite-termos` quem tem
termo pendente de fato. Já o 403 `ACEITE_PENDENTE` no meio da sessão (termo publicado com o usuário
logado) é tratado no `httpErrorInterceptor`: invalida o cache e navega para `/aceite-termos`, uma
vez e sem toast. O backend distingue as duas causas pelo código em `erros[].codigo`: pendência real
é 403 `ACEITE_PENDENTE`; falha da própria verificação do gate (banco fora) é 503
`ACEITE_INDISPONIVEL` — fail-closed sem afirmar pendência, e o front a trata como indisponibilidade
passageira.

**O bloqueio do aceite é proporcional ao documento** — não é um gate só. Exemplo:

| Documento | O que bloqueia |
|---|---|
| **Contrato** | o fechamento de pedidos do tenant, além do acesso do Admin |
| **Aditivo de dados** | o acesso do **Admin do tenant** — quem representa a empresa |
| **Termos de Uso** | o acesso de **qualquer usuário** |
| **Privacidade** | nada — é informativa |

Publicar um aditivo novo por troca de infraestrutura leva o representante da empresa a uma tela de
aceite, não a operação inteira a uma parada. Mantenha o vocabulário canônico (contrato, aditivo,
aceite) no glossário do contexto de identidade.

## Portais e prefixos

`Portal = 'empresa' | 'cliente' | 'admin'`.

- **O backoffice da empresa é a raiz** (`/dashboard`, `/pedidos`, `/cadastros`…), sem prefixo e
  **sem `data.portal`** — é o default do `PortalAtualService`.
- `/admin` → `data: { portal: 'admin' }`, tudo sob `superAdminGuard`.
- `/portal/cliente` → shell própria + filhos.

A assimetria é deliberada e explicada no próprio arquivo de rotas: declarar `portal: 'empresa'` em
toda raiz seria ruído por uma informação que a ausência já dá.

No eixo HTTP o mesmo serviço serve os dois portais trocando o prefixo:

```ts
// src/app/shared/utils/url-por-portal.util.ts
export function resolverUrlPorPortal(portal: PortalAtualService, caminhoBackoffice: string): string {
  return portal.ehPortalDoCliente
    ? `/cliente${caminhoBackoffice}`
    : caminhoBackoffice;
}
```

O portal **reusa as telas do backoffice** em vez de duplicá-las — trave isso com um teste de
conformidade (`portal-reusa-telas-do-backoffice.conformity.spec.ts`).
