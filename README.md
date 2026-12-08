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

## Alterar um site

1. Editar primeiro o `sites-teste.json`, aumentar a `versao` (`AAAA-MM-DD.N`) e experimentar com a extensão no canal "Teste"; depois copiar para o `sites.json`.
2. Validar: `pip install jsonschema` e `python ferramentas/validar.py`.
3. Correr os testes da extensão (repositório do projeto, `python testes/correr_testes.py`).

A validação e os testes automáticos no GitHub Actions, a assinatura digital do ficheiro e os canais "teste" e "estável" fazem parte da Fase 7 do plano de evolução.
