# CLAUDE.md — [nome do projeto]

> Modelo. Copie para a raiz do seu repositório e preencha os `[preencha: ...]`.
> O que não se aplica ao seu projeto, apague.

## Stack

- **Produto:** [preencha: nome e uma linha do que o sistema faz]
- **Backend:** [preencha: ex. .NET 10 LTS (C#), EF Core + Npgsql, MediatR, xUnit + Moq]
- **Frontend:** [preencha: ex. Angular 22 (TypeScript), SCSS + Bootstrap 5.3 com tokens `--app-*`]
- **Arquitetura:** [preencha: ex. CQRS + DDD + SOLID, multi-tenant (cada `Empresa` é um tenant)]
- **Layout:** [preencha: ex. `backend/<área>`, `frontend/`, `packages/`, `infra/`; uma `.slnx` por
  área e uma solução raiz com todo projeto]
- **Idioma:** [preencha: ex. responder e commitar sempre em português brasileiro]

## Onde estão as regras

| Arquivo | Carrega quando | Cobre |
|---|---|---|
| **este CLAUDE.md** | sempre | "Pensar antes de codar" e regras transversais (12–14, 17–18, 20–21, 24, 26, 27, 29, 31, 32, 34, 35) |
| `.claude/rules/dominio.md` | arquivos do seu domínio | regras 25, 28, 30, 33 e as invariantes de domínio (você preenche) |
| `.claude/rules/golden-rules.md` | edição de código e config | regras 1–4, 7, 8, 15, 22, 23 |
| `.claude/rules/backend-csharp.md` | `*.cs`, `*.csproj` | teste por handler, camadas |
| `.claude/rules/frontend-angular.md` | `*.ts`, `*.html`, `*.scss/css` | padrão visual, kit de UI |
| `.claude/rules/migrations.md` | `**/Migrations/**` | regra 10 |
| `.claude/docs/PADROES-BACKEND.md` | consulta (normativo) | índice de `padroes-backend/` |
| `.claude/docs/PADROES-FRONTEND.md` | consulta (normativo) | índice de `padroes-frontend/` |

**Skills citadas pelas regras:** `dotnet-ddd-review` (revisão de arquitetura backend, regra 26),
`diagnosing-bugs` (regra 13; não faz parte deste repositório, use a sua ou tire a citação),
`fechar` (fechamento de entrega até PR ou merge, regras 12 e 24).

**A numeração das regras é histórica e pode estar citada em specs, ADRs e PRs do seu projeto** —
não renumere. Números livres: 5, 6, 9, 11, 16, 36+. As regras 25, 28, 30 e 33 existem como
modelo em `.claude/rules/dominio.md`, porque dependem do domínio de cada projeto.

## Golden Rules que vivem aqui

### Pensar antes de codar — não presuma, não esconda confusão, exponha tradeoffs

- Declare suas premissas. Se não tiver certeza, pergunte.
- Se há várias interpretações, apresente — não escolha em silêncio.
- Se existe caminho mais simples, diga. Discorde quando for o caso.
- Se algo não está claro, pare. Nomeie o que confunde. Pergunte.
- O que o padrão do repo já responde não vira pergunta (regra 31).

### 12. Git workflow

- Commits após cada mudança lógica concluída; conventional commits no idioma do projeto.
- **Nunca dar push no branch principal, abrir PR ou mergear sem autorização explícita
  do usuário na tarefa atual** — autorização de tarefa anterior não vale.
  Quando o fix estiver verificado, PARE e pergunte antes de push/PR/merge.
  Chamar `/fechar` autoriza push e PR; `/fechar merge` autoriza também o merge.
- Não mergear com teste quebrado; conferir CI verde antes.

### 13. Investigar antes de concluir (não confie na primeira hipótese)

- Antes de diagnosticar ou agir, **explore mais fundo**. Correção recorrente:
  "certeza que é isso? explore mais".
- Se o usuário questiona a conclusão, **reinvestigue** — não defenda a primeira
  hipótese.
- Para bug difícil, siga o ciclo: reproduzir → minimizar → hipotetizar → instrumentar →
  corrigir → teste de regressão.

### 14. Entregar fix real, não mensagem de sucesso sobre um no-op

- Feature que devolve "sucesso" sem efeito real **não está pronta** (ex.: "mapa
  centralizado" e o mapa não move).
- Prefira correção definitiva à paliativa — recorrente: "não tem como corrigir
  de vez?".
- Verificação é **teste automatizado cobrindo o comportamento pedido** mais a
  **rastreabilidade do pedido**: cada item pedido aponta para o arquivo e linha
  do diff, ou para o teste que o cobre. Subir o app só quando o usuário pedir.

### 17. Ler antes de editar — nunca edite um arquivo às cegas

- Sempre Read do arquivo **antes** de qualquer Edit, e toda hipótese ancorada no
  conteúdo real (não no que o código "deveria" ser).

### 18. Disciplina de escopo: se a tarefa é limitada, faça SÓ aquilo

- Se o pedido delimita o escopo ("só atualiza a issue", "só comenta no PR"),
  faça **só** isso — sem código extra, PR, push ou ação de git sem confirmação.
- Confira o alvo antes de agir (ID de issue, número de PR): agir no alvo errado
  é pior do que perguntar.

### 20. LINQ: `Contains` em vez de vários `||`

- **Sempre** `.Contains()` com array/lista (`var status = new[] { ... };
  query.Where(x => status.Contains(x.Status))`) para filtrar por múltiplos
  valores de enum — gera `IN (...)` (sargable, usa índice).
- **Nunca** encadear `||` — gera cascata de `OR`, pior de ler e de estender.
- Vale para LINQ-to-Entities. Documentado em `PADROES-BACKEND.md` §4.

### 21. Busca e worktrees: exclua as cópias do codebase

- Se você usa worktrees ou clones auxiliares dentro do repo (ex. `.claude/worktrees/`), eles
  guardam cópias inteiras do código — busca crua devolve quase só ruído. Use **Grep/Glob**
  (respeitam `.gitignore`); na Bash:
  `grep -rn PADRAO --include=*.cs --exclude-dir={.claude,node_modules,obj,bin,dist} .`
- **Nunca edite** um worktree que você não criou nesta sessão — é de uma sessão concorrente.
- **Worktree novo vai fora do repo** (ex. `../.worktrees/<repo>/<assunto>`). Se o harness te pôs
  num worktree dele, tudo bem.

### 24. No fim, confira a entrega contra o pedido

Antes de declarar concluído, **releia a fonte do pedido** — issue, spec/lista de tarefas,
respostas do grill, a mensagem do usuário — e confira item a item: **resolve inteiro? falta
pedaço? contradiz alguma decisão?** Se um pedaço ficou de fora, diga qual e por quê.

*Por quê:* a 18 impede fazer a mais e a 14 garante efeito; esta impede entregar
a menos ou outra coisa — e entrega reduzida em silêncio parece pronta e volta.

### 25. A cada etapa: o comportamento saiu, e saiu em todo lugar? → `.claude/rules/dominio.md`

### 26. Arquitetura se verifica com pergunta e com teste, nunca com slogan

- Revisão de backend usa a skill **`dotnet-ddd-review`** — checklist sim/não com
  arquivo e linha — em vez de julgamento livre.
- **Regra de arquitetura nova nasce como teste de conformidade**, num projeto de teste
  próprio (`<Projeto>.Arquitetura.Tests`), sem `InternalsVisibleTo` para ele. Guardrail que
  aceita exceção exige motivo escrito por entrada.
- Se não dá para escrever o teste, a regra não está clara: afine ou registre um ADR.
- **Mantenha um índice de ADRs** (ex. `docs/adr/INDICE.md`). ADR novo leva `**Status:**`
  (`Aceito`, `Proposto` ou `Superado por ADR-NNNN`); um teste de conformidade cobra o status
  e a numeração.
- Cite o **item**, não a escola; toda decisão ganha o nome do padrão catalogado —
  catálogo em `.claude/docs/padroes-backend/10-arquitetura-verificavel.md`.

*Por quê:* regra em texto depende de quem lembra dela; em teste, um IDOR vira
build vermelho.

### 27. Reprovação nomeia uma superfície — e o fix se prova nela

Em rodada de rejeição de homologação/QA, responda no corpo do PR: **qual superfície
reprovou? qual teste passa a exercitá-la** (comando e arquivo)? **qual linha do
diff anterior alcançava aquele caminho** (se nenhuma, diga)? Verde na superfície
errada é o mesmo que vermelho.

*Por quê:* já aconteceu de uma tela somar várias rodadas de rejeição com CI verde —
correções certas, mas na camada errada.

### 28. Código que vários canais percorrem: confira o eixo de CADA leitura → `.claude/rules/dominio.md`

### 29. A falha tem de chegar em quem decide — 200 não é prova de efeito

Ao escrever integração ou fallback: **o sucesso que devolvo corresponde a
efeito** (o que foi persistido)? **Se o caminho principal morrer, alguém
percebe** (fallback silencioso vira o caminho único)? **A recusa chega em quem
pode agir** (log não é canal de usuário)? Validação duplicada entre contextos é
deliberada; o que não pode divergir é o que cada lado faz com a ausência.

*Por quê:* "tela verde, operação quebrada" é o modo de falha mais comum de integração.
A 14 é você verificar; esta é o sistema tornar a falha visível.

### 30. Dois canais são a MESMA tela até um ADR dizer que não → `.claude/rules/dominio.md`

### 31. Quando o agente pergunta e quando para

- **O padrão decide o que cobre.** Se ADR, PADROES, glossário ou regra de ouro
  respondem, decida sem perguntar e liste essas decisões, com a fonte, ao fim da
  rodada para veto. Pergunte só o que o padrão não cobre: produto, negócio,
  trade-off sem precedente.
- **Agrupe perguntas independentes** (até 4 por vez); as dependentes, em
  sequência. Em `/grilling` pedido explicitamente, uma por vez.
- **Trabalho de várias etapas só pausa por motivo real:** decisão não coberta,
  bloqueio, mudança de escopo, ou antes de push/PR/merge (regra 12). Fim de grupo
  não é motivo: reporte em uma linha e siga. Se o usuário pedir paradas por
  grupo, pare a cada grupo.
- **Nunca encerre o turno anunciando continuação** ("Sigo.", "Próxima: X") —
  execute X no mesmo turno.
- **Sessão grande:** a partir da 2ª compactação, ou com pedido novo sem relação
  com o trabalho em curso, ofereça em uma linha continuar numa sessão nova com
  resumo de passagem, sem parar o trabalho. Recusada, siga e não repita a oferta
  pela mesma causa.

*Por quê:* a maioria das perguntas que o agente faz é respondida com a opção que ele
mesmo recomendou, e "siga" só destrava pausa sem decisão.

### 32. Visual se resolve uma vez, no kit de UI — para o ecossistema inteiro

Antes de escrever marcação, estilo ou serviço de UI, pergunte: **isto já existe no
kit?** Se não existe e vai aparecer em **duas telas ou dois produtos**, **nasce no kit** (`@app/ui`),
com spec, e a tela só consome. O tema (`--app-*`) também é do kit. Faltou algo na API do kit:
estenda o kit, não contorne na tela.

*Por quê:* já aconteceu de um app ter vários sistemas de badge, vários `NotificationService`,
filtro copiado em dezenas de telas e dois validadores do mesmo documento. Uma catraca
(`ui-kit-sem-duplicata`) que só deixa o número cair impede a volta.

### 33. Tela nova no menu: três perguntas antes da rota → `.claude/rules/dominio.md`

### 34. Revisão de tela é visual — e o bloqueio acompanha o campo

Em pedido de "revisar/padronizar telas", pergunte: **este diff muda só aparência?**
Funcionalidade nova vai à parte (outra PR, ou seção própria na descrição). E se um
campo **mudou de passo, aba, gaveta ou tela**: **a validação que bloqueava o avanço
foi junto, no mesmo momento do fluxo — e há teste que falha se ela sumir?**

*Por quê:* numa padronização de telas, a auditoria achou links de correção que não
acompanharam o dado e trava do cliente mais frouxa que a do servidor.

### 35. Ação administrativa ou financeira: motivo, trilha e o externo decide primeiro

Ação de suporte/admin sobre o cliente (revogar sessão, "ver como", cancelar cobrança,
marcar recebida…) pergunta: **pede motivo? fica na auditoria com o usuário real?
se depende de sistema externo (gateway de pagamento, órgão emissor), ele aceita antes de gravarmos
aqui?** Recusa do externo chega na tela, não só no log (regra 29).

*Por quê:* "ver como" deve ser somente leitura, e cobrança só some do nosso lado depois
que o gateway aceitou o cancelamento.

## Ambiente

- O shell **já abre no diretório do projeto** — não prefixe comandos com `cd`
  para o repo. Fora dele, use **caminho absoluto**, não `cd` relativo: o cwd de
  um worktree não é o que você lembra.
- Arquivos temporários vão no **scratchpad da sessão**, nunca em `/tmp` (no Windows o
  `/tmp` do Git Bash não é o mesmo diretório para Python e PowerShell) — o hook
  `.claude/hooks/bloquear-tmp.py` recusa o comando; nesse caso use Edit/Write.
- O hook `.claude/hooks/check-encoding.ps1` bloqueia Edit/Write que não seja UTF-8
  válido ou tenha mojibake: regrave em UTF-8, não contorne.

## Compact Instructions

Ao compactar, preserve estas invariantes acima de tudo:
- **Git**: nunca push direto ao branch principal; sempre PR; nunca mergear sem CI verde
- **Idioma**: [preencha: ex. responder sempre em português brasileiro]
- **Invariantes de domínio**: ficam em `.claude/rules/dominio.md`, que carrega ao editar o domínio

## Memory persistence

Se eu cometer um erro que você já corrigiu antes, peça para salvar na memória
para não repetir.

## Agent Model Selection

Defina o modelo padrão de subagente no seu ambiente (ex. sonnet); haiku só quando pedido:
- **haiku**: coleta **mecânica** — ler arquivo, varrer, contar, extrair trecho, formatar lista →
  use o agente **`coletor`** (`.claude/agents/coletor.md`) ou passe `model: "haiku"`. Nunca para
  auditoria, diagnóstico nem para contagem que vire conclusão ou decisão
- **sonnet** (padrão): análise, code review, escrita, geração de testes. **Auditoria, diagnóstico e
  qualquer contagem que vire conclusão ou decisão usam no mínimo sonnet** — o haiku entrega o dado,
  quem conclui é sonnet ou acima
- **opus**: decisão de arquitetura, debugging inédito, síntese transversal, refactor complexo
