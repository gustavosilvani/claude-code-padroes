---
name: fechar
description: Fecha o trabalho já pronto na branch — revisão proporcional ao diff com correção dos achados, testes, verificação contra o pedido (issue ou especificação da mudança), push e PR com rastreabilidade do pedido; com `merge`, espera o CI verde, mergeia e limpa branch e worktree. Use quando o usuário disser "/fechar", "abre o PR", "abre a PR e mergeia quando o CI aprovar", "marge quando o CI passar".
---

# /fechar

| Chamada | Termina em |
|---|---|
| `/fechar` | PR aberto com CI verde |
| `/fechar merge` (ou `marge`, `mergeia`) | PR mergeado com CI verde, branch e worktree limpos |

**Autorização (regra 12):** a chamada é a autorização explícita da tarefa atual — `/fechar`
autoriza push e PR; o modo merge autoriza também o merge. É modo merge quando o argumento é
`merge`, `marge` ou `mergeia`, **ou** quando a skill foi acionada por um pedido do usuário que
inclui mergear ("abre a PR e marge quando o CI aprovar"). Sem nada disso, nunca mergeie.

**Pausas (regra 31):** siga as etapas sem perguntar "sigo?". Pare só por decisão que o padrão
do repo não cobre, bloqueio que você não resolve, ou achado que muda o escopo do pedido.
Perguntas independentes vão juntas (até 4).

## 0. Situar

- `git rev-parse --show-toplevel` e a branch atual. **Na branch principal, pare**: não há o que fechar.
- `git fetch origin <branch-principal>`; commite o que estiver pendente como mudança lógica.
- Diff de referência: `git diff --name-only origin/<branch-principal>...HEAD`.
- **Especificação da mudança (opcional):** se o projeto usa OpenSpec, a change que aparece em
  `openspec/changes/<nome>/` no diff ou a citada no pedido. Nenhuma → modo sem change.
- **Fonte do pedido:** a issue (`gh issue view <N>` quando a branch carrega o número),
  o `proposal.md`/`tasks.md` da change, se houver, e as mensagens do usuário nesta sessão.

## 1. Revisão proporcional ao diff

| O diff toca | Rode |
|---|---|
| qualquer coisa | `/code-review --fix` |
| `.cs` | `dotnet-ddd-review` |
| `.html` ou `.scss` | revisão visual de UI (a skill de design do projeto, se houver) |

`.ts` sozinho não dispara a revisão visual. Corrija todos os achados **exceto** os que mudam
comportamento que o usuário não pediu — esses viram pergunta. Commit `fix: achados de revisão`.

## 2. Testes

Rode o que o diff toca, pela regra 1 (`.claude/rules/golden-rules.md`), até ficar verde:

- backend: os `.csproj` de teste dos módulos tocados; com `.cs` no diff, os testes de
  arquitetura (`<Projeto>.Arquitetura.Tests`) **depois do último commit**;
- frontend: a suíte unitária (`npx vitest run` em `frontend/`); com `.ts`/`.html`, também o build de produção;
- rota Angular nova: o validador de cobertura de rotas do projeto, se existir.

Guarde os comandos e os números reais da saída — vão para o PR. Nunca estime contagem.

## 3. Verificação contra o pedido

**Com change OpenSpec:** rode `/opsx:verify` e trate por severidade:

| Nível | O que fazer |
|---|---|
| CRITICAL — trabalho previsto e não feito | implemente, volte à etapa 2, verifique de novo |
| CRITICAL — ambiguidade ou decisão | pergunte |
| WARNING no escopo | corrija |
| WARNING fora do escopo | liste no PR |
| SUGGESTION | liste no PR |

**Sem change:** releia a fonte do pedido e confira item a item (regra 24).

Nas duas formas, monte a **tabela de rastreabilidade**: cada item pedido → arquivo:linha do diff
ou teste que o cobre. Item sem contrapartida é trabalho pendente: volte e faça.

## 4. Arquivar

Com OpenSpec, arquive (`/opsx:archive`) só se **todas** as tarefas estão `[x]` e não sobrou
CRITICAL. O arquivamento vai na mesma PR. Caso contrário, a change fica aberta e o PR lista o
que falta. Sem OpenSpec, pule esta etapa.

## 5. Push e PR

- Se o projeto exige que toda PR referencie uma issue, e não há uma, crie com `gh issue create`
  (o pedido desta sessão vira o corpo) antes de abrir a PR, e ponha `Closes #N` no topo do corpo.
- `git push -u origin <branch>`.
- Corpo escrito num arquivo do **scratchpad da sessão** e passado com `--body-file` (nunca heredoc
  inline, nunca `/tmp`). PR já existente para a branch → `gh pr edit <N> --body-file`.
- Seções do corpo:
  1. **Resumo** — o que muda, em 2–4 linhas.
  2. **O que foi pedido → onde foi feito** — uma linha por item da tabela da etapa 3.
  3. **Testes** — comandos e números reais.
  4. **Pendências e fora do escopo** — WARNING/SUGGESTION listados, tarefas abertas, e o que
     ficou de fora do checklist de domínio (regra 25) e por quê.
  5. **Rodada de rejeição** — só quando for; as três respostas da regra 27.
- **Sem a seção 2 completa, não abra o PR.**

## 6. CI

Acompanhe com `gh pr checks <N> --watch` (em background, sem `sleep` em loop). Ao terminar,
leia os jobs, não só o resumo agregado:
`gh pr checks <N> --json name,state,bucket` e
`gh run list --commit <sha> --json name,status,conclusion`.

- `cancelled` costuma ser cancel-in-progress, não falha; job `skipped` por path-filter é normal;
- job de frontend verde sem o sumário de testes ("Test Files … passed") no log não vale — o runner de testes pode ter morrido;
- vermelho → corrija, commite, push, acompanhe de novo. Se não conseguir resolver, pare e reporte.

`/fechar` termina aqui: reporte o PR e o CI verde.

## 7. Merge — só com `/fechar merge`

- Se a branch principal não tem proteção, `gh pr merge --auto` mergeia na hora. Mergeie **só depois**
  do CI verde: `gh pr merge <N> --squash` — **sem** `--delete-branch`, que falha quando a branch
  está num worktree.
- Se o merge dispara deploy automático em algum ambiente, diga isso no relatório.

## 8. Limpeza — só com `/fechar merge`

- Branch remota: `gh api -X DELETE "repos/{owner}/{repo}/git/refs/heads/<branch>"` (422 = já
  apagada, ok).
- Branch local: `git branch -D <branch>` só se `git worktree list --porcelain` não a mostrar em uso.
- Worktree: remova (`git worktree remove <caminho>`) **só** se foi você quem o criou nesta
  sessão. Worktree de outra sessão ou criado pelo app não se toca.

## Relatório final

Uma lista curta: PR (link), CI, merge sim/não, change arquivada sim/não, pendências, e as
decisões que você tomou pelo padrão do repo, com a fonte, para o usuário vetar (regra 31).
