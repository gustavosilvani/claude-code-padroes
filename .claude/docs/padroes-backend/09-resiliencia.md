# 9. Resiliência de efeito externo

> Parte de [PADROES-BACKEND.md](../PADROES-BACKEND.md). Registre um ADR com esta norma no seu projeto.

Todo fluxo que chama serviço externo com **efeito no mundo real** (cobrar no gateway de pagamento,
emitir nota fiscal) cumpre três garantias. O **mecanismo** varia por bounded context; o **contrato**, não.

## 1. Âncora de efeito

Registro durável **comitado antes** da chamada externa. Crash em qualquer ponto posterior deixa uma linha
rastreável: nunca um efeito externo sem registro local.

A âncora é a gravação fora do pipeline que o ADR do commit admite ("o commit é do pipeline; o efeito que o
atravessa vem depois dele"), declarada com motivo num teste de conformidade
(`NinguemGravaForaDoPipelineConformityTests`). Num fluxo de cobrança, a requisição grava a intenção e o
evento pelo pipeline; o tratador grava a âncora da chamada num escopo próprio, chama o provedor e aplica o
desfecho no commit da entrega.

Em outro fluxo o mecanismo pode ser diferente: a preparação grava reserva, histórico pré-criado e item de
fila numa transação só, aberta pelo pipeline (`[InvarianteTransacional]`), antes de qualquer coisa ir ao
externo; a execução pela fila tem barreira no aplicador de desfecho e gravação única do desfecho pelo
pipeline.

## 2. Recuperação at-least-once

Um worker encontra âncoras em estado transitório e as leva a um desfecho: reprocesso na fila, ou
reconciliação por `IdOperacaoCliente`. Replay é idempotente (guard por status).

**A espera é estado do item, não pausa do worker.** Na fila e no outbox, a falha leva a **Agenda de
Retentativa** a `Agendada` (`ProximaTentativaEm` pela política do fluxo, editável em tela administrativa)
ou `Esgotada`; o claim só reivindica o que venceu, então a espera sobrevive à queda do processo e não
segura o lote. `Task.Delay` de retentativa dentro do laço é o que não se escreve.

O mesmo vale para o aviso que um serviço devolve ao host (ex.: "PDF gerado" antes do callback de emissão,
e o primeiro POST costuma levar 404). A reentrega é um job agendado por posição (`[AutomaticRetry(Attempts
= 0)]`: a repetição é o agendamento do próximo atraso), com a espera como estado do trabalho no Hangfire:
reiniciar o serviço entre a primeira tentativa e a reentrega não a perde. Esgotadas as esperas, vira
`Error` e incrementa uma métrica `..._reentrega_esgotada_total`.
`EsperaDeRetentativaNaoFicaEmMemoriaConformityTests` reprova `Task.Delay` seguido de chamada de rede dentro
de laço; a única dispensa é o backoff curto de uma chamada síncrona.

**O item preso conta tentativa.** A tentativa é contada quando o item é reivindicado; o item que fica em
`Processing` além do prazo é recuperado como falha ("execução interrompida") e, na última tentativa da
política, vai a `Failed` e avisa: é o que impede o item que sempre derruba o processo de girar em
silêncio.

## 3. Superfície admin para ver e agir

Existe, mas **as URLs não são uniformes** entre módulos: confira o vizinho antes de criar a sua.

| Módulo | Ver | Agir |
|---|---|---|
| Fila de emissão de notas | `GET api/admin/emission-queue/falhas` e `/paginado` | `POST api/admin/emission-queue/{id:guid}/reprocessar` |
| Cobrança no gateway | `GET api/v1/admin/cobrancas/pendencias` | **nada**: admin é read-only de propósito |

O `sincronizar` da cobrança **não é rota admin**: é rota de tenant
(`POST api/v1/cobrancas/{id:guid}/sincronizar`).

E o motivo de a cobrança não ter botão está escrito no próprio controller: a retentativa de falha
transiente é deliberadamente infinita e o sync worker já reprocessa sozinho: um "tentar de novo"
competiria com ele sem acelerar nada. *"O que faltava era enxergar."*

**A ação segura depende do provedor:** `reprocessar` onde re-executar é comprovadamente seguro (o item
`Failed` não chegou ao externo); `sincronizar` onde não é (reemissão cega pode duplicar a cobrança).

## Timeout conta como falha

O estouro do tempo limite de uma chamada HTTP é falha transitória, como a conexão recusada e o 5xx: a
biblioteca de resiliência o impõe por tentativa dentro do retry e do disjuntor. O `HttpClient.Timeout`
cancela por fora da pilha de handlers e o Polly relança cancelamento sem tratar: por isso o relógio do
`HttpClient` sozinho nunca abria o circuito. Ao capturar a falha de um client, separe estouro de
cancelamento do chamador com `Cancelamento.DoChamador(ex, ct)`; o filtro
`when (ex is not OperationCanceledException)` engole o timeout como "cancelamento" e a falha de
comunicação nunca é registrada.

## O envio com efeito não repete

Envio de documento ao emissor externo é POST com efeito: o emissor pode ter aceitado mesmo sem responder.
O transporte faz **uma** ida; timeout ou erro de rede deixa o documento `EmProcessamento` (persistido antes
do envio, é a âncora) e a consulta por chave/recibo (`ReconciliacaoEngine`) decide, sem risco de
duplicar. Consulta e evento idempotente repetem. Medida: um contador `..._envio_sem_retry_total`. Quem
altera o retry prova os dois lados: o envio que estoura faz 1 ida e a que sai desse estado é reconciliada.

## Escolha do mecanismo

Segue o contrato do provedor:

- **Sem consulta por chave do cliente** → fila durável + commit-barrier.
- **Com consulta** (`IdOperacaoCliente`) → âncora síncrona + worker de reconciliação.

Não colapse os dois num mecanismo único nem compartilhe tabela/biblioteca entre bounded contexts.

## Job em background delega a um comando

Job **despacha um comando pelo MediatR**. Não resolve repositório, não resolve `IUnitOfWork`, não chama
`SaveChangesAsync`. Exemplo canônico: `EmitirNotaFiscalJob`.

Job que monta o trabalho por conta própria cria uma segunda definição do mesmo caso de uso, livre para
divergir da que a borda HTTP usa: acontece quando um `GerarPdfJob` reimplementa o `ObterPdfCommand`
inteiro.

**Retry é do agendador, não do job.** Laço de retry dentro do job precisa engolir a exceção final para não
estourar: aí o Hangfire registra **sucesso**, o retry durável nunca dispara e a falha some do dashboard.
Declare `[AutomaticRetry]` com o número escolhido e deixe a exceção subir. Capture só o que nunca mudaria de
resultado, ex.: `KeyNotFoundException` de documento inexistente.

**Todo job declara.** `JobDeclaraAutomaticRetryConformityTests` reprova o job de produção (`*Job.cs`) sem
`[AutomaticRetry]`. A decisão é por job, e o motivo vai escrito acima do atributo:

- **Recorrente** cuja próxima execução refaz o trabalho (reconciliadores, varreduras, expurgos): `Attempts = 0`.
- **Disparado por evento**: número e espera escolhidos: por exemplo, para e-mail,
  `Attempts = 5, DelaysInSeconds = [30, 120, 600, 1800, 3600]`; os de dinheiro mensais ou diários sem rede de
  catch-up, 3.
- **A espera é estado do item** (Agenda de Retentativa: entrega de webhook, contingência): `Attempts = 0`: o
  job varre o que venceu e não usa `[AutomaticRetry]` com espera.
- **Dinheiro**: só repete o que é idempotente por chave; onde a idempotência não está provada,
  `Attempts = 0` e a reconciliação existente é a rede (ex.: `CriarCobrancaJob`).

Arquivo `*Job.cs` que não é job (um filtro, adaptadores de agendamento) entra na lista `NaoSaoJobs` do
guardrail com o motivo.

### Varredura lista no job e despacha por item

Rotina que processa vários itens não varre dentro de um comando só: comandos no mesmo commit gravam a
metade do item que falhou, ou um item venenoso derruba todos. A forma é a de um `RenovarAssinaturasJob`:

- **O job lista só ids, sem rastreamento**, despacha com `IDespachoPorItem.DespacharAsync` e devolve
  `Task<DesfechoDaRodada>` com `lote.ParaRodada()`: exceção e desfecho indeterminado são erro, recusa conta
  à parte.
- **O comando recarrega o item com rastreamento e reconfere a elegibilidade**, porque o estado pode ter
  mudado desde a listagem. Ele não captura a exceção que decide o resultado: ela desfaz só aquele item.
  Comando automático leva `[ComandoNaoAuditavel("motivo")]`, senão a trilha de auditoria reinfla.
- **Tudo que o item precisa gravar junto fica no mesmo comando.** O item é a menor unidade cuja
  atomicidade importa, nem sempre a linha listada: ao verificar vencimentos, é a empresa, para a fatura
  vencida e o bloqueio saírem juntos.
- **Com retentativa, processa todos e falha ao fim:** `lote.ParaRodada().FalharSeHouveErro()` lança
  `RodadaComErrosException`, porque `DespacharAsync` engole a falha do item e anularia
  `[AutomaticRetry]`. Repetir tem de ser seguro para quem já concluiu. Com `Attempts = 0`, a rodada
  seguinte é a retentativa.
- **Job em lote devolve `Task<DesfechoDaRodada>`** e um filtro registra a rodada e a conta nos contadores
  por `job_id` e `desfecho`; job que não devolve consta de `SemDesfecho`, com motivo, no teste de
  conformidade da agenda de jobs.

## Indicador sem leitura não é zero

Número que a tela mostra e que vem de fonte externa (Prometheus, coletor do host, banco) carrega **o
desfecho da leitura** junto. Ausência não vira `0`: zero afirma "medi e está limpo", e a fonte pode estar
fora.

- **Valor nulo + desfecho + motivo.** `IndicadorAgregado.Valor` é `double?`; o bloco declara
  `DesfechoLeituraMetrica` (`Disponivel`, `Parcial`, `Indisponivel`, e `Desconhecido` como sentinela de
  `default`) e um `Motivo` em texto para humano. A tela decide por `Desfecho`, nunca pela ausência de
  campo; ela mostra "—" ou "sem leitura" com o motivo. Fila de emissão travada é `int?`: banco que não
  respondeu é `null`, não "fila limpa".
- **Fonte fora ≠ ainda sem série.** Por serviço, `SituacaoMetricaServico` separa `AguardandoColeta` (a
  fonte respondeu e o container é novo) de `FonteIndisponivel` (nenhuma fonte respondeu): donos
  diferentes. Runtime .NET e containers têm desfechos separados, e um fora não apaga o outro.
- **O tom é decidido no backend, a tela só pinta.** Disco do host: `Nivel` sai de `NivelOcupacaoDisco`, com
  `LimiarAtencao = 0.80` e `LimiarCritico = 0.90` sobre a fração ocupada (`>=` nos dois: 80% já é
  atenção, 90% já é crítico). Sem tamanho e livre lidos juntos, `OcupadoFracao` fica nulo e o nível
  `Desconhecido`, não `Normal`. Número de limiar na tela é a segunda cópia da regra.

## Lote de efeito irreversível: fila, uma chave por linha, nenhum efeito em dobro

"Faturar todos os pedidos" tem N linhas, cada uma com efeito irreversível (nota emitida, cobrança criada).
O desenho:

- **Agregado próprio.** `LoteDeFaturamento` guarda o que não é de nenhum pedido: total, critério do
  rateio, ordem das linhas e a recusa de preparação de cada linha. O status da linha é **derivado** do
  documento vinculado, nunca copiado.
- **Rateio com a sobra na última.** `RateioDeDesconto` trunca cada parcela em centavos e a última linha
  rateável recebe o restante: a soma fecha exata e a última nunca fica negativa. Linha já despachada sai do
  rateio e o valor dela sai do total. Base zero é recusa nomeada; o critério nunca é trocado em silêncio.
- **Pedido grava intenção; o job emite.** O comando "solicitar faturamento do lote" leva o lote a
  `Solicitada` e levanta `FaturamentoDoLoteSolicitado` no mesmo commit; o handler do evento enfileira o
  job pelo outbox. A rota responde 202 com o estado e `JaSolicitada`. Pedido repetido devolve o estado sem
  novo job; dois concorrentes disputam o `xmin` e o perdedor converge ao estado do vencedor
  (`IConvergenciaNoConflito`), sem 409.
- **O job despacha o mesmo comando da borda**, um por linha pelo `IDespachoPorItem` (escopo e commit
  próprios), e não grava nada ele mesmo. A falha de uma linha não impede as outras. Na última tentativa do
  agendador ele conclui o lote antes de subir a exceção, senão o lote ficaria `Solicitada` para sempre.
- **Idempotente por linha.** Chave `lote-faturamento:{lote}:{pedido}`. Como o replay da chave dura 24 h,
  antes de emitir o job procura o documento pela chave e, achando, só grava o vínculo: passado o prazo, a
  emissão duplicaria um documento fiscal que só se desfaz cancelando no emissor.
- **Composição num lugar só.** `ComposicaoDaNotaDoPedido` monta o payload a partir do pedido para a grade,
  o "Editar", o job e o assistente. Uma segunda montagem (no frontend, no job) diverge na primeira
  mudança.
- **Comunicação ≠ recusa.** Emissão sem resposta do destino grava `ErroDeComunicacao` no documento e a tela
  não a chama de recusa do emissor; a falha de preparação vira recusa nomeada da linha, com código e campo,
  que leva o "Corrigir" à guia certa; a falha inesperada vira `FalhaInterna` com o código de rastro.

## Dois nós: a exclusão mora no dado, nunca no limite da fila

O limite de execução simultânea de uma fila vale **por nó**. Com dois nós, a fila de limite 1 roda dois
jobs ao mesmo tempo; quem contava com ela para não enviar em dobro passa a enviar. A exclusão de um efeito
externo tem de estar no dado:

| Situação | Mecanismo | Exemplo |
|---|---|---|
| há linha a reservar | `ExecuteUpdate` condicional | reenfileiramento de um envio |
| a chamada externa atravessa a transação | advisory lock de sessão, solto depois da gravação | `ITravaDoEnvioDaFatura` |
| ler, decidir e gravar na mesma transação | `TravaDeRecursoNaTransacao` | aviso de atraso de aprovações |
| uma tentativa por vez no provedor | âncora gravada antes da chamada | cobrança, emissão |
| o destino deduplica por contrato | chave de idempotência enviada ao destino | aviso por e-mail |

Todo serviço de fundo, todo job de fila de limite 1 e toda classe com estado em memória declara como
convive com outro nó numa lista de conformidade (`TrabalhosDeFundo.cs`, `EstadosEmMemoria.cs`);
`ConvivenciaEntreNosConformityTests` reprova o que entrar sem declaração. Para avisar os outros nós de um
cache derrubado ou de um evento publicado, use `ISinalEntreNos`: melhor esforço, nunca garantia.
