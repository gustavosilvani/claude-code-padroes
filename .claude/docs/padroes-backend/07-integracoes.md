# 7. Comunicação entre serviços (HTTP de saída)

> Parte de [PADROES-BACKEND.md](../PADROES-BACKEND.md).

Registre um ADR para as decisões abaixo no seu projeto. As três primeiras respondem "como escrevo
um client novo"; a quarta é a armadilha que derruba job em produção.

## Duas famílias de envelope, não um executor universal

Se o sistema fala com dois tipos de destino com contratos de erro **genuinamente diferentes**, não force
um executor universal:

| Família | Quem | Contrato de erro |
|---|---|---|
| **Client de serviço externo com efeito** (ex.: emissor de nota fiscal) | as portas do serviço, todas sobre um transporte comum | **nunca lança**: devolve falha tipada (`IsSuccess=false`) |
| **Proxy de serviço interno** | portal que repassa a chamada a outro módulo | falha de comunicação vira 503 sintético |

O corpo de erro se lê com um leitor único (`CorpoDeErroHttp.LerAsync`): Problem Details (`detail` +
`erros[]`), `ValidationProblemDetails` e dialetos antigos, sem distinção de caixa. Ele só lê; o que
fazer sem mensagem (corpo bruto, texto padrão) é do client. Não escreva outro leitor à mão.

As assimetrias são **parâmetros do caso, não regra genérica**: timeout síncrono de uma chamada com efeito
vira `EmProcessamento` (o documento pode ter sido emitido), POST com efeito sem retry (retry duplicaria a
emissão). Cada método de client vira montagem de request + interpretação de sucesso; o quarteto de
`catch` mora num lugar só.

**Não unifique as duas famílias.** O executor universal deixa a interface larga, todo call site carrega
callbacks de interpretação, e esconder dois contratos sob um envelope só *mentiria sobre a costura*.

### A natureza da chamada decide o retry

No transporte de um serviço externo, o retry depende da **natureza da chamada**: o **envio** que cria
efeito (emitir nota, criar cobrança) faz **uma** ida: timeout ou erro de transporte deixa o registro
`EmProcessamento` (já persistido antes do envio) à espera da reconciliação por chave. **Consulta** e
**evento** idempotente seguem com 1 ida + retentativas. O disjuntor embrulha as três. Chamada nova
classifica a natureza: o parâmetro não tem valor padrão. Conte cada ocorrência de "envio sem retry" numa
métrica.

## Client de job usa `Token`; `Forward` é só para o que roda numa requisição

`ForwardAuthHeaderHandler` só repassa a credencial da pessoa **quando há `HttpContext`**. Em job
Hangfire não há requisição HTTP: o handler segue sem auth e o serviço responde **401**.

Todo client que um job precise chamar usa `IntegracaoAuth.Token` (client-credentials obtido pelo próprio
client). `Forward` existe para o client que só roda dentro da requisição do usuário.

Um modo `ServiceIdentity` separado é duplicata de `Token`: os dois são client-credentials obtido pelo
client. Quando o cenário surgir, registre com `Token` + o provider de credenciais dele.

## O descritor: cada ausência de policy é decisão assinada

Toda integração HTTP de saída é declarada como um `IntegracaoDescriptor` num catálogo
(`Integracoes`) e aplicada com `AddIntegracao(descriptor)`. O ponto é tornar cada combinação de
auth/retry/circuit-breaker/timeout uma decisão assinada, e **cada ausência de policy uma decisão, não um
acidente**.

O descritor é o **único** adapter de política HTTP: módulo nenhum monta política Polly à mão
(`PoliticaHttpSoPeloDescritorConformityTests`). A política em si mora numa biblioteca de plataforma
(`Platform.Resiliencia`); o descritor só a declara e `AddIntegracao` a mapeia para `OpcoesDeTransporte`.
Um teste de convenção lê os clients do contêiner do host com todo módulo habilitado e exige descritor para
cada um: client novo entra sozinho.

```csharp
// src/Shared/<Projeto>.Shared.Integracao/Integracoes.cs
public static readonly IntegracaoDescriptor GatewayDePagamento = new()
{
    Nome = "GatewayDePagamentoClient",
    Auth = IntegracaoAuth.Token,
    Retry = IntegracaoRetry.SoIdempotente,
    CircuitBreaker = true,
    CircuitBreakerPorRota = true,
    Timeout = TimeSpan.FromSeconds(30),
};
```

```csharp
// Extensions/ServiceCollectionExtensions.HttpClients.cs
services.AddHttpClient<GatewayDePagamentoClient>((sp, client) =>
{
    var opcoes = sp.GetRequiredService<IOptions<GatewayDePagamentoOptions>>().Value;
    client.BaseAddress = new Uri(opcoes.BaseUrl);   // Options com Validate + ValidateOnStart: sem fallback
})
.AddHttpMessageHandler<GatewayBearerAuthHandler>()
.AddIntegracao(Integracoes.GatewayDePagamento);
```

O `Nome` do descritor tem que bater com o nome lógico do client registrado: `AddIntegracao` lança
`InvalidOperationException` se divergir.

## O vocabulário

**`IntegracaoAuth`**: como o client autentica:

| Valor | Significado |
|---|---|
| `Token` | token próprio do serviço (client-credentials), obtido pelo client |
| `Forward` | repassa a sessão da pessoa via `ForwardAuthHeaderHandler` |
| `None` | sem auth no envelope: anônimo, API key na URL/header, ou repasse manual |

**`IntegracaoRetry`**: retry de transporte:

| Valor | Quando |
|---|---|
| `Nenhum` | POST com efeito: retry duplicaria a operação |
| `SoIdempotente` | retry em GET/HEAD e na requisição marcada com `RequisicaoRepetivel.Marcar`: consulta por POST sem efeito no destino; quem monta a requisição é quem sabe |
| `Sempre` | destino idempotente por natureza (geocoding, cotação) |

`CircuitBreaker` abre após 5 falhas consecutivas, break de 30 s. Cada registro recebe uma instância
**isolada**: breaker compartilhado faria a instabilidade de um downstream abrir o circuito de outro não
relacionado.

`CircuitBreakerPorRota` particiona o breaker: serve quando as rotas do mesmo serviço se dividem entre
round-trip a terceiro (consulta de status no emissor externo) e leitura puramente local (arquivo já
gravado). Com breaker único, o terceiro fora do ar derrubava o download de documento já emitido.

`CircuitBreakerPorDestino` particiona pela URL do destino (sem query), com teto e expiração por
ociosidade: para client cujo endereço é cadastrado por empresa (ex.: webhook do cliente). Com breaker
único, 5 falhas do endpoint de uma empresa abriam o circuito de todas por 30 s. As duas partições são
exclusivas; `AddIntegracao` recusa o descritor que declara as duas.

**`DestinoConfiguravel`**: endereço gravado por empresa ou administrador (webhook, provedor de IA, gateway
configurável): `AddIntegracao` aplica a conexão que recusa destino interno (proteção contra SSRF). Não
chame `.ComSegurancaDeSaida()` no registro: a segurança de saída é declaração do descritor, e um teste de
conformidade a confere para todo destino configurável do catálogo. A recusa não conta como falha para
retry nem disjuntor.

**`TamanhoMaximoDaResposta`**: teto, em bytes, do corpo da resposta. Todo `DestinoConfiguravel` declara um
(`TetoDeRespostaHandler`, registrado por fora do retry e do disjuntor; resposta grande demais lança
`RespostaExcedeOTetoException`, um `HttpRequestException`, e não se repete). Vale para a leitura em buffer
**e** por streaming: `HttpClient.MaxResponseContentBufferSize` não alcança o SDK de terceiros nem
`ResponseHeadersRead`. Um teste reprova descritor novo de destino configurável sem teto. Escolha o teto
pela maior resposta legítima (um PDF em base64 dentro do JSON), não pela média.

**Tempo limite**: todo descritor declara `Timeout` (por tentativa) ou `TimeoutPorChamada = true`
(`ClientDeclaraTempoLimiteConformityTests`; sem lista de exceção, e `AddIntegracao` recusa o registro sem
tempo). O tempo é **política**, o handler mais interno: o estouro vira `TimeoutRejectedException`, que o
retry repete (nos métodos que o descritor permite) e o disjuntor conta: um destino que pendura abre o
circuito. O `HttpClient.Timeout` é o orçamento total da chamada (o tempo declarado + 1 s, retries dentro;
infinito no client por chamada). O cancelamento do chamador sobe sem retry e sem contar no disjuntor.

**Tempo por chamada**: client cujo tempo vem das settings da empresa ou do admin declara
`TimeoutPorChamada = true` e impõe **dois relógios que não competem**:
`TempoLimiteDeChamada.Aplicar(requisicao, segundos)` põe o tempo da *tentativa* na requisição (a política o
conta no disjuntor), e o `CancelAfter` da chamada inteira usa `TempoLimiteDeChamada.Orcamento(segundos)`: o
tempo mais 2 s de folga, para a política estourar primeiro. O valor das settings é texto que a empresa
grava: ambos passam por `Limitar` (1 a 300 s), senão `-1` vira `Timeout.Infinite` e `0` estoura. Tempo que o
*host* configura em appsettings entra por `AddIntegracao(descritor, sp => opcoes.TimeoutSeconds)`; o
`Timeout` do descritor segue como o padrão.

## Ausência de policy também se declara

Integração com `Retry = Nenhum` e `CircuitBreaker = false` **por decisão** leva a justificativa no XML
doc, e as razões não são intercambiáveis:

- Métrica e sonda de saúde: o próprio ciclo (poll de 30 s / 15 s) já é a retentativa.
- Chamada em que alguém espera na tela: **não há ciclo**, quem clicou é o loop de retentativa, e retry
  interno só dobraria o spinner na cara de quem espera.

Ao acrescentar integração sem policy, escreva **qual** dessas razões é a sua.

## Serviços satélites

Serviços fora do host principal registram typed client direto e compõem a política de transporte da
**mesma** biblioteca, `AddPoliticaDeTransporte(OpcoesDeTransporte)`: tempo limite por tentativa que conta
no retry e no disjuntor, retry só onde é seguro, disjuntor. Declaram `OpcoesDeTransporte` em código e
**escrevem no XML doc o motivo de cada ausência** (o aviso ao host e a entrega de webhook não repetem o
POST: a reentrega é de quem agenda). Política Polly montada à mão num satélite reprova
(`PoliticaHttpSoPeloDescritorConformityTests`); dispensa só nominal e com motivo.

`BaseUrl` vem sempre de configuração (`<Servico>:BaseUrl`), por Options com `Validate` +
`ValidateOnStart`: nunca `?? "http://localhost…"` (guarda: `EnderecoDeServicoSemFallbackLocalhostGuardTests`).

Propagação de tenant por header `X-Tenant-Id`; auth por forward do Bearer ou client-credentials.

**Rotas de saída são versionadas** (`api/v1/...`): o host, o console e os docs chamam o caminho
versionado. Um alias sem versão, se existir, responde por uma release com medidor de uso e sai depois;
cliente novo nunca usa o alias. O serviço devolve erro em Problem Details e o client lê com
`CorpoDeErroHttp.LerAsync`.

## Anticorrupção e idempotência na fronteira

- **Gateway + camada anticorrupção.** O serviço externo é encapsulado numa porta do módulo que fala o
  vocabulário local (`IGatewayDePagamento.CobrarAsync(Fatura)`), com dois adapters: o real e o dos testes.
  O DTO do provedor nunca vaza para o domínio.
- **Idempotência.** Todo envio com efeito leva uma chave estável (`pedido:{id}:cobranca`) derivada do
  dado local, enviada ao destino quando ele deduplica por contrato. Sem isso, o retry do agendador
  cobra duas vezes.
- **Outbox.** O efeito externo sai de um evento gravado no mesmo commit da mudança local (outbox), não de
  uma chamada dentro do handler. O job de entrega é quem fala com o destino.

## Ação sobre sistema externo: o externo decide primeiro

Comando que muda estado local **e** no externo (cancelar cobrança, receber em dinheiro, alterar
vencimento no gateway de pagamento) chama o gateway **antes** de gravar aqui. Recusa, timeout ou gateway
não configurado viram `Result.Fail` de regra de negócio (422) com a mensagem do externo: nada muda
localmente, e a tela mostra o motivo. Quitação vinda dessa ação passa pelo mesmo serviço que o webhook
usa, para não haver duas regras de "pago".

## Credencial recusada não é indisponibilidade

Quando o externo recusa a **nossa** credencial (401/403 do gateway), repetir não resolve e "tente em
instantes" é mentira: só quem troca a chave resolve. O client lança `CredencialRecusadaPeloGatewayException`,
tipo à parte: não deriva de `HttpRequestException`, para o código que trata falha transitória não a pegar
por engano.

- **Quem abre a cobrança captura e devolve `Result.Fail`** (422, regra de negócio), nunca deixa subir
  (500). O pipeline não comita, então o pedido que a abertura gravou é descartado: sem registro órfão.
- **O cliente lê um texto único** ("problema de configuração do nosso lado, nada foi cobrado"). Ação do
  administrador da plataforma, que é quem troca a chave, lê o motivo técnico (`ex.Message`).
- **A recusa fica registrada para quem age:** um `UltimaRecusaDeCredencialEm` na configuração do gateway,
  que o diagnóstico do admin mostra. Trocar a chave ou o host zera o campo. A gravação é em escopo
  próprio, fora da transação do comando: se fosse junto, o rollback do comando apagaria a única pista.
  Falha ao gravar a pista só loga.

## Combinação que o externo rejeita: recuse antes de transmitir

Se o sistema sabe que o externo (o emissor de nota fiscal, o gateway) vai rejeitar uma combinação, ela é
recusada aqui, antes do envio. A recusa usa código tipado no campo (422), declarado no contrato público
do módulo (`ErrosDeDominio`). Exemplo: regime tributário `Simples` com item cujo imposto exige regime
`Normal` → `imposto_incompativel_com_regime` em `tipoImposto`. A rejeição do externo chega tarde, num
documento já numerado e com texto que o operador não sabe corrigir.

**Ambiguidade não é rejeição.** Quando os itens divergem num valor que o externo recebe único (a
classificação fiscal do pedido), o comando aceita o valor informado, desde que algum item o declare
(senão `CLASSIFICACAO_FORA_DOS_ITENS`). Sem valor informado, elege o predominante e devolve um **aviso**
em `avisos`, sem recusar. Aviso é código declarado na lista de avisos do contrato, não na de erros.

## URL editável em tela vale em cada chamada

Se a tela de configuração permite trocar o host do serviço externo, o `HttpClient` **não** recebe
`BaseAddress` fixo: a URL absoluta é montada por chamada a partir da configuração efetiva (banco, senão
appsettings), com teste provando que a URL do banco é a usada. Campo editável que não tem efeito é sucesso
sem efeito (regra 14).

## Mock deliberado

Integração que ainda não tem o serviço real pode usar um mock, desde que seja **decisão escrita**: a
chave de configuração diz que é mock (`UseMock`), o padrão é visível no código e na tela de
configuração, e a troca para o real não exige mudar código. Mock que parece integração real é "sucesso
sobre um no-op" (regra 14).
