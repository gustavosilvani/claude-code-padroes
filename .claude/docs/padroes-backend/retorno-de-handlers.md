# Retorno de handlers

> Parte de [PADROES-BACKEND.md](../PADROES-BACKEND.md).

Se o sistema tem mais de um serviço, cada um pode ter o seu padrão de retorno, **fixado por ADR**. **Não
migre um serviço para outro padrão sem decisão equivalente.** O padrão de referência aqui é o do núcleo.

## Núcleo: `Result<T>`

O motivo da falha é um enum fechado dentro do próprio `Result`, e `Success` é **derivado** dele. A borda
**não escolhe status**: traduz o motivo por `switch` exaustivo sem ramo padrão, então motivo novo quebra a
compilação em vez de cair num fallback.

| Motivo | HTTP | Nota |
|---|---|---|
| `Sucesso` (= 0) | 200 | o zero é exigido pelo replay de 24 h da idempotência |
| `NaoEncontrado` | 404 | mensagem opaca (anti-IDOR) |
| `FalhaValidacao` | 422 | conjunto de violações a corrigir |
| `RegraDeNegocio` | 422 | é o que `Result.Fail(string)` significa |
| `ConfirmacaoNecessaria` | 409 | + extras |
| `Conflito` | 409 | colisão com o que já existe |
| `FalhaComunicacao` | 503 | **persiste** a transação: desfecho indeterminado |
| `FuncionalidadeIndisponivel` | 503 | não persiste |

```csharp
// Commands/Produtos/AtualizarProdutoCommandHandler.cs
var tenantId = _tenantService.EmpresaId;
var entity = await _repository.ObterPorIdEEmpresaAsync(request.Id, tenantId.Value, ct);
if (entity == null)
    return Result<ProdutoResponse>.NaoEncontradoFail("Produto não encontrado");           // 404

// Unicidade do código de integração: desconta o próprio registro em edição.
if (!string.IsNullOrWhiteSpace(request.CodigoIntegracao))
{
    var existente = /* busca escopada pela mesma empresa */;
    if (existente is not null && existente.Id != request.Id)
        return Result<ProdutoResponse>.FalhaValidacao(                                    // 422
            new[] { new ErroValidacao("CODIGO_INTEGRACAO_EM_USO", "codigoIntegracao",
                "Código de integração já está em uso por outro produto.") });
}

entity.Atualizar(request.Descricao, request.Categoria, request.Preco, /* ... */);
_repository.Atualizar(entity);

return Result<ProdutoResponse>.Ok(ToResponse(entity), "Produto atualizado com sucesso");  // 200
```

Três motivos e a busca já escopada pelo dono da sessão. Repare que **não há `SaveChangesAsync`**: o
`UnitOfWorkBehavior` comita.

> **O arquivo real abre com uma linha que o trecho acima omite de propósito:**
> `if (!tenantId.HasValue) return Result<...>.Fail("Tenant não identificado")`. Ela existe em dezenas de
> handlers e **não é o canal primário** dessa condição: é defesa em profundidade *tolerada*, porque handler
> tem ponto de entrada que não é a borda HTTP (job de background, callback de serviço, handler chamado por
> outro handler), e ali é a única guarda que existe. Ver o quinto canal abaixo. Em handler novo, não trate
> isso como o padrão a copiar.

**Ao escrever handler novo:**

- Escolha o motivo pelo que **resolveria** o problema, não pelo que está travado. `Conflito` é colisão onde
  o cliente reconcilia; `RegraDeNegocio` é regra que só mudar o estado resolve.
- Acumulou violações? O motivo é `FalhaValidacao`: ele afirma a **forma** (há um conjunto a corrigir), não
  a natureza de cada item. A natureza fina vive no `codigo` do item.
- `FalhaComunicacao` só para falha transitória do canal com o serviço externo, e **nunca** na fase de
  preparação: ele comita a transação, então usá-lo ali gravaria o rascunho de uma operação que não
  aconteceu.
- **Nunca** inspecione `result.Message` para descobrir o motivo: a mensagem é para humano.
- Se o status que você precisa não sai do vocabulário, falta um **motivo no handler**, não um ramo na
  borda.

**Na borda:** `result.ToActionResult()` na API interna, `result.ToRespostaPublica()` na pública. Nunca
reimplemente `if (result.Success) ... else ...` na mão. Sucesso não-padrão usa a sobrecarga com lambda:
`result.ToActionResult(data => CreatedAtAction(...))`, `result.ToActionResult(() => NoContent())`.

A API pública devolve **o mesmo status da borda interna para o mesmo motivo**: o que diverge é só a
mensagem (404 e 503 saem opacos). Para o protocolo upsert, use `PublicApiUpsert.ExecuteAsync` ou
`PublicApiUpsert.CriarAsync`.

Guardas: `TradutorDesfechoExaustivoTests`, `StatusPorRotaBaselineTests`,
`ReplayIdempotenciaFormatoResultTests`.

## Serviço de documento fiscal: `Result<T>` com enum próprio

Um serviço que fala com o emissor externo pode ter um tipo **distinto**, com vocabulário e mapeamento
próprios:

| Motivo | HTTP | Nota |
|---|---|---|
| `Sucesso` | 200 | |
| `NaoEncontrado` | 404 | nunca inferido de `null` |
| `RegraDeNegocio` | **400** | regra local recusou, sem passar pelo emissor |
| `Conflito` | 409 | chave natural duplicada |
| `RejeitadoPeloEmissor` | 422 | veredito: o chamador pode reverter estado local; **persiste** o registro da ida |
| `SemVeredito` | 502 | indeterminado: reconciliar, **nunca** reverter; **persiste** a tentativa |

O `Result<T>` implementa `IOperationOutcome`: o `UnitOfWorkBehavior` grava em `Sucesso`,
`RejeitadoPeloEmissor` e `SemVeredito`, e **não grava** em `NaoEncontrado`, `RegraDeNegocio` nem
`Conflito` (recusa local: o mundo não mudou). Quem consulta o emissor e registra o que viu é **comando**,
não query.

```csharp
public async Task<Result<AuthClientResponse>> Handle(AtualizarAuthClientCommand command, CancellationToken ct)
{
    var authClient = await _authClientRepository.ObterPorIdAsync(command.Id, ct);
    if (authClient is null)
        return Result<AuthClientResponse>.NaoEncontrado("AuthClient não encontrado"); // 404

    if (await _authClientRepository.ExisteClientIdAsync(command.ClientId, command.Id, ct))
        return Result<AuthClientResponse>.Conflito($"Já existe client_id '{command.ClientId}'."); // 409

    authClient.Atualizar(command.ClientId, command.ClientSecret, command.Scopes, command.UpdatedBy);
    await _authClientRepository.UpdateAsync(authClient, ct);

    return Result<AuthClientResponse>.Sucesso(new AuthClientResponse { /* ... */ }); // 200
}
```

**A armadilha do `NaoEncontrado`:** `"Nota não encontrada"` nos handlers de evento usa `RegraDeNegocio` de
propósito, preservando o 400. Convertê-lo para `NaoEncontrado` daria 404, e o classificador do host que
chama o serviço lê `NotFound` como `FalhaComunicacao`, ou seja, desfecho **indeterminado**: uma nota
inexistente passaria de recusa confirmada para reconciliação eterna. Aqui a conversão semanticamente
óbvia é a errada.

**Exceção continua existindo, para o inesperado.** O mapeamento `InvalidOperationException`→400 no
middleware não deve ser removido enquanto houver lançamento de regra de negócio pendente
(`CoberturaExcecaoDeNegocioTests` trava a remoção): `"Uma transação já está ativa."` e "XML autorizado sem
o nó esperado" são bug e dado corrompido, para os quais 500 é a resposta correta.

## Por que os dois não convergem

`RegraDeNegocio` traduz para **400 no serviço de documento** e **422 no núcleo**. O status do serviço é
lido por classificador automático do núcleo; uniformizar prenderia toda nota recusada em
`EmProcessamento`.

**Não compartilhe** `Result`/`ResultExtensions` entre os dois. O `ResultExtensions` do serviço espelha o do
núcleo de propósito, e o XML doc dele diz isso. Convergir é dívida declarada, não pendência a resolver de
carona.

## Módulos: quem ainda não devolve `Result`

Meça com um teste de teto: `ComandoDevolveResultConformityTests` conta os comandos de produção que não
devolvem `Result` e trava o número (só cai). Consulta que não pode falhar (lista, métrica, pergunta
booleana) não precisa de `Result`; a que pode não achar, sim (`NaoEncontrado`, nunca `null`). Tipo de
desfecho por caso de uso (`*Status`/`*Resultado`) no contrato de um módulo é padrão a abandonar:
um conformity test (`ModuloSemEnumDeStatusConformityTests`) trava o zero.

Um módulo que lança exception de domínio + `ExceptionMiddleware` em vez de `Result` é exceção
**documentada**: os `throw` de NotFound/Conflict ficam congelados num teto que só cai
(`HandlerNaoLancaExcecaoDeNegocioConformityTests`), e migrar o módulo é decisão separada.

## Demais serviços

Serviços fora do núcleo que usam exceptions de domínio + `ExceptionMiddleware` global, sem tipo `Result<T>`
de handler, seguem assim. Introduzir um exige decisão equivalente a um ADR, não um handler isolado
divergindo dos vizinhos.

## Canais de erro por natureza da falha

São **cinco**, escolhidos pela natureza da falha. Valem para o núcleo e são ortogonais ao motivo:

- **Pertencimento de tenant (anti-IDOR):** `TenantOwnershipGuard` → `NaoEncontradoFail` com mensagem opaca
  (404). **Nunca** exceção nem 403: 403 revelaria a outro tenant que o recurso existe.
- **Autorização por capacidade/módulo:** `ForbiddenException` → 403, em short-circuit. Nunca entra em
  lista de erros acumulados.
- **Falha de negócio:** todo o resto usa `Result`. Não existe `Result.ForbiddenFail`: não introduzir.
- **Falha de comunicação transitória:** `FalhaComunicacaoFail(msg)` → 503. O sinal vem do desfecho tipado
  do aplicador, **nunca** de parse de substring: `ErroComunicacao ? FalhaComunicacaoFail(msg) : Fail(msg)`.
- **Identidade de tenant ausente:** a requisição está autenticada, mas nenhuma empresa foi resolvida para a
  sessão. Lança `TenantNotResolvedException` → **401** com o envelope canônico.

### O quinto canal: quem é o dono

Não cabe em nenhum dos quatro: não é pertencimento (não há entidade para pertencer a ninguém), não é
capacidade (o usuário pode ter todas), não é regra de negócio (nada foi avaliado) e não é transitória
(repetir não muda nada).

**A borda HTTP é a dona.** A checagem canônica é `EmpresaControllerBase.EmpresaIdObrigatorio()`, e como o
caminho de falha é exceção, o chamador fica com uma linha:

```csharp
var empresaId = EmpresaIdObrigatorio();
```

**Nunca `return Unauthorized()` cru:** 401 sem corpo perde o `correlationId`, que é o que torna a falha
rastreável no suporte. O envelope sai pelo `ExceptionMiddleware` como Problem Details.

As checagens equivalentes na camada de aplicação (`Result.Fail("Empresa não identificada")`) são **defesa
em profundidade tolerada, não dívida**: job de background, callback de serviço e handler chamado por outro
handler rodam em escopo onde `ITenantService` pode legitimamente não ter tenant, e ali a checagem do
handler é a única que existe. Apagá-las para "eliminar duplicação" deixaria esses caminhos sem guarda.

Se houver mais de uma base de controller (por eixo de tenant), todas seguem o mesmo cânone:
`CanalDeErroDeTenantConformityTests` reprova o retorno cru de `Unauthorized()` (só há exclusão por sítio,
cada uma com o motivo escrito).

## Acumular erros de negócio independentes

Handler com 2+ checagens independentes acumula cada violação como `ErroValidacao(codigo, campo, mensagem)`
e retorna `Result<T>.FalhaValidacao(erros, mensagem)` **uma vez**. Pré-requisito e gate de autorização
continuam short-circuit.

Regras sobre dados já carregados vão para método da entidade (`Pedido.PodeSerCancelado(..., out
violacoes)`); dependentes de I/O acumulam inline no handler.

A validação de formato via FluentValidation já faz isso por padrão: `ValidationBehavior` agrega todas as
falhas e o default `CascadeMode.Continue` retorna todos os erros. **Não configure `CascadeMode.Stop`.**

Teste obrigatório: `Handle_ComMultiplosErrosDeNegocio_DeveRetornarTodosOsErros`.

## A recusa diz o caminho

Quando o servidor recusa por regra de negócio, a mensagem diz o que fazer em seguida, e é o servidor quem
escolhe o caminho: a tela só o segue. Caso de referência: o plano pré-pago **sem mensalidade**
(`ValorContratado` = 0).

- **Ciclo de valor zero não vira cobrança.** O gateway de pagamento recusa cobrança de zero, e o erro dele
  seria opaco para o cliente. `Assinatura.CicloSemValor` (sem mensalidade e sem implantação devida) faz a
  abertura da compra do ciclo devolver `Result.Fail` (422) com a saída: "compre créditos na aba Créditos:
  a assinatura entra em vigor no primeiro pagamento". O job de renovação usa o mesmo teste e não abre a
  cobrança do ciclo.
- **A mesma regra escolhe o botão.** A consulta "minha assinatura" devolve `FormaDoPrimeiroPagamento`
  (`ComprarCreditos` ou `PagarCiclo`) pelo mesmo `CicloSemValor`; a tela não compara valor de plano. Duas
  implementações da regra divergem na primeira exceção.
- **Sem mensalidade, toda compra de crédito paga o ciclo** (`Assinatura.CompraDeCreditoPagaOCiclo`).
  Com mensalidade, só a compra do ciclo o paga.
- **O crédito vale até o fim do ciclo pago, sem passar da vigência** (`ValidoAte`):
  `Assinatura.ValidadeDoCreditoComprado` é a previsão da simulação e da conferência na compra, a mesma
  conta da concessão do lote. Sem plano pago e vigente, a compra é recusada **antes do gateway**
  (`FalhaValidacao`, código `plano_sem_ciclo_pago`) e a mensagem muda com a modalidade: "Pague o ciclo…"
  (com mensalidade) ou "Renove o plano…" (sem).

Porquê: crédito comprado fora do ciclo pago nasceria vencido atrás do gate de emissão, e a recarga seria
vendida a quem não tem plano. A recusa nomeada vale mais que o erro do gateway (regra 29).
