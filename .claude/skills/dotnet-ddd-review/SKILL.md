---
name: dotnet-ddd-review
description: 'Revisão de código C#/.NET em arquitetura de camadas com DDD/CQRS. Checklist fechado de perguntas respondíveis (não "segue SOLID?"). Só revisa — nunca altera código. Use sob demanda em PR de backend.'
---

# Revisão DDD/SOLID — .NET em camadas

Derivada de `dotnet-design-pattern-review`, que é escrita para **aplicação de
console/CLI** (cobra `SetupCommand(IHost)`, namespaces `{Core|Console}.{Feature}`,
`.resx` de mensagens). Aplicada a uma API em camadas, aquela skill produz ruído
com cara de achado e empurra o código para longe do desenho — por isso este fork.

**Não altere código. Só revise.** Saída: lista de achados, cada um com arquivo,
linha e o que fazer. Se não houver achado numa seção, diga "sem achados" — não
invente para preencher.

## Regra de ouro do formato

Toda pergunta abaixo é **respondível com evidência**: um arquivo, uma linha, um
tipo. Se você se pegar respondendo "sim, o código segue o princípio X", a
pergunta estava mal feita — volte e aponte o *lugar*. Achado sem localização não
é achado, é impressão.

## 1. Camadas (mecânico já cobre parte disto)

Os invariantes de referência entre projetos devem ser testados por um teste de
arquitetura (ex.: `InvariantesDeCamadaTests`) e **não precisam ser revisados por
leitura**. O que sobra para o olho:

- Algum tipo novo em `Domain` conhece HTTP, EF, MediatR ou `IServiceProvider`?
- Alguma regra de negócio nasceu em `Infrastructure` (repositório decidindo o
  que pode ou não pode) em vez de na entidade?
- Um `BackgroundService`, `Controller` ou middleware apareceu em `Application`?
  (se o projeto tem desvio conhecido documentado, não reabra, mas não amplie)

## 2. Modelo de domínio rico vs anêmico

- A entidade nova tem comportamento, ou só getters/setters com a regra morando
  no handler? Aponte o método que deveria estar na entidade.
- Invariante que só pode ser satisfeito na criação está na **assinatura**
  (construtor ou factory de cenário), ou é método opcional pós-`new` que dá para
  esquecer? ("disciplina não é garantia")
- Se a entidade aceita estado parcialmente preenchido, isso é cenário legítimo
  (ex.: rascunho) ou é invariante furado?
- Value object foi usado onde há igualdade por valor, ou passaram `string`/`Guid`
  soltos que qualquer um pode trocar de ordem?

## 3. CQRS — o erro que compila e falha em runtime

- Todo handler de escrita implementa `ICommand`/`ICommand<T>` e **nenhum** usa
  `IRequest<T>`? O `UnitOfWorkBehavior` só dispara `SaveChangesAsync` para
  `ICommand<>` — com `IRequest<T>` a entidade entra no change tracker e **nunca é
  salva**, sem erro nenhum. É o achado de maior severidade desta lista.
- Handler de leitura implementa `IQuery<T>`?
- O handler está fino — valida, chama repositório, retorna? Ou tem cálculo de
  regra que pertence ao domínio?

## 4. Canais de erro — três, pela natureza da falha

- Checagem de pertencimento de tenant usa o guard de tenant do projeto
  (ex.: `TenantOwnershipGuard`) e retorna `NaoEncontradoFail` (404 opaco)? **403
  aqui é bug de segurança** — revela a outro tenant que o recurso existe.
- Falha de permissão que o usuário *deve* saber que é permissão lança
  `ForbiddenException`, em short-circuit, fora da lista acumulada?
- O resto usa `Result`/`Result<T>` tipado? (não existe `Result.ForbiddenFail` —
  se alguém introduziu, é achado)
- Duas ou mais regras de negócio **independentes**: foram acumuladas em
  `Result<T>.FalhaValidacao(erros, msg)`, ou o handler para na primeira?
  Pré-requisito e autorização continuam short-circuit — não confunda.

## 5. Injeção e SOLID onde dá para apontar o dedo

- A dependência nova entra por **interface** ou o concreto foi instanciado com
  `new` dentro do handler? (DIP — este é verificável, "segue DIP?" não é)
- O serviço/handler/`DelegatingHandler` novo foi **registrado no `Program.cs`**?
  Falta de registro compila e quebra em runtime.
- A interface nova obriga implementadores a métodos que eles não usam? (ISP —
  aponte o implementador que lança `NotImplementedException` ou retorna default)
- A classe cresceu para "faz três coisas"? Nomeie as três. (SRP)
- Para atender ao requisito, foi preciso **editar** um `switch`/cadeia de `if`
  que já cresce a cada caso novo? Aponte a linha e diga quantos casos ela tem
  hoje. (OCP — a pergunta não é "está aberto para extensão?", que é
  infalsificável; é "o que você teve que abrir para mexer?")
- Alguma sobrescrita quebra a promessa da base: lança `NotImplementedException`,
  devolve `null`/vazio onde a base promete valor, aperta uma pré-condição, ou
  ignora o parâmetro que a base usa? (LSP — aponte a classe base e a linha da
  sobrescrita; se ninguém herda de ninguém, responda "não se aplica")

## 6. O valor que ninguém escolheu — `default`, slot 0, ausência

Esta seção existe porque o achado mais grave já encontrado por esta skill estava
aqui, e nenhuma das outras perguntas chegava perto dele: um enum público de
status de documento tinha `Autorizado` no slot 0, então `default(T)` — struct não
inicializado, `null` no JSON, campo não preenchido — **afirmava que o documento
estava autorizado**. Compilava, passava nos testes, e mentia.

- **Enum novo: o membro do slot 0 é o valor mais seguro se acontecer por
  acidente, ou o mais perigoso?** Aponte o membro. Se o slot 0 for um estado
  real e afirmativo, é achado — o slot 0 deveria ser sentinela
  (`Desconhecido`, `NaoInformado`) ou o enum deveria começar em 1.
- **Alguma conversão devolve `default` em vez de falhar?** `return default`,
  `?? default`, `TryParse` cujo `false` é ignorado. Aponte a linha: o valor
  devolvido é uma afirmação sobre o mundo, e `default` afirma o primeiro membro.
- **`Enum.IsDefined` ou `Enum.TryParse` estão sendo usados como validação de
  entrada externa?** Os dois aceitam **número em string** — `"3"` vira o membro
  de valor 3, que É definido e passa. Se o valor vem do fio, precisa de guarda
  além disso (ida-e-volta com a serialização canônica é a mais simples).
- **Campo não-anulável de contrato tem default implícito?** `string` vazia,
  `DateTime.MinValue`, `Guid.Empty`, `0` — algum deles vira afirmação falsa se
  o produtor esquecer de preencher?
- **Coleção vazia e `null` significam a mesma coisa** neste código, ou a
  diferença importa e não está sendo distinguida?

## 7. Persistência e consulta

- Filtro por múltiplos valores usa `.Contains()` com array (gera `IN`), ou
  encadeia `||`?
- Query nova respeita o filtro de tenant, ou dá para vazar dado de outra
  empresa?
- Mapeamento EF ficou em `Infrastructure/Persistence/Configurations`, fora da
  entidade?

## 8. Testes

- Todo `*CommandHandler`/`*QueryHandler` novo tem `*Tests` no lugar certo, com
  nome `Handle_[Cenario]_[Resultado]` em português?
- Cada teste tem `Assert`? Cobre caminho feliz **e** de falha?
- Se há 2+ regras independentes, existe o teste
  `Handle_ComMultiplosErrosDeNegocio_DeveRetornarTodosOsErros`?

## Severidade

Ordene os achados assim, e diga qual é qual:

1. **Quebra silenciosa** — `IRequest<T>` em vez de `ICommand<>`, 403 onde devia
   ser 404 opaco, DI não registrado, vazamento de tenant. Compila, passa no
   teste, falha em produção.
2. **Erosão de camada** — regra no lugar errado, dependência concreta, entidade
   anêmica. Não quebra hoje; cobra juros.
3. **Estilo e clareza** — nome, tamanho, duplicação. Reporte, mas não gaste o
   orçamento de atenção da revisão aqui.
