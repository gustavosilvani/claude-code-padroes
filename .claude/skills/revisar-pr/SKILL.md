---
name: revisar-pr
description: Review max-effort e multi-ângulo de um PR de um projeto .NET/Angular, com verificação por testes e findings postados como comentários inline no GitHub. Use quando o usuário pedir "revisar PR", "review do PR #N", "max-effort review" ou "comenta no PR". Nunca faz merge nem push.
---

# Revisar PR (max-effort)

Revisão completa de um pull request: análise multi-ângulo do diff, verificação por testes e publicação dos findings como comentários inline via `gh`. **Esta skill NUNCA faz merge, push ou fecha o PR.**

## Entrada

- `$ARGUMENTS` pode conter o número do PR (ex.: `42` ou `#42`). Se ausente, descubra com `gh pr list` / `gh pr view` para a branch atual e **confirme o número com o usuário antes de postar qualquer comentário**.

## Passo 1 — Carregar o PR por completo

```bash
gh pr view <N> --json title,body,baseRefName,headRefName,files,additions,deletions
gh pr diff <N>
```

- Leia o diff INTEIRO. Para arquivos com mudanças grandes, leia o arquivo completo no working tree (regra 17 do CLAUDE.md: nunca analisar às cegas).
- Liste os arquivos tocados e classifique: backend (.cs), frontend (.ts/.html), config, migration, teste.

## Passo 2 — Review multi-ângulo

Analise o diff sob CADA um destes ângulos (não pule nenhum):

1. **Correção/bugs:** lógica invertida, null refs, off-by-one, case-sensitivity, exceções engolidas, condições de corrida, await faltando.
2. **CQRS/persistência:** handlers de escrita implementam `ICommand<>` (nunca `IRequest<>` — pula `SaveChangesAsync` silenciosamente); handlers thin; repositórios no padrão.
3. **DI:** todo service/handler/`DelegatingHandler` novo registrado em Program.cs/Startup (compila mas quebra em runtime se faltar).
4. **EF Core/migrations:** mapeamentos, nomes de tabela no padrão do projeto, idempotência, coluna de tenant (`EmpresaId`) onde couber.
5. **Angular/OnPush:** mutação de array/objeto na mesma referência, `detectChanges()`/`markForCheck()` faltando, padrão visual do kit de UI (formulário, diálogo de confirmação).
6. **Testes:** todo handler novo/alterado tem teste xUnit+Moq nomeado em português (`Handle_Cenario_Resultado`), com happy path E failure path.
7. **Segurança:** secrets/chaves hardcoded, CORS em microserviços browser-facing, dados sensíveis em log, acesso entre tenants (IDOR).
8. **Código morto/duplicado:** lógica duplicada que deveria reusar existente, config órfã.

Para cada finding: arquivo, linha, severidade (bug/risco/sugestão) e justificativa concreta apontando o código.

## Passo 3 — Verificar com testes

Execute as DUAS suítes e inclua o resultado no resumo (ajuste os caminhos ao projeto):

```bash
dotnet test <caminho-do-projeto-de-testes>.csproj --no-restore
cd frontend && npx vitest run
```

Se o PR alegar correção de bug, verifique se existe teste de regressão cobrindo o cenário.

## Passo 4 — Postar findings no PR

- Confirme com o usuário o número do PR antes do primeiro comentário (regra 18: alvo certo).
- Poste findings como comentários inline:

```bash
gh api repos/{owner}/{repo}/pulls/<N>/comments -f body="..." -f commit_id="<sha>" -f path="<arquivo>" -F line=<linha> -f side=RIGHT
```

- Finalize com um comentário-resumo no PR (`gh pr comment <N> --body "..."`): contagem de findings por severidade, resultado das suítes de teste, e veredito (aprovar / precisa de mudanças).
- Comentários em **português**.

## Limites rígidos

- **NUNCA** `gh pr merge`, `git push`, fechar o PR ou commitar correções por conta própria.
- Se o usuário pedir para aplicar os fixes, isso é uma tarefa separada após a revisão — peça confirmação.
