# claude-code-padroes

Como eu organizo um projeto para o Claude Code acertar de primeira: o `CLAUDE.md`, as regras, os
padrões de back-end e front-end, as skills e os hooks que uso no dia a dia num sistema .NET + Angular
multi-tenant em produção.

A ideia central: **a IA repete o que vê**. Se o projeto tem padrão escrito, ela copia o padrão. Se a
regra importa, ela vira teste, e o teste reprova a IA quando ela erra.

Tudo aqui é genérico: os exemplos usam um SaaS de pedidos de mentira (`Empresa`, `Cliente`, `Pedido`,
`Fatura`). Copie, apague o que não serve e escreva o seu.

## O que tem aqui

| Caminho | O que é |
|---|---|
| [`CLAUDE.md`](CLAUDE.md) | Modelo do arquivo que o Claude Code lê sempre: stack, onde estão as regras e as regras que valem para o projeto inteiro |
| [`.claude/rules/`](.claude/rules/) | Regras que carregam só quando o Claude mexe em certos arquivos (`paths:` no topo): C#, Angular, migrations, domínio |
| [`.claude/docs/PADROES-BACKEND.md`](.claude/docs/PADROES-BACKEND.md) | Índice dos padrões de back-end: CQRS, API, DI, persistência, paginação, DTOs, testes, integrações, segurança, resiliência, arquitetura verificável |
| [`.claude/docs/PADROES-FRONTEND.md`](.claude/docs/PADROES-FRONTEND.md) | Índice dos padrões de front-end: componente, kit de UI, estilo, HTTP e rotas, build e testes, conformidade, navegação, arquétipos de tela |
| [`.claude/skills/`](.claude/skills/) | Skills próprias (abaixo) |
| [`.claude/agents/coletor.md`](.claude/agents/coletor.md) | Subagente barato para coleta mecânica (ler, varrer, contar) |
| [`.claude/hooks/`](.claude/hooks/) e [`.claude/settings.json`](.claude/settings.json) | Hooks: bloqueia `/tmp` em comandos de shell e recusa arquivo que não seja UTF-8 válido |

## Skills próprias

| Skill | Para quê |
|---|---|
| `fechar` | Fecha uma entrega: revisão proporcional ao diff, testes, confere contra o pedido, push e PR com rastreabilidade |
| `revisar-pr` | Review multi-ângulo de um PR, com os achados verificados por teste e postados como comentário |
| `dotnet-ddd-review` | Revisão de C#/.NET em camadas com DDD/CQRS por checklist sim/não, com arquivo e linha |
| `ralph-architecture-sweep` | Usa o [ralph](https://github.com/frankbria/ralph-claude-code) para varrer o código atrás de módulos para aprofundar e abrir issues |

E a minha skill de auditoria, em repositório próprio:
[gustavosilvani/auditoria-arquitetural](https://github.com/gustavosilvani/auditoria-arquitetural)

```
npx skills add gustavosilvani/auditoria-arquitetural
```

## Skills de outras pessoas que eu uso

Não estão copiadas aqui: instale da fonte, com os créditos de quem fez.

| Skill | Fonte |
|---|---|
| `grilling`, `grill-with-docs`: a IA me entrevista antes de construir | [mattpocock/skills](https://github.com/mattpocock/skills) |
| `improve-codebase-architecture`, `codebase-design`, `domain-modeling`, `diagnosing-bugs` | [mattpocock/skills](https://github.com/mattpocock/skills) |
| `writing-plans`, `dispatching-parallel-agents`, `brainstorming` | [obra/superpowers](https://github.com/obra/superpowers) |
| `impeccable`: revisão e polimento de interface | [pbakaus/impeccable](https://github.com/pbakaus/impeccable) |
| `frontend-design` | [anthropics/skills](https://github.com/anthropics/skills) |
| OpenSpec: proposta, decisões e tarefas escritas antes do código | [Fission-AI/OpenSpec](https://github.com/Fission-AI/OpenSpec) |

## Como usar no seu projeto

1. No Claude Code, dentro do seu projeto, rode `/init`: ele lê o código e escreve um `CLAUDE.md` inicial.
2. Pegue daqui o que faz sentido: a tabela "Onde estão as regras", as regras transversais, as pastas
   `.claude/rules/` e `.claude/docs/`. Troque os `[preencha: ...]` pela sua stack.
3. Escreva `.claude/rules/dominio.md` com as regras do **seu** negócio: o que nunca pode acontecer.
4. Copie as skills que quiser para `.claude/skills/` (do projeto) ou `~/.claude/skills/` (suas, em todo projeto).
5. Cada regra que importa, transforme em teste (veja `10-arquitetura-verificavel.md`). Regra em texto
   depende de alguém lembrar; em teste, vira build vermelho.

## Licença

[MIT](LICENSE). As skills de terceiros citadas acima seguem as licenças dos repositórios de origem.
