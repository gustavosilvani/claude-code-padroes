# 8. O aplicativo (`mobile/`) — o segundo cliente

Se o projeto tem aplicativo móvel (React Native/Expo), ele mora fora do workspace Angular. Os componentes
são dele — exceção declarada à regra de visual único no kit —, mas a **decisão visual** e a **forma de
chamar a API** são as mesmas da web. Registre essa exceção num ADR.

## O que é compartilhado e de onde vem

| Decisão | Fonte única | Web | App |
|---|---|---|---|
| cor, tipografia, raio, espaçamento, sombra | `packages/tokens/src/tokens.json` | `_tokens.gerado.scss` | `@app/tokens` (`claro`/`escuro`) |
| receita de componente (forma, tipo, marca, tons, estados) | `packages/tokens/src/receitas.json`, conferida contra o kit | o componente do `@app/ui` (escrito à mão; `receitas.spec.ts` o compara) | `@app/tokens` (`receitasClaro`/`receitasEscuro`) por `useReceita` (`mobile/src/tema/receitas.ts`) |
| rotas e modelos | `packages/cliente-api/openapi.*.json`, gerados do código da API | — (adoção futura) | `@app/cliente-api` (`criarCliente`) |
| regra de negócio, de permissão | o servidor | o servidor | o servidor |

Se o ecossistema tem uma casca compartilhada de aplicativos web, o app móvel não a usa: a navegação, o
seletor de produto e o sino seguem o padrão do aparelho.

## Tela do app: sem regra

Uma tela só chama o cliente gerado e mostra o que o servidor devolveu. Mutação passa por `useAcao`, que
exige conexão e nunca enfileira; leitura passa por `EstadoDaConsulta`, que mostra o último estado
guardado em leitura, com a hora. Exemplo (`mobile/src/pedidos/responder.tsx`):

```tsx
const responder = useAcao(
  (t: string) => dados(cliente.POST('/api/pedidos/{id}/mensagens', { params: { path: { id } }, body: { texto: t } })),
  { invalidarAoConcluir: [chaveDoPedido(id)], aoConcluir: () => setTexto('') },
);
```

Quem decide quais ações aparecem é o servidor (`acoesPermitidas` no pedido, áreas em
`GET api/aplicativo/areas`); o app não repete limite de anexo, ordem de etapas nem rateio.

## Visual do app: parta do kit

Os componentes do app são dele, mas a forma é a do kit (spec `aplicativo-paridade-visual`):

1. **Antes de escrever**, abra o componente do kit (`frontend/projects/ui/src/lib/components/<nome>/`) e
   a receita dele em `packages/tokens/src/receitas.json`. O componente do app lê forma e tipografia da
   receita (`useReceita('cartao')`), nunca de literal.
2. **A PR cita o componente do kit consultado**, ou declara que o kit não tem equivalente e propõe a
   receita. Elemento sem equivalente que aparece em duas telas nasce no kit, com receita, antes da tela.
3. **Tela compõe, não desenha:** lista é `Cartao lista` com `Linha` (receita `linha-do-pedido`:
   separador sutil, título 500, meta `fs-xs`); cartão usa o cabeçalho (`titulo`, `direita`) e o rodapé
   (`rodape`) da receita `cartao`; mono só em número de documento, código e valor.
4. **Divergências permitidas: só toque e leitura**, cada uma com motivo no bloco `app` da receita.
   Exemplos:

| Receita | Parte | Divergência | Motivo |
|---|---|---|---|
| `botao` | `md` e `sm` | altura mínima 44 (kit 34) | alvo de toque (WCAG 2.5.5) |
| `interruptor` | linha | altura mínima 44 | a linha inteira é tocável |
| `opcoes` | item | altura mínima 44 | o item mínimo do kit, para toque |
| `cartao` | título do cabeçalho | `app-fs-lg` | o título não fica menor que o corpo de 16 |
| `cabecalho-de-secao` | seção | `app-fs-lg` | idem |
| `texto` | subtítulo | `app-fs-lg` | idem |
| `texto-marcado` | corpo | `app-fs-lg` | o corpo do app é 16; o do artigo da web, 14 |

## Conformidade do app (`mobile/src/conformidade/`)

Jest, como os specs de conformidade do Angular, cada regra com sabotagem: sem cor literal em tela, sem
`fetch` fora de `src/api/cliente.ts`, sem import de `frontend/`, sem lista fixa de áreas, sem cálculo de
negócio na tela, o token fora do cache, toda mutação por `useAcao`/`exigirConexao`, sem limite de anexo
no app.

**Forma e tipografia** (`forma-e-tipografia.spec.ts`): nos componentes com receita
(`ARQUIVOS_COM_RECEITA` em `arquivosDoApp.ts`) e nas telas, `borderRadius`, `fontFamily`, `textTransform`
e `letterSpacing` só entram lidos da receita (`prop: receita.x`); literal reprova nomeando arquivo e
linha. Todo componente de `src/componentes/` está numa das duas listas (com ou sem receita, esta com
motivo), e a exceção de tela (`EXCECOES_DE_TELA`) é por arquivo, com motivo, e só encolhe. Rodar:
`cd mobile && npx jest src/conformidade/forma-e-tipografia.spec.ts`.

## Mudança de tela de pedido: os dois clientes

Tela de pedido nova ou mudada confere a web **e** o app: a ação nova no servidor que o app usa leva um
atributo de marcação (`[UsadoPeloAplicativo]`), o contrato é regenerado
(`packages/cliente-api/README.md`) e o CI do app reprova a deriva. Rodar:
`cd mobile && npm run pacotes && npm ci && npm test` (`mobile/README.md`).

## Aparência: por aparelho, não por pessoa

A escolha Sistema/Claro/Escuro do app mora no aparelho (storage local `aparencia`, fora do cache por
conta e do cofre) e **não** sincroniza com a aparência da pessoa na web — exceção declarada, porque o
celular segue o modo do sistema. Tela nova lê o tema só por `useTema()` (`mobile/src/tema/tema.ts`);
nunca por `useColorScheme()` direto.
