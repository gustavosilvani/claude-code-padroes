# 8. Segurança de configuração

> Parte de [PADROES-BACKEND.md](../PADROES-BACKEND.md).

## `appsettings.json` base nunca carrega segredo com valor

Nem "de dev". Chave conhecida no arquivo base vira a chave real de qualquer ambiente que suba sem a
env var: é assim que uma `ChaveAes` fica pública.

- Valor de conveniência só em `appsettings.Development.json` ou User Secrets.
- O base fica com `""`.
- Produção: env vars / secrets do orquestrador, padrão `JwtSettings__Secret`, `Certificados__ChaveAes`.

## Default público é recusado no startup

`SegredosPublicos` lista os valores já versionados; quem sobe com um deles fora de ambiente permissivo não
boota.

```csharp
// src/Shared/<Projeto>.Shared.Infrastructure/Seguranca/SegredosPublicos.cs
private static readonly HashSet<string> Valores =
    new(StringComparer.Ordinal)
    {
        "dev-admin-key-change-in-production",
        "dev-auditoria-key-change-in-production",
        "replace-with-a-real-secret",
        // + toda chave que já apareceu em commit
    };

public static bool EhConhecido(string? valor) =>
    !string.IsNullOrWhiteSpace(valor) && Valores.Contains(valor);

public static bool EhAceitavel(string? valor, string ambiente) =>
    AmbientesPermissivos.Contains(ambiente) || !EhConhecido(valor);
```

Validado com `.ValidateOnStart()` sobre cada chave sensível (`AdminIngestion:ApiKey`,
`Certificados:ChaveAes`...) em todos os hosts. Coberto por `SegredosPublicosTests`.

**Segredo novo com default público entra nessa lista**, não em mais um `if` solto.

## Comparação de segredo em tempo constante

Use `ComparacaoDeSegredo.SaoIguais` (envelope de `CryptographicOperations.FixedTimeEquals`), nunca
`string.Equals` nem `!=`.

## Segredo opaco: um gerador, um hash

Token de senha, de renovação, de ativação, chave de API e token de stream nascem de
`SegredoDeLink.Novo()`: 256 bits de CSPRNG em base64url sem preenchimento, 43 caracteres. O que vai para o
banco é `HashDeSegredo.Calcular` (SHA-256 em hexadecimal minúsculo): não escreva outra função de hash nem
outro gerador. A chave de API só acrescenta um prefixo identificável. Guardado por
`SegredoOpacoTemUmGeradorConformityTests`.

## Segundo fator: TOTP próprio, segredo cifrado, recusa única

Se você implementa o segundo fator em vez de usar um provedor, o TOTP do RFC 6238 se calcula com o
HMAC-SHA1 da BCL: seis dígitos, passo de 30 s, um passo de tolerância para cada lado e comparação em tempo
constante (`CryptographicOperations.FixedTimeEquals`). Sem pacote de TOTP; a prova são os vetores SHA-1 do
Apêndice B do RFC num teste.

- **Segredo**: 160 bits de `RandomNumberGenerator`, gravado só cifrado pelo Data Protection com propósito
  próprio. A cifra mora no host (ASP.NET Core), atrás de uma porta `IProtetorDoSegredoDoSegundoFator`,
  porque o módulo de identidade não referencia ASP.NET Core. Não é segredo opaco de link e não passa por
  `SegredoDeLink`. Sai em claro só na resposta que inicia o cadastro, que não vai a cache
  (`[ResponseCache(NoStore = true)]`); a propriedade se chama `SegredoCifrado`, e a trilha de auditoria a
  redige pelo nome.
- **Passo usado**: `SegundoFator.UltimoPasso` recusa o mesmo passo, ou um anterior, mesmo com o código
  certo, e é o token de concorrência: duas requisições com o mesmo código não passam juntas.
- **Código de recuperação**: dez, de `RandomNumberGenerator`, guardados como `HashDeSegredo`, de uso
  único; gerar novos apaga os anteriores. A entidade fica fora da trilha de auditoria.
- **Código no comando**: a propriedade leva `[property: JsonIgnore]`, para o código ainda na janela não ir
  à linha de comando da trilha.
- **Recusa**: código errado, fora da janela, repetido ou sem fator têm o mesmo desfecho e a mesma mensagem;
  a recusa não diz se o código estava perto nem se o fator existe.
- **Desafio da entrada**: quem precisa do fator recebe, no lugar da sessão, um desafio `mfa_pendente`, um
  JWT de 5 minutos com `aud` próprio, que nenhum validador de sessão aceita e que só o comando de
  "entrar com segundo fator" lê. Vale uma vez: `SegundoFator.UltimoDesafioAceito` (outro token de
  concorrência) recusa o desafio emitido até o último aceito. Desafio inválido recebe a recusa do código
  errado.
- **Quem pede o fator**: um lugar só, chamado pelos três caminhos de entrada (senha, aplicativo e
  provedor). Quem não tem o fator e não é obrigado recebe a decisão `Livre` e o token de antes; a data de
  corte da obrigação vem vazia no `appsettings.json` base.
- **Redefinição em duas chaves**: o pedido anônimo responde igual para todo e-mail e manda o link pelo job,
  como o "esqueci a senha" (token cifrado na fila, recusa do canal só no log); o link guarda só o hash,
  vale uma vez por uma hora, e o `xmin` decide dois usos ao mesmo tempo. A aprovação é uma ação
  administrativa que decide quem aprova pela pessoa e relê o papel do aprovador no cadastro; remove o fator
  e os códigos, sobe a versão de sessão e avisa a pessoa (sem o motivo) e os administradores da conta.

## XML de fora: só pelo `CarregadorXmlSeguro`

Texto XML que vem de fora (upload de arquivo, resposta de provedor, documento gravado) vira árvore só
pelo `CarregadorXmlSeguro`: `DtdProcessing.Prohibit`, `XmlResolver = null` e
`MaxCharactersFromEntities = 0`.

- **Porquê.** `XmlDocument.LoadXml` e `XDocument.Parse` processam DTD. `XmlResolver = null` fecha só a
  entidade **externa**; o DTD interno continua ligado e um XML de ~1 KB com entidades aninhadas (billion
  laughs) expande em memória e derruba o processo. Proibido o DTD, o `<!DOCTYPE>` lança `XmlException`
  antes de qualquer expansão. Documento legítimo de nota fiscal não traz DTD, então a proibição não o
  rejeita.
- **Use** `CarregarXDocument` ou `CarregarXmlDocument`; o chamador decide o que fazer com a
  `XmlException`. Não chame `XDocument.Parse`/`Load`, `XElement.Parse` nem `XmlDocument.LoadXml`/`Load`
  (texto, caminho, fluxo) em código de produção.
- **Guarda.** `XmlSoPeloCarregadorSeguroConformityTests` lê o IL dos assemblies de produção e reprova essas
  chamadas (a sobrecarga que recebe um `XmlReader` fica fora: quem cria o leitor escolhe as opções, e o
  `XmlReader.Create` já proíbe DTD). Código novo com leitor próprio repete as três opções acima.
- **Teste com XML malicioso.** Quem lê XML de fora prova a recusa com um documento hostil, não com o feliz:
  o teste carrega um "billion laughs" e uma entidade pequena e confere `XmlException` nos dois métodos,
  além de que o XML legítimo carrega igual.

Se houver uma cópia do carregador em outro serviço, declare-a como dívida com teste próprio e não duplique
para um terceiro lugar; o guardrail de IL precisa varrer todos os projetos.

## Identidade da sessão: só por `IdentidadeDaSessao`

Claim de id (usuário, empresa, filial, conta, id de sessão) é Guid diferente de `Guid.Empty`, ou é
ausente: vazia, `Guid.Empty` ou texto fora do formato viram `null`, sem exceção. O id do usuário é lido por
`IdentidadeDaSessao`: `User.UsuarioId()` lê o identificador de nome e, só na falta dele, o `sub`;
`User.GuidDaClaim(chave)` converte as demais.

- Sem pessoa (anônimo, token de serviço com `sub` de nome) o resultado é `null`; o controller que exige
  pessoa lança `UnauthorizedAccessException` (401), nunca `Guid.Parse`.
- **Guarda.** `IdentidadeDaSessaoSoPeloModuloConformityTests` reprova `ClaimTypes.NameIdentifier` e
  `FindFirst("sub")` em produção fora do leitor, com exceção motivada por entrada.

## Certificados e segredos de terceiros

Senha de certificado e credencial de integração gravadas pela empresa são criptografadas em repouso no
banco.

## Antes de qualquer release

Confira os `appsettings*.json` novos no diff por chave suspeita: `Secret`, `ApiKey`, `Password`,
`ChaveAes`.

`AppsettingsBaseSemSegredoConformityTests` varre os `appsettings.json` base de todos os hosts e reprova
valor de segredo preenchido; valor de conveniência mora em `appsettings.Development.json`.
