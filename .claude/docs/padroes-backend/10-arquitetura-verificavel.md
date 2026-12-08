# §10 — Arquitetura verificável: escolas por item, não por nome

Complementa a regra 26 do `CLAUDE.md` ("arquitetura se verifica com pergunta e com teste, nunca com
slogan"). A regra diz **como** cobrar arquitetura: `dotnet-ddd-review` e teste de conformidade; este
arquivo é o catálogo que ela consulta.

**Única seção sem bloco de código:** é catálogo de perguntas e nomes de padrão, não padrão de código. O
código de referência está nos testes que ela cita (`DependenciaDeCamadasConformityTests` e os vizinhos em
`<Projeto>.Arquitetura.Tests`).

## Onde cada escola vive aqui

Nenhuma delas é uma regra própria, porque cada uma já está fatiada em item checável:

| Escola | Onde está, em forma checável |
|---|---|
| **Clean Architecture** (regra de dependência) | `dotnet-ddd-review` §1: "algum tipo em `Domain` conhece HTTP, EF, MediatR ou `IServiceProvider`?", "regra de negócio nasceu em `Infrastructure`?", "`Controller`/`BackgroundService` apareceu em `Application`?" + `DependenciaDeCamadasConformityTests` |
| **DDD** | `dotnet-ddd-review` §2 (domínio rico vs anêmico, invariante na assinatura, value object) e §7 (mapeamento EF fora do domínio) |
| **SOLID** | `dotnet-ddd-review` §5: uma pergunta por princípio (SRP: "a classe faz três coisas? nomeie as três"; ISP; OCP; LSP) |
| **Clean code** | regras **2** (simplicidade), **3** (cirúrgica), **7** (nomenclatura), **15** (código morto/duplicado), **22** (um tipo por arquivo), **23** (comentário) |

Se for citar uma escola numa revisão, cite **o item**, não o nome dela.

## Quais itens sobem para nível de módulo

Vale aplicar as cinco letras uma a uma ao mapa modular do seu sistema. A formulação que costuma sobreviver:

- **SRP**: na formulação por ator: *"a que ator este módulo responde?"*. É o que separa fisco, operação,
  comercial e canais, e o que condena pasta que junta cinco atores.
- **OCP**: a pergunta é *"o que você teve que **abrir** para mexer?"*, não "está aberto para extensão?",
  que é infalsificável. Meça no histórico: quais arquivos (`Program.cs`, `ServiceCollectionExtensions.cs`)
  aparecem em quase todo commit?
- **DIP**: parcial, e é sobre a **direção** ("a porta pertence a quem a consome"), não sobre criar porta
  para tudo. Porta com um implementador único costuma ser **Facade**, não Port.
- **ISP**: só se aplica a interface que já existe.
- **LSP**: vale para **implementação de interface**, não para herança: se o projeto aboliu herança de
  comportamento do domínio ("composição sobre herança"), o `BaseEntity` é só *Layer Supertype* (Id,
  eventos, igualdade). A pergunta é *"todo adapter desta interface responde igual ao mesmo caso?"*; um
  teste que roda todos os adapters sobre o mesmo cenário é a verificação.

## Três formulações de DDD que resolvem discussão

- Vernon: um agregado **modificado** por transação. *Modificado*: criar vários agregados novos num único
  ato de negócio está **fora do escopo da regra**, porque a razão dela é contenção de concorrência, e
  agregado que ainda não existe não contende.
- Referenciar outro agregado **por identidade, não por navegação**.
- **Contexto delimitado ≠ módulo**: contexto tem linguagem própria, módulo é empacotamento. Contexto
  **não** é fronteira transacional (essa é o agregado) nem de deploy (essa é o produto).

## Toda decisão de arquitetura ganha o nome do padrão catalogado

Encurta o ADR e o torna defensável, e revela quando o desenho está errado (uma classe abstrata que recebe
a variação no construtor é **Strategy**, não Template Method, e então a herança é peso morto):

| Decisão | Nome |
|---|---|
| `Guid` + snapshot no lugar de navegação | Identity Field sobre Foreign Key Mapping (Fowler) |
| propriedade `virtual` do EF | Lazy Load (Fowler) |
| orquestrador de passos com estado durável | **Process Manager** (Hohpe), *não* Saga: Saga promete compensação por passo |
| interface com inversão real (infra implementa) | Port: um implementador é suspeito |
| interface que apresenta face pequena do módulo | Facade (GoF): um implementador é o esperado |
| serviço que encapsula sistema externo | Gateway (Fowler) + Camada Anticorrupção (DDD) |
| tabela (estado, ação) no agregado, handler só traduz | *Tell, Don't Ask* + tabela de decisão, guardada por `TabelaDeTransicaoConformityTests` |
| guardrail declara piso ou sabotagem, sem lista de pendentes | teste de nome `Piso_`/`Sabotagem_`/`Ancora_`/`Descoberta_`…, guardado por um conformity test que varre os demais; no front, `guardrail-tem-piso.conformity.spec.ts` |
| regra de documento com várias cópias passa a ter um dono (ex.: validação de CNPJ/CPF) | *Information Expert* (GRASP) no value object (`Cnpj.TryRaiz`/`MesmaRaiz`), guardado por conformity test, com SQL traduzido dispensado por motivo escrito |
| ordem e perguntas de um Process Manager sobre linhas independentes | *Information Expert* (GRASP) num objeto de domínio montado, **não** agregado: as etapas mudam por eventos diferentes (Vernon, agregado pequeno) |
| pré-requisitos que bloqueiam um ato, devolvidos todos de uma vez | **Specification** (Evans/Fowler) com **Notification** (Fowler), ex.: `ProntidaoDoPedido`, lida pela situação e pelo lote |
| dois agregados no mesmo ato do usuário | exceção ao "um agregado por transação" pelo critério do Vernon (*a consistência é trabalho do usuário que executa o caso de uso*), com concorrência otimista nos dois e teste em Postgres, ex.: `MoverItensDePedidoCommand` |
| componente de UI que esconde biblioteca de terceiro | **Facade** (GoF); vai ao `@app/ui` quando um segundo **produto** o usar |
| leitura de dado de outro módulo, traduzida para o vocabulário local | Gateway + Camada Anticorrupção com dois adapters (real e o dos testes): seam real, não repasse |
| a tela pergunta ao servidor o que a coisa admite agora, com o motivo | Elegibilidade de Ação: *Tell, Don't Ask* na leitura, com código por impedimento e teste de paridade contra o comando |
| o nível acima dos módulos (deployáveis, quem chama quem, com qual credencial, dono de cada schema) | **Context Map** (Evans) executável: registro à mão conferido contra os composes e o código, guardado por `MapaDoEcossistemaConformityTests` |
| o que é do nível comum não referencia produto, e cada funcionalidade comum tem uma forma só | **Dependency Rule** (Martin) um nível acima dos módulos, com lista de exceções que só cai: motivo e etapa por entrada, teto, entrada sem uso reprova |
| todo produto publica os próprios fatos ou escreve por que não | **Published Language** (Evans) por declaração, guardado por um conformity test sobre o mapa |
| o registro permanente nunca carrega dado pessoal | **Privacy by Design** na declaração do tipo, guardado por conformity test sobre o vocabulário comum |
| o serviço comum conhece só o que os produtos publicam | **Anti-Corruption Layer** ao contrário: o serviço do nível não lê o modelo de ninguém |
| o schema comum tem papel de banco próprio, e só o hospedeiro o usa | **Database per Service** em passo 1 (schema e papel); a imutabilidade do fato é do banco, provada em teste de persistência |
