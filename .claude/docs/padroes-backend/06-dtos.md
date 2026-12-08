# 6. DTOs e sufixos

> Parte de [PADROES-BACKEND.md](../PADROES-BACKEND.md).

## Sufixos

| Sufixo | Papel |
|---|---|
| `*Request` | entrada de API |
| `*Response` | saída de handler/API |
| `*Dto` | transporte interno / composição |

## Onde cada um mora

- **Request-DTO de controller** vai em `Pedidos.Api/Contracts/` (namespace `Pedidos.Api.Contracts`) —
  nunca inline no controller nem solto em `Controllers/`.
- **DTO consumido pela Application** fica em `Pedidos.Application/DTOs/<Feature>/`.

Pasta `Contracts/` é o padrão **certo** (os outros serviços também têm, um tipo por arquivo). O que
é proibido é o **arquivo agrupador** `*Contracts.cs`.

## Proibido: arquivo `*Contracts.cs` agrupando tipos

Viola a Golden Rule 22 (um tipo por arquivo): o tipo fica invisível na busca, gera conflito de merge
entre mudanças que não se tocam e esconde crescimento.

Não há legado: `ArquivoAgrupadorDeContratosConformityTests` reprova arquivo `*Contracts.cs` novo, e
`UmTipoPorArquivoConformityTests` guarda o teto geral de arquivos com mais de um tipo.

```csharp
// ❌ (exemplo histórico, já dividido) — o que NÃO fazer
public class TabelaDePrecoPayload { ... }

public sealed class CriarTabelaDePrecoRequest : TabelaDePrecoPayload { }

public sealed class AtualizarTabelaDePrecoRequest : TabelaDePrecoPayload { }

public sealed class TabelaDePrecoResponse
```

Quatro tipos de topo num arquivo, mais um quinto sufixo (`*Payload`) fora do vocabulário. Em código
novo: um arquivo por tipo, com o nome do tipo.

Campo de data novo nasce com data e hora (`DateTime`/`DateTimeOffset`), nunca `DateOnly` nem coluna `date`: se a hora não importa, ela é desconsiderada na leitura (guarda: `CampoDeDataNasceComHoraConformityTests`, baseline por módulo que só cai).

## API pública: linguagem de negócio

O que o integrador vê no Swagger é contrato de produto — nome de classe interna, arquitetura e
decisão de projeto **não** pertencem a ele.

- Tipos de `Public/V1/Contracts` **não** levam sufixo `Publico`/`Publica` (o namespace já diz).
  Par canônico: `<Recurso>Resumo` (listagem) e `<Recurso>Detalhe` (item).
- `<summary>`/`<remarks>` são publicados no OpenAPI — escreva para o integrador. Diga "sua empresa",
  não "tenant".
- Nota de implementação vai em `//` comum, que não é exportado.
- Proibido no XML doc público: `Command`, `Query`, `Handler`, nomes de projeto interno (`Pedidos.*`), `ADR-00xx`,
  `outbox`, `job`, `proxy`, `ACL`, `repositório`, `404 opaco`, `anti-IDOR`, `tenant`.
- Nunca `<see cref="..."/>` para tipo interno: quando o Swashbuckle não resolve, ele imprime o cref
  cru na descrição publicada.

Gate: `PublicApiLinguagemNegocioTests` falha o build ao achar qualquer um desses termos.

## O que a tela mostra, o servidor já decidiu

Se a tela precisa de um "sim/não" ou de um estado para escolher o que exibir, o DTO o carrega pronto. A tela não
infere pela ausência de campo nem recalcula regra que o servidor já aplicou (a mesma ideia de
`DesfechoLeituraMetrica` em [09-resiliencia.md](09-resiliencia.md)).

- **Re-aceite de documento legal.** `PendenciaDeAceite` (`PendenciaDeAceite.cs`) diz se a versão pendente é o primeiro
  aceite ou o re-aceite de um tipo já aceito. `DocumentoLegalDto.Reaceite` (`DocumentoLegalDto.cs`) leva isso à tela,
  com `VigenteDesde`, e só nas listas de pendência — fora delas é nulo. A tela diz "nova versão publicada em …"; sem o
  campo, o pendente parece o primeiro aceite não feito e o aceite antigo parece perdido. A regra de "o que é
  pendente" mora numa função só, `AceiteDocumentoRepository.cs` (nunca aceitou: pendente sempre; aceitou versão
  anterior: pendente só se a vigente `ExigeReaceite`).
- **Dispensa de etapa dos primeiros passos.** Quem diz se o passo pode ser dispensado é o motor
  que monta a tela (`MontagemDoOnboarding.PodeSerDispensado`), e o comando consulta o mesmo motor. A etapa obrigatória
  não dispensa: `ONBOARDING_ETAPA_OBRIGATORIA`, 422, em `DispensarEtapaDoOnboardingCommandHandler.cs`. Esconder o botão
  na tela é conveniência; quem recusa é o servidor. É a única decisão gravada (`EtapaDispensadaDoOnboarding.cs`): o resto
  é derivado do cadastro na hora.
- **Forma do primeiro pagamento.** Plano pré-pago sem mensalidade não tem ciclo a cobrar: a tela de assinatura
  devolve `FormaDoPrimeiroPagamento` (`ComprarCreditos` ou `PagarCiclo`) e a tela segue o que veio, em vez de testar o
  valor do plano. Ver [retorno-de-handlers.md](retorno-de-handlers.md), "A recusa diz o caminho".

## Validação dupla: o cliente evita, o servidor recusa

A tela valida para poupar o round-trip. O servidor valida porque **toda** entrada passa por ele, inclusive a API
pública, que nunca viu a tela. Regra no cliente sem a mesma regra no servidor é só sugestão. Exemplo, o código de
barras do produto (SKU/EAN):

- **Cadastro estrito.** `NormalizacaoDeCodigoDeBarras.EhValidoParaCadastro` (`NormalizacaoDeCodigoDeBarras.cs`) aceita
  EAN-8, EAN-13 ou o formato interno da empresa; com a categoria `Avulso`, qualquer texto. A régua roda no
  `CodigoDeBarrasValidator.cs`, incluído pelos validators de criar do catálogo e do portal, então o pipeline recusa
  antes do handler.
- **Mesmo caminho na API pública.** `ProdutoCommandMapper.cs` traduz o contrato público para o mesmo
  `CriarProdutoCommand`; o validator é o mesmo, sem cópia da regra.
- **Legado segue editável.** Atualizar não revalida o código gravado: só o código que **muda** responde ao cadastro
  estrito. Revalidar sempre trancaria a edição de qualquer outro campo de um produto antigo com código fora do padrão
  (`AtualizarProdutoCommandHandler.cs`). A leitura e a reidratação nunca passam pela régua estrita.
- **Colisão vira recusa tipada, não 500.** O handler consulta antes e devolve `CODIGO_JA_CADASTRADO` (campo
  `codigoDeBarras`, 422); a posse exclusiva de código por empresa devolve `CODIGO_JA_EM_USO_EM_OUTRA_EMPRESA`
  (`PosseExclusivaDeCodigoGuard.cs`), sem nomear quem o detém (anti-IDOR). O índice único é só a rede contra a corrida
  entre dois pedidos. Quem perde a corrida recebe a mesma recusa da checagem prévia do comando, nunca 500: o
  `RecusaDeCodigoNaGravacaoBehavior` (`Pedidos.Catalogo.Application/Behaviors/`) traduz a violação dos índices em todo
  comando `IGravaCodigoDoProduto` (criar, atualizar, trocar código, reativar, nos dois portais e na API pública).
  Outra violação segue subindo.
- **Recusa nomeada onde antes caía em erro interno.** Código guardado fora do padrão que uma operação posterior
  precisaria válido volta como `CODIGO_FORA_DO_PADRAO` (`ErrosDeCadastro.cs`).

Ao criar um campo que a tela valida, escreva o teste do lado do servidor primeiro: é ele que impede o contrato público
de aceitar o que a tela não deixa.
