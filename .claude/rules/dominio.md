---
paths:
  - "backend/**"
  - "frontend/src/**"
  - "frontend/e2e/**"
---

# Regras de domínio — modelo para preencher

> Ajuste os `paths:` acima para as pastas do seu domínio. Este arquivo carrega ao tocá-las e guarda
> o que só faz sentido no seu produto. As regras transversais ficam no `CLAUDE.md`.
> **A numeração é histórica: não renumere.** Os exemplos usam um SaaS multi-tenant de pedidos
> (`Empresa` é o tenant; `Cliente`, `Produto`, `Pedido`, `ItemDoPedido`, `Fatura`, `Pagamento`).
> Troque pelos seus.

### 25. A cada etapa: o comportamento saiu, e saiu em todo lugar?

Antes de marcar uma etapa como feita: **o comportamento acontece** (teste que cobre a etapa)?
**Foi aplicado em todos os eixos** do seu produto? Liste os seus; por exemplo:

- **documento/entidade:** `Pedido`, `Fatura`, `Pagamento` — a regra vale para os três?
- **tenant/papel:** empresa cliente e empresa fornecedora;
- **camada:** Domain até Angular;
- **superfície:** tela, API pública, webhook;
- **cliente:** web e app móvel;
- **ajuda:** a documentação e a ajuda da tela dizem isto?

Confira buscando o padrão análogo com Grep, não lembrando. Eixo que ficar de fora: registre
qual e por quê.

*Por quê:* "paridade" é o retrabalho de aplicar depois o que devia ter saído junto — mudança
certa num eixo só.

### 28. Código que vários canais percorrem: confira o eixo de CADA leitura

Em código alcançado por mais de um canal (ex. o portal da empresa e o portal do cliente final),
pergunte por leitura: **quem é o tenant aqui, e este método sabe buscá-lo?** No portal a fonte é
o tenant autenticado, nunca o id do corpo. Um método `…DaEmpresaAsync` chamado no canal errado
devolve `null` e degrada calado. Vale para índice único: um identificador global (ex. número
de nota fiscal) é único no mundo, não só na sua tabela.

Dois casos para ter com nome:
- **Dado do parceiro que vai ao documento** (regime, UF, inscrição) vem de um "efetivo" que
  considera a cópia do vínculo, não o cadastro global; um teste de conformidade cobra.
- **Comando do super-admin sobre o tenant da rota** lê pela travessia com o **id do alvo**
  (`…ParaTravessiaDePlataformaAsync(tenantId)`). O super-admin não tem tenant: o `ListarAsync`
  lança `LeituraSemTenantException`, e com tenant leria o cliente errado.

*Por quê:* já aconteceu várias vezes sem quebrar teste. A 25 é o que você escreve;
esta é o que você chama.

### 30. Dois canais são a MESMA tela até um ADR dizer que não

Se o produto tem dois portais (ex. empresa e cliente final), toda funcionalidade nasce nos dois;
só um ADR dispensa um lado. Antes de terminar: **a rota existe nos dois? a tela existe nos dois?
o que a de lá mostra é o que a de cá mostra?**

*Por quê:* assimetria não quebra nada, ela falta — o dado existia no banco e sumia num dos
portais. A 25 é o que você escreve, a 28 o que você chama, esta o que existe.

### 33. Tela nova no menu: três perguntas antes da rota

**Em qual dos grupos ela entra? O grupo continua com até N itens (ex. 6) — senão vira card
de hub? Existe nos dois portais?** Cadastro e configuração são **card de hub**, não
item de menu. O modelo do menu alimenta busca (Ctrl+K) e breadcrumb — não crie
rótulo em outro lugar. Detalhes em `padroes-frontend/07-navegacao.md`; um teste de conformidade
de navegação cobra alcance, limite e paridade.

*Por quê:* o menu cresce item a item até dezenas de entradas, e a busca ganha lista própria
desatualizada.

## Invariantes do domínio (o que preservar ao compactar)

Liste aqui, em uma linha cada, o que quebra o produto se esquecido. Exemplos para o domínio de
pedidos; substitua pelos seus:

- **Pedido faturado é imutável:** corrigir é emitir nova fatura, nunca editar.
- **Banco compartilhado:** a API e o serviço de faturamento gravam no mesmo Postgres; cada módulo
  tem o próprio `__EFMigrationsHistory`. **Conte, não chute**:
  `git ls-files | grep -E "/Migrations/[0-9]{14}_[^/]*\.cs$" | grep -v Designer`
- **`ITenantService` pode existir em mais de um lugar** — leia os consumidores antes de consolidar.
- **Migrations manuais** sem `.Designer.cs` precisam de `[Migration]` + `[DbContext]` inline.
- **Foco ativo:** [preencha: módulos em evolução agora, ex. Pedidos, Faturas, Pagamentos]
- **Integrações externas** (gateway de pagamento, emissor de nota fiscal): [preencha: o que cada
  uma aceita primeiro, o que fazer na recusa — regra 29 do `CLAUDE.md`]
