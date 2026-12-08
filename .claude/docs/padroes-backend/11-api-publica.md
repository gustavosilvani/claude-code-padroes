# 11. Recurso novo na API pública (`public/v1`)

O que um documento ou cadastro novo na API pública obriga a tocar **além do controller**. A referência
canônica é o recurso mais completo que você já tem (aqui, `Pedidos`: `PedidosController.cs`). Cada linha da
lista abaixo deve ter uma conformidade ou um teste que reprova se faltar. Rode-os antes de abrir a PR, e
não só a suíte do módulo.

> A API pública é família própria em `public/v1`, dentro do processo do core. Rotas, envelope e canais de
> erro seguem o [02-api.md](02-api.md); linguagem de negócio no contrato segue o
> [06-dtos.md](06-dtos.md).

## 1. Antes de escrever: a superfície pública é fechada por spec

- Mantenha uma spec que lista os documentos expostos (`public-api-emissao`). Documento novo pede uma
  **delta nessa spec** na mesma change.
- Uma spec de ações do ciclo de vida (`public-api-acoes-ciclo-vida`) proíbe expor **reenvio cego,
  desbloqueio e sincronização**. Ação de reconciliação com o provedor (sincronizar, confirmar pagamento)
  fica na tela.

## 2. O módulo publica pelo `Contratos`

O projeto da API pública só referencia os `*.Contratos` dos módulos. Comando, consulta e DTO que a borda
usa **mudam para o `Contratos`**; a implementação continua `internal`.

| O que | Onde, em `Pedidos` |
|---|---|
| Comandos e consultas `public`, com `[property: Referencia("<recurso>")]` no id | `<Projeto>.Pedidos.Contratos` |
| Declaração do contrato público do módulo: escopos, erros e eventos | `ContratoPublicoDoModuloPedidos.cs` |
| `GenerateDocumentationFile` no `Contratos` e `DocumentacaoXml` na composição do módulo, para o Swagger ler os `<summary>` | `.Contratos.csproj`, `ComposicaoDoModuloPedidos.cs`, `DocumentacaoXmlDoSwagger.cs` |
| Comando de criação com `IIdempotentCommand` (a chave do cliente vai para o comando) | `CriarPedidoCommand` |

O DTO interno do módulo **nunca** sai na resposta: ele carrega id de tenant, URL de callback e status do
provedor (`PublicApiContractTests.cs`, spec `contrato-publico-sem-identidade-interna`).

## 3. A borda

| Peça | Regra | Exemplo em `Pedidos` |
|---|---|---|
| Controller | `[AllowAnonymous] [ApiController] [Tags("<negócio>")] [Route("public/v1/<recurso>")]`; o tenant vem do `ITenantService`, nunca do corpo | `PedidosController.cs` |
| Escopo | toda ação com `[EscopoApiKeyExigido]`: `Leitura`, `Emissao` ou `Operacao` | `EscopoApiKeyExigidoAttribute.cs` |
| Módulo contratado | `[RequerModuloContratado]` **só nas ações que escrevem**, nunca na classe: leitura de documento já emitido sobrevive ao plano suspenso | `RequerModuloContratadoAttribute.cs` |
| Idempotência | POST com efeito leva **um** entre `[ExigeIdempotencyKey]` (cria) e `[ConvergeParaDesfecho("JaEstaNoDesfechoDe…")]` (transição), pelo efeito e não pelo verbo. O predicado é membro `bool` do agregado | `ExigeIdempotencyKeyAttribute.cs`, `ConvergeParaDesfechoAttribute.cs` |
| Correção | PUT no próprio documento, sem chave | `Corrigir` |
| Referências | id, chave natural ou código de integração, resolvidos pelo `IReferenciaResolver`; todas as recusas voltam juntas pelo `AcumuladorReferencias` | `IReferenciaResolver.cs`, `AcumuladorReferencias.cs` |
| Resposta | `ToRespostaPublica(...)`; criação assíncrona devolve 202 com `Location` e o snapshot | `Criar` |
| Snapshot | contrato próprio em `V1/Contracts`, traduzido por mapper em `TraducaoContratoPublico` | `PedidoSnapshot.cs`, `PedidoSnapshotMapper.cs` |
| Status | balde público tipado por documento, com `StatusPublicoMapper` como fonte única; o enum vai pelo nome | `EstadoPedido.cs`, `StatusPublicoMapper.cs` |
| Links | uma fonte só | `LinksRecurso.cs` |
| Ausência | campo anulável e derivado do cadastro; ausência é ausência | n/a |
| Arquivo (PDF, recibo) | `RegistrarAcessoEEntregarPublicoAsync`, que registra o acesso como nos portais | `BaixarPdf` |
| Lista | paginação com `RespostaPaginada<T>`; todo parâmetro de query declarado | `Listar` |
| Cobrança | a emissão mede o plano; documento que mede na borda precisa da superfície nova listada na conformidade | `EmissaoMedePlanoConformityTests.cs` |

## 4. Conformidades que o controller novo aciona

Quase todas descobrem o controller sozinhas. As marcadas com **lista** precisam da entrada nova à mão.

| Conformidade | O que cobra |
|---|---|
| `PublicApiLinguagemNegocioTests.cs` | `<summary>`/`<remarks>` sem jargão interno (ADR, tenant, nome de classe) |
| `PublicApiContractTests.cs` | nenhum DTO `*.Application.DTOs.*` no contrato; isenção só com motivo |
| `EscopoApiKeyConventionTests.cs` | toda ação tem escopo |
| `ChaveDeIdempotenciaPorEfeitoConformityTests.cs` | um entre chave e convergência; **lista** dos assemblies que declaram os predicados `JaEstaNoDesfechoDe*` |
| `RequerModuloContratadoAttributeTests.cs` | gate só nas escritas; **lista** de controllers no `InlineData` |
| `ParametroDeConsultaDesconhecidoConformityTests.cs` | query string declarada |
| `EncerramentoGerencialExigeEscopoDeOperacaoTests.cs` | rota de encerramento sem efeito externo exige escopo `Operacao` |
| `SuperficieDaBordaConformityTests.cs`, `TenantResolvidoNaBordaConformityTests.cs` | despacho e tenant na borda |
| `ContratoPublicoDoModuloPedidosConformityTests.cs` | escopos, erros e eventos declarados batem com o controller; **módulo novo cria o seu**, herdando de `ContratoPublicoDeModuloConformityTestBase` |
| `TipoPublicoNaoJustificadoPedidosConformityTests.cs` | tipo `public` na implementação com motivo; **módulo novo cria o seu** |
| `CodigosDeErroPublicosTests.cs` | código de erro novo entra em `docs/contratos/codigos-erro-publicos.txt` |
| `EmissaoMedePlanoConformityTests.cs` | **lista** das superfícies que medem o plano na borda |
| `OpenApiPublicDriftTests.cs` | `tools/postman/openapi.public.json` regenerado |

Um teste de status por rota que varre só os controllers internos não vê a API pública: status literal na
borda pública não aparece nele. Siga o `ToRespostaPublica` mesmo assim.

## 5. Testes do recurso

- Controller: `PedidosControllerTests.cs` (cada ação, recusa acumulada, 404 opaco de outra empresa).
- Mapper do snapshot: `PedidoSnapshotMapperTests.cs`.
- Ponta a ponta: `PublicApiE2ETests.cs` (Testcontainers).

## 6. Fora do código: o que o integrador lê

| O que | Onde |
|---|---|
| OpenAPI versionado e coleção Postman (a coleção cobre toda a superfície) | `tools/postman/openapi.public.json`, `tools/postman/portman-config.json` (pasta e variáveis do recurso), `tools/postman/README.md` |
| Guia do integrador: seção do recurso e tabela de erros | `docs/api/guia-integracao-completo.md` |
| Guia do ERP: quais POST pedem `Idempotency-Key` | `docs/integracao-erp/guia-integracao.md` |
| Balde público por documento | `CONTEXT.md` do módulo da API pública |
| Texto de ajuda dos escopos na tela de integrações | `integracoes.model.ts` |

## 7. Webhook (quando o recurso notifica)

A cadeia de `Pedidos`, que o recurso novo replica inteira:

1. evento de domínio com empresa, status e sequência (`PedidoStatusAtualizado.cs`);
2. família e eventos no catálogo `TiposValidos`/`EventosValidos` (`WebhookEndpoint.cs`); evento fora do
   catálogo é recusado no cadastro;
3. handler que mapeia status para evento (`PedidoWebhookDispatchHandler.cs`), montagem do corpo
   (`MontagemDoWebhookDePedido.cs`) e job de entrega (`EntregarWebhookPedidoJob.cs`);
4. artefato com tipo próprio (`TipoArtefatoWebhook.cs`) e link para a rota pública do arquivo;
5. a família na tela (`webhook.model.ts`, `integracoes.model.ts`) e nos `<summary>` dos contratos de
   webhook, que listam as famílias por extenso.

Spec: `public-api-webhook-saida`.
