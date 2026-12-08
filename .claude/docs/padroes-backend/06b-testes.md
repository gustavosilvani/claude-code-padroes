# 6. Testes (xUnit + Moq)

> O `PADROES-BACKEND.md` original tinha **dois** §6 — DTOs e Testes. O número é preservado porque é
> citado de fora; o arquivo leva o sufixo `b` para desempatar.

> Parte de [PADROES-BACKEND.md](../PADROES-BACKEND.md).

## Regra

Todo handler novo nasce com `<Handler>Tests.cs` espelhando a pasta da Application
(`Commands/<Feature>/`, `Queries/<Feature>/`).

- Nomes em português: `Handle_[Cenario]_[Resultado]` — catraca por projeto (`NomeDeTesteDeHandlerConformityTests`):
  nome fora do padrão em teste novo reprova o build.
- Happy path **e** caminho de falha; todo teste tem `Assert`.
- Setup: factory privada `CriarHandler(...)` com parâmetros opcionais defaultando para mocks,
  e builders privados `Criar<Coisa>(...)` para dados.
- `Assert` nativo do xUnit. Não introduzir NUnit/MSTest.
- Cobertura: **piso medido por módulo** (`tools/tests/backend-coverage-baseline.json`), que só sobe
  (registre a decisão num ADR). A meta é 95% de branch; a trava de 95% por módulo entra quando o piso dele chegar a
  90%. Caiu abaixo do piso, adicione teste antes de qualquer outra coisa.

```csharp
// Catalogo/Catalogo.Tests/Commands/CriarTabelaDePrecoCommandHandlerTests.cs:16-41
[Fact]
public async Task Handle_ComandoValido_RetornaTabelaDePrecoResponse()
{
    // Arrange
    var repoMock = new Mock<ITabelaDePrecoRepository>();
    repoMock
        .Setup(r => r.CodigoExisteAsync(EmpresaId, "TAB001", null, default))
        .ReturnsAsync(false);

    var tenantMock = new Mock<ITenantContext>();
    tenantMock.SetupGet(t => t.EmpresaId).Returns(EmpresaId);

    var handler = CriarHandler(repoMock.Object, tenantMock.Object);
    var command = CriarCommand("TAB001", "Tabela Teste");

    // Act
    var result = await handler.Handle(command, CancellationToken.None);

    // Assert
    Assert.Equal("TAB001", result.Codigo);
    repoMock.Verify(r => r.AdicionarAsync(It.IsAny<TabelaDePreco>(), default), Times.Once);
}
```

Handler que acumula erros de negócio tem teste obrigatório
`Handle_ComMultiplosErrosDeNegocio_DeveRetornarTodosOsErros`, cobrindo 2+ violações simultâneas.

> ⚠️ **FluentAssertions:** se o repositório o referencia só em um projeto (por exemplo, o de integração, fora do
> `.slnx`), não o espalhe para os demais; use `Assert`.

## Teste de arquitetura vale mais que prosa

Regra de arquitetura nova nasce como **teste de conformidade**, não como parágrafo. Se o repositório tiver
**dois** diretórios para eles, a divisão fica assim:

| Diretório | Nomes |
|---|---|
| `**/Architecture/` | `*ConformityTests.cs` |
| `**/Arquitetura/` | `Invariante*Tests`, `*GuardTests`, `*ConformidadeTests` |

Todo `*ConformityTests` do backend declara um `Piso_`/`Sabotagem_` (ou consta de uma lista-teto que só cai):
`GuardrailTemPisoOuSabotagemConformityTests` cobre o `Pedidos.Arquitetura.Tests` e
`GuardrailsDeOutrosProjetosConformityTests` os demais projetos de teste. Três catracas de estilo guardam o
legado: `UmTipoPorArquivoConformityTests` (regra 22), `ComentarioSucintoConformityTests` (regra 23) e
`DocPadroesCitaArquivoQueExisteConformityTests` (estes documentos). A divisão acompanha o **idioma do nome do teste**,
não o assunto — é deriva conhecida, e ninguém decidiu eleger um. Ao escrever um teste novo, siga o vizinho do módulo
que você está tocando; não migre os existentes.

`TenantOwnershipConformityTests` obriga todo `*CommandHandler` que busca
entidade com coluna de tenant a passar pelo `TenantOwnershipGuard`: um IDOR vira build vermelho, não
um comentário de review que alguém pode não escrever.

Guardrail que aceita exceção **exige motivo escrito por entrada** — sem ele a lista deixa de ser
revisável e o teste reprova.

## Dia de negócio: o relógio entra por parâmetro

"Hoje" é pergunta de negócio (vencimento, vigência, prazo, validade), e o dia certo é o do fuso do negócio (aqui,
Brasília). A regra recebe o relógio e pergunta a `CalendarioDeNegocio.Hoje(TimeProvider)` (`CalendarioDeNegocio.cs`,
`Pedidos.Shared.Tempo`); o teste injeta um `FakeTimeProvider` (`Microsoft.Extensions.Time.Testing`) com o instante que
quer provar.

- **Nunca `DateTime.Today`, `DateTime.Now` nem `DateTime.UtcNow.Date` em regra de dia.** O CI roda em UTC, e entre 21h e
  0h de Brasília o dia UTC já é o seguinte: o teste que passava de tarde quebra à noite, e a regra que usa o dia UTC
  rejeita o "hoje" digitado à noite. Em produção o resultado depende do `TZ` do contêiner.
- **Teste de dia fixa a borda.** Instante 23h30 de Brasília (02h30 UTC do dia seguinte) com o relógio falso, e a
  asserção sobre o dia de Brasília — não um instante "agora" que só prova no horário em que alguém rodou
  (`CalendarioDeNegocioTests.cs`).
- **Guarda.** `RelogioDoServidorConformityTests.cs` reprova `DateTime.Now/Today`, `DateTimeOffset.Now`,
  `TimeZoneInfo.Local` e `UtcNow.Date` em produção (corte técnico entra na lista com motivo escrito);
  `RelogioAmbienteNoDominioBaselineTests.cs` segura o teto de relógio ambiente em `Domain` e `Contratos`. Arquivo de
  teste fica fora das duas varreduras: no teste a regra é convenção sua.

> ⚠️ **Realidade:** testes de um serviço mais antigo podem ainda usar `DateTime.Today` (por exemplo
> `GeracaoDeXmlTests.cs`) e carregar o risco da janela de 21h a 0h. Teste novo não copia; migrar os antigos de carona
> fica de fora (regra 3).

## Cobertura medida

Um workflow (`cobertura-backend.yml`) mede a cobertura de **branch** de cada módulo (= projeto de teste) no cron
noturno e no dispatch — nunca em PR — e `tools/tests/validate-backend-coverage.mjs` cobra o piso. O relatório
por módulo vai para o resumo do job `consolidar` e para o artefato `cobertura-<Modulo>`. Localmente:
`tools/ci/cobertura-backend.sh <Modulo> <dir-saida>` e, depois, `node tools/tests/validate-backend-coverage.mjs <dir-saida>`.
PR que reduz um piso reprova (`piso-de-cobertura-nao-desce.yml`). Registre a primeira medição de cada módulo no
`backend-coverage-baseline.json`: o piso nasce um pouco abaixo do medido (por exemplo, medido 48.1%, piso 47.5%) e só sobe.

Fica fora da medição, com motivo no JSON: o projeto de testes de arquitetura, os de integração e de persistência.

## Dívida de cobertura

Guardrails no projeto de testes de arquitetura e um piso de cobertura mantêm a regra de pé; cada um tem teto ou piso
medido e uma `Sabotagem_` que prova que reprova:

| Regra | Guardrail | Situação |
|---|---|---|
| Todo handler (de todos os serviços) tem teste | `HandlerTemTesteConformityTests` | **sem teste = 0**; só por referência = 0, com dispensas nominais verificadas e motivo escrito |
| Todo teste verifica algo | `TesteSemAssertConformityTests` | 0 reprovados; dispensas nominais com motivo (testes de fumaça de construtor, fixtures sintéticas) |
| Handler que acumula erros prova que devolve todos | `HandlerQueAcumulaErrosTemTesteDeMultiplosErrosConformityTests` | 0 pendentes; dispensa só para teste em outro arquivo ou erro único por construção |
| Nome `Handle_<Cenario>_<Resultado>` | `NomeDeTesteDeHandlerConformityTests` | catraca por projeto de teste: projetos novos em 0 e legados com teto que só cai; teste novo fora do padrão reprova |
| Cobertura de branch por módulo | `tools/tests/backend-coverage-baseline.json` | piso por módulo que só sobe; ver "Cobertura medida" acima |

"Só por referência" é o handler cujo nome aparece num teste (`typeof`, `new`) sem que nenhum teste o execute: sem
`class <Handler>Tests` e sem `new <Handler>(` junto de `.Handle`/`.Send`. Quando aparecer um, a saída é um
`<Handler>Tests` ou uma entrada nominal que aponta o teste que de fato o exercita (o guardrail confere o arquivo).

## Como rodar

```bash
dotnet test src/Pedidos.Application.UnitTests/Pedidos.Application.UnitTests.csproj
```

```bash
dotnet test tests/Pedidos.Notas.Tests/Pedidos.Notas.Tests.csproj
```

Rode os projetos de teste que a sua mudança toca. Se o `.slnx` incluir só um deles, a suíte de verdade exige apontar
para os `.csproj`.
