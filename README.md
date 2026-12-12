# exportar-conversa-sites

Configuração dos sites reconhecidos pela extensão **Exportar Conversa** (ChatGPT, Claude, Gemini, Perplexity, DeepSeek, Le Chat…).

Quando um site muda a estrutura da página, corrige-se aqui o `sites.json` e a extensão instalada passa a usar a correção **sem uma versão nova na Chrome Web Store**.

## Só dados, nunca código

O `sites.json` contém apenas **seletores CSS, expressões regulares e parâmetros**. Toda a lógica que os interpreta está dentro da extensão (`regras.js`), como exige a Chrome Web Store (nada de código remoto). Um comportamento que não caiba nos tipos de regra abaixo obriga a uma versão nova da extensão.

O ficheiro não contém nem recebe dados dos utilizadores: a extensão apenas o descarrega.

## Formato (versão 1)

```json
{
  "formato": 1,
  "versao": "2026-12-08.1",
  "extensaoMinima": "3.4",
  "avisos": ["^o chatgpt pode cometer erros", "..."],
  "sites": [ { "id": "deepseek", "nome": "DeepSeek", "host": "^chat\\.deepseek\\.com$", "...": "..." } ]
}
```

| Campo | Obrigatório | Significado |
|---|---|---|
| `id` | sim | Identificador do site (`a-z`, `0-9`, `-`) |
| `nome` | sim | Rótulo das respostas no documento |
| `host` | sim | Expressão regular do domínio |
| `mensagens` | sim | Seletor das mensagens (perguntas e respostas) |
| `pergunta` | sim | A mensagem é uma pergunta se ela ou um antecessor corresponder a este seletor |
| `exigir` | | Só usa este site se este seletor existir na página |
| `remover` | | Elementos a ignorar neste site |
| `manter` | | Conteúdo que parece interface mas deve ficar (marcado com `aria-hidden="true"` ou `role="button"`, ex.: referências a ficheiros no ChatGPT) |
| `chave` | | Identificador estável: `{"elemento": "pai", "atributo": "id"}` ou `{"subirAte": "seletor", "atributo": "…"}` |
| `dataHora` | | Data/hora ISO da pergunta: `{"subirAte": "…", "seletor": "time[datetime]", "atributo": "datetime"}` |
| `posicao` | | Listas virtuais: `{"tipo": "lugarNaLista", "lista": "…"}` ou `{"tipo": "chaveComSinal", "subirAte": "…", "atributo": "…"}` |
| `bloco` | | `{"tipo": "metadeDoLugar"}` — número da pergunta a partir da posição |
| `perguntaDe` | | Pergunta oculta na resposta: `{"seletores": ["…"], "retirarPrefixo": "expressão"}` |
| `verificado`, `nota` | | Data da última verificação e observações |

O esquema completo está em `sites.schema.json`. Uma regra inválida é ignorada pela extensão sem afetar as outras; um `formato` desconhecido faz a extensão usar a cópia que traz no pacote.

## Canais

| Ficheiro | Canal | Quem o usa |
|---|---|---|
| `sites.json` | estável | Todas as instalações da extensão |
| `sites-teste.json` | teste | Só quem escolher "Teste" nas opções da extensão (secção "Sites reconhecidos") |

A extensão verifica a configuração ao arrancar, de 6 em 6 horas e sempre que uma exportação corre mal (nesse caso, se houver uma versão nova, tenta outra vez com ela). Usa a cópia que traz no pacote quando não há rede, quando o ficheiro é inválido, de outro `formato`, exige uma versão mais recente da extensão (`extensaoMinima`) ou é mais antigo do que a cópia do pacote. Um ficheiro inválido não substitui a última configuração válida já recebida.

## Assinatura digital

A extensão só aceita um ficheiro remoto se, ao lado dele, houver um `<ficheiro>.sig` com uma assinatura válida
(ECDSA P-256 / SHA-256 dos bytes exatos do ficheiro):

```json
{"algoritmo": "ECDSA-P256-SHA256", "assinatura": "<base64 de r||s, 64 bytes>"}
```

- A **chave pública** está dentro da extensão (`background.js`, `CHAVES_PUBLICAS_CONFIG`) e aqui em `chave-publica.json`.
- A **chave privada nunca entra em repositório nenhum** (nem neste, nem no do projeto, nem na pasta da extensão):
  fica só no computador do autor (com cópia de segurança) e como segredo do GitHub Actions.
- Assinatura que não confere, ficheiro sem `.sig` ou assinado com outra chave → a extensão rejeita-o e continua
  com a última configuração válida (volta a tentar daqui a 15 minutos, caso o `.json` e o `.sig` ainda não estejam
  os dois atualizados na cache do GitHub).
- Como a assinatura é dos bytes exatos, qualquer alteração ao ficheiro (mesmo um espaço) obriga a assinar de novo.
  O `.gitattributes` impede o Git de mudar os fins de linha destes ficheiros.

Ferramentas (pasta `ferramentas`):

| Ferramenta | Para quê |
|---|---|
| `gerar-chaves.html` | Gerar o par de chaves (uma vez). Corre só no navegador; descarrega a chave privada (`.pem`) e a pública (`chave-publica.json`) |
| `assinar.py` | Assinar `sites.json` e `sites-teste.json` — com `--chave ficheiro.pem` ou com a variável `CHAVE_PRIVADA` (GitHub Actions). Requer `pip install cryptography` |
| `assinar.html` | Assinar à mão no navegador, sem Python |
| `validar.py` | Validar a estrutura e confirmar as assinaturas (`--exigir-assinatura` na publicação) |

Para trocar de chave: gerar um par novo, publicar uma versão da extensão com as duas chaves públicas na lista,
passar a assinar com a nova e, numa versão seguinte, retirar a antiga.

## Publicação automática (GitHub Actions)

O fluxo `.github/workflows/validar-e-assinar.yml` corre a cada alteração na branch `main`:

1. **Valida** os dois ficheiros: esquema, expressões regulares, sintaxe dos seletores CSS, ids repetidos e,
   se o ficheiro mudou, que a `versao` aumentou.
2. **Assina** só os ficheiros cuja assinatura deixou de conferir, com a chave privada do segredo `CHAVE_PRIVADA`
   (e confirma antes que ela corresponde ao `chave-publica.json`).
3. **Confirma** as assinaturas e **publica** os `.sig` num commit do `github-actions[bot]`.

Se a validação falhar, nada é assinado: o ficheiro fica no repositório, mas a extensão rejeita-o (a assinatura
antiga já não confere) e continua com a última configuração válida. Corrige-se e volta-se a enviar.
Os pedidos de alteração (pull requests) só são validados. O resultado de cada execução está no separador **Actions**.

## Reportar problemas

Na extensão, depois de uma exportação, a ligação **"Reportar problema…"** (também nas opções, secção "Sites
reconhecidos") abre um relatório da última exportação: site, versões, contagens de mensagens, quantos elementos cada
seletor encontrou e nomes de atributos e de elementos da página. **Nunca o texto da conversa, o título ou o endereço
completo.** O utilizador vê o texto e decide se o envia; o botão abre aqui um pedido (issue) já preenchido.
Com esses nomes de atributos e de elementos costuma ser possível corrigir o site no `sites.json`.

## Alterar um site

1. Editar primeiro o `sites-teste.json`, aumentar a `versao` (`AAAA-MM-DD.N`) e enviar para a `main`; o GitHub Actions
   valida e assina. Experimentar com a extensão no canal "Teste" (opções → "Sites reconhecidos" → "Verificar agora").
2. Copiar a correção para o `sites.json` (com a mesma `versao` ou uma maior) e enviar; o GitHub Actions valida e assina.
3. Validar à mão, se quiser: `pip install jsonschema cryptography soupsieve` e `python ferramentas/validar.py`.
4. Se a estrutura do site mudou, juntar uma página de teste e correr os testes da extensão (repositório do projeto,
   `python testes/correr_testes.py`, que também correm no GitHub Actions desse repositório).
