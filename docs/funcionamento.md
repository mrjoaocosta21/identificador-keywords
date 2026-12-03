# Como funciona o Identificador Automático de Palavras-Chave

[Voltar ao README](../README.md)

O sistema recebe textos em português ou inglês e produz dois rankings por **frequência absoluta**. O primeiro conta grupos de palavras com o mesmo radical. O segundo conta grupos de expressões formadas por duas palavras vizinhas. Com vários arquivos, é possível consultar cada documento e o consolidado da coleção.

O trabalho aplica técnicas clássicas de Processamento de Linguagem Natural (PLN). A tokenização, os filtros, o algoritmo Snowball e a ordenação seguem regras definidas no código. A mesma entrada, com as mesmas opções e dependências, produz o mesmo resultado. A frequência serve como um critério inicial de relevância, pois indica quão recorrente é um termo no texto. [Manning, Raghavan e Schütze, *Introduction to Information Retrieval*, seção 6.2](https://nlp.stanford.edu/IR-book/pdf/irbookprint.pdf#page=142)

Um antecedente histórico é o trabalho de H. P. Luhn, que investigou o uso de frequência e distribuição de palavras na criação automática de resumos. [Luhn, *The Automatic Creation of Literature Abstracts*, 1958](https://doi.org/10.1147/rd.22.0159)

## 1. Arquitetura e fluxo de dados

```mermaid
flowchart TD
    A["Texto colado ou arquivos TXT"] --> B["Interface Streamlit"]
    B --> C["Document e validação da coleção"]
    I["Textos de referência da avaliação"] --> C
    C --> D["TextPreprocessor"]
    D --> E["Ocorrências de palavras e pares por documento"]
    E --> F["AnalysisService"]
    F --> G["AnalysisReport com rankings individuais e consolidado"]
    G --> H["Tabela, gráfico, etapas e CSV"]
    G --> J["Medição de acertos no top 5"]
```

| Componente | Responsabilidade |
| --- | --- |
| [`app.py`](../app.py) | Receber a entrada, guardar o último resultado da sessão e exibir rankings, controles e mensagens. |
| [`inputs.py`](../palavras_chave/inputs.py) | Decodificar os arquivos, validar a entrada e interpretar a lista de termos excluídos. |
| [`processing.py`](../palavras_chave/processing.py) | Normalizar, tokenizar, filtrar, aplicar stemming e formar pares de palavras. |
| [`analysis.py`](../palavras_chave/analysis.py) | Contar variantes, somar as contribuições dos documentos e ordenar os grupos. |
| [`models.py`](../palavras_chave/models.py) | Representar documentos, rastros de processamento, grupos e relatórios. |
| [`export.py`](../palavras_chave/export.py) | Converter o ranking escolhido em linhas e bytes de CSV. |
| [`avaliacao/`](../avaliacao/) | Reutilizar o serviço de análise para comparar o top 5 com referências anotadas. |

`AnalysisService.analyze()` coordena a validação, chama o pré-processador uma vez por documento e monta o relatório. A interface e a avaliação chamam o mesmo núcleo.

O navegador apresenta os controles e o processo Python do Streamlit executa a análise. Os documentos e resultados são mantidos em memória. Em uma instalação remota, o arquivo enviado é processado no servidor que hospeda o aplicativo. [Arquitetura cliente-servidor do Streamlit](https://docs.streamlit.io/develop/concepts/architecture/architecture)

## 2. Entradas e validação

Ao clicar em **Analisar conteúdo**, a interface reúne o texto ou lê os arquivos e cria um objeto `Document(name, text)` para cada entrada. O campo N define a quantidade máxima de resultados em cada ranking. O valor inicial na tela é 10.

- **Idioma do texto** define a lista de stopwords e as regras de stemming usadas em todos os documentos da análise. O valor inicial é **Português**.
- **Texto colado** deve ter pelo menos um caractere além de espaços em branco.
- **Upload** aceita arquivos `.txt` em UTF-8, com ou sem BOM. São permitidos até 20 documentos e até 1.000.000 bytes por arquivo.
- **Coleção** pode ter até 2.000.000 de caracteres no total. Caracteres de controle são rejeitados, com exceção de tabulação, quebra de linha e retorno de carro.
- **Exclusões** são palavras separadas por vírgula, como `estudo, resultado`. O campo aceita uma palavra por item, desconsidera itens vazios e deduplica as formas em minúsculas.

Arquivos vazios e falhas de decodificação geram mensagens de validação. Uma entrada válida composta só de pontuação ou stopwords produz um ranking vazio. Esses casos são exibidos de forma distinta na interface.

## 3. Pré-processamento de palavras e expressões

### Minúsculas, Unicode e tokenização

O pré-processador converte o texto para minúsculas e aplica normalização Unicode NFC. Essa normalização ajuda a tratar de modo consistente caracteres acentuados que podem ter diferentes representações Unicode. Cada sequência de letras vira uma palavra e mantém suas posições no texto. Pontuação, números e símbolos separam as sequências. Por exemplo, `dados,textos` produz os tokens `dados` e `textos`, e `5G` produz o token `g` antes dos filtros.

Em inglês, um apóstrofo entre letras faz parte do token. Assim, `don't` e `don’t` são tratados como uma palavra e usam a mesma forma na comparação com a lista de stopwords. Os possessivos podem ser agrupados pelo Snowball. Por exemplo, `network’s` e `networks` recebem a chave `network`.

### Stopwords, acentos e exclusões

O filtro usa a lista local do idioma escolhido, com palavras como `a` e `para` em português ou `the` e `and` em inglês. Tanto os tokens quanto as palavras da lista são comparados em uma forma sem acentos. Alterar as stopwords muda quais candidatos chegam ao ranking. [Definição de stopwords na recuperação de informação](https://nlp.stanford.edu/IR-book/pdf/02voc.pdf#page=9) · [Origem das listas usadas pelo projeto](../palavras_chave/data/README.md)

As exclusões da sessão também são comparadas pela forma sem acentos e pelo radical. Por exemplo, ao excluir `rede`, a aplicação filtra também `redes`, pois ambas produzem `red`. O filtro afeta a contagem de palavras e a formação de expressões.

### Stemming com Snowball

O código repassa a palavra em minúsculas, **com os acentos preservados**, ao `SnowballStemmer("portuguese")` ou ao `SnowballStemmer("english")`. Em seguida, o radical retornado é normalizado sem acentos e usado como chave de agrupamento. A grafia de cada variante permanece disponível para exibição. Em português, `informações` pode aparecer com acento no resultado e recebe a chave `inform`. Em inglês, `connected` e `connecting` pertencem ao grupo `connect`. [Snowball para português](https://snowballstem.org/algorithms/portuguese/stemmer.html) · [Snowball para inglês](https://snowballstem.org/algorithms/english/stemmer.html) · [Implementação no NLTK](https://www.nltk.org/_modules/nltk/stem/snowball.html)

### Expressões de duas palavras

Uma expressão é formada quando **duas palavras vizinhas no texto** passam pela filtragem e entre elas há apenas espaços, tabulação ou uma quebra simples de linha. Pontuação, números, quebras de parágrafo e palavras filtradas interrompem a formação do par. Cada documento começa sua própria sequência de pares.

| Trecho | Resultado da regra de vizinhança |
| --- | --- |
| `inteligência artificial` | Forma um par. |
| `inteligência. Artificial` | O ponto interrompe o par. |
| `redes de confiança` | A remoção de `de` mantém `redes` e `confiança` no ranking de palavras. A posição original de `de` interrompe o par entre elas. |
| `rede segura protege` | Pode formar `rede segura` e `segura protege`. Pares vizinhos podem compartilhar uma palavra. |

No agrupamento, a ordem dos radicais é preservada. Assim, `rede segura` e `redes seguras` pertencem à mesma chave `red segur`.

## 4. Como o ranking é calculado

Para cada documento, o serviço conta quantas vezes aparece cada variante de um grupo. A frequência do grupo no documento é a soma das contagens de suas variantes. A frequência consolidada é a soma dessas contribuições em todos os documentos.

$$
F_d(g) = \sum_{v \in V_d(g)} c_d(v)
\qquad
F(g) = \sum_d F_d(g)
$$

`g` é o grupo de radicais, `d` é o documento, `V_d(g)` reúne as variantes daquele grupo no documento e `c_d(v)` é a contagem da variante `v`.

1. O termo representativo é a variante mais frequente do grupo. Em caso de empate, o código escolhe a primeira pela ordenação de texto do Python.
2. Os grupos são ordenados por frequência decrescente. Empates são resolvidos pela mesma ordenação aplicada ao termo representativo.
3. O serviço aplica N depois da contagem completa. Assim, um grupo que ficou fora do top N de um arquivo ainda pode contribuir para o consolidado.

Em [`models.py`](../palavras_chave/models.py), `AnalysisReport.overall` guarda o ranking consolidado de palavras, `overall_expressions` guarda o de expressões e `documents` reúne os resultados individuais em ordem de entrada. Cada item `Keyword` guarda o representante, a chave de radical, a frequência e as variantes. `variant_counts` associa cada variante à sua contagem. No consolidado, `document_counts` registra as contribuições positivas pela posição do documento, começando em zero. A interface exibe zero para arquivos em que o grupo está ausente.

## 5. Exemplo completo com dois arquivos

| Arquivo | Conteúdo |
| --- | --- |
| `redes.txt` | A rede segura protege dados. Redes seguras protegem informações. |
| `trafego.txt` | Redes seguras analisam tráfego. Redes de confiança. |

No primeiro arquivo, a filtragem remove `a` e mantém 8 das 9 palavras. No segundo, remove `de` e mantém 6 das 7 palavras. O grupo `red` recebe duas ocorrências de cada documento. O par `red segur` recebe duas ocorrências do primeiro e uma do segundo.

| Ranking | Representante no consolidado | Chave | Variantes e contagens | Contribuição dos arquivos | Total |
| --- | --- | --- | --- | --- | ---: |
| Palavras-chave | redes | `red` | rede × 1, redes × 3 | 2 + 2 | 4 |
| Expressões | redes seguras | `red segur` | rede segura × 1, redes seguras × 2 | 2 + 1 | 3 |

No ranking individual de `redes.txt`, `rede` e `redes` empatam com uma ocorrência cada. O representante é `rede`. No consolidado, `redes` assume esse papel com três ocorrências. Se `rede` for excluída em **Opções da análise**, os grupos `red` e `red segur` saem dos rankings.

### Reproduzir pelo núcleo Python

Execute na raiz do repositório, com as dependências instaladas.

```python
from palavras_chave import AnalysisService, Document

documentos = [
    Document("redes.txt", "A rede segura protege dados. Redes seguras protegem informações."),
    Document("trafego.txt", "Redes seguras analisam tráfego. Redes de confiança."),
]

relatorio = AnalysisService().analyze(documentos, top_n=5)

for ranking in (relatorio.overall, relatorio.overall_expressions):
    primeiro = ranking.keywords[0]
    print(primeiro.term, primeiro.frequency)
```

```text
redes 4
redes seguras 3
```

O mesmo núcleo pode ser usado com exclusões fornecendo `TextPreprocessor(excluded_terms=("rede",))` ao construtor de `AnalysisService`.

Para analisar em inglês pelo núcleo, forneça `TextPreprocessor(language="english")` ao construtor de `AnalysisService`. Na interface, selecione **Inglês** e teste `The connected networks and the connecting network.`. O ranking de expressões apresenta `connected networks` com frequência 2, agrupando as duas variantes em `connect network`.

## 6. Como ler a interface e o CSV

**Resultados da análise** identifica o idioma e as exclusões usados no relatório. Ao editar a entrada, trocar a origem, mudar o idioma, alterar N ou revisar as exclusões, o relatório anterior continua disponível e a tela informa que há alterações pendentes. Uma análise válida atualiza o relatório. Se a validação falhar, a tela mostra o erro e preserva o último resultado. **Limpar análise** descarta o conteúdo, as exclusões e o relatório da sessão.

| Elemento | O que mostra |
| --- | --- |
| **Palavras identificadas** ou **Pares identificados** | A quantidade de ocorrências antes da filtragem. No modo expressões, já se aplicam as regras de vizinhança. |
| **Após filtragem** | A quantidade de ocorrências aptas a participar da contagem. |
| **Radicais distintos** ou **Grupos de expressões** | A quantidade total de grupos, antes de limitar a tabela a N. |
| **Ver radicais e variantes** | A chave do grupo e a contagem de cada variante da página atual. |
| **Ver contribuição por arquivo** | A contagem por documento para o grupo escolhido, na visualização consolidada de arquivos. |
| **Entenda o processamento** | As etapas de um documento, com prévias de até 4.000 caracteres ou 200 termos. |

A tabela exibe até 25 posições por página e o gráfico mostra até 15 grupos. A análise considera todo o texto de entrada.

**Baixar ranking em CSV** exporta todas as posições do ranking selecionado, até N. O arquivo usa UTF-8 com BOM e o separador `;` para facilitar a abertura em planilhas. Este é o início do CSV de expressões do exemplo.

```csv
Posição;Termo;Radical;Frequência do grupo;Variantes
1;redes seguras;red segur;3;rede segura, redes seguras
```

As contagens de cada variante e de cada arquivo são consultadas na interface. O CSV traz as grafias das variantes e a frequência total do grupo.

## 7. Como a avaliação funciona

O comando `python -m avaliacao` analisa os cinco textos em português da [base didática](../avaliacao/casos.json). Cada texto tem uma lista de palavras e outra de expressões de referência, anotadas para a avaliação. O comando passa as referências pelo mesmo pré-processador e verifica se suas chaves aparecem entre os cinco primeiros grupos de cada ranking.

Para cada texto, a **precisão no top 5** é o número de acertos dividido por cinco. A precisão agregada usa a soma dos acertos dividida por 25 posições em cada ranking. Posições vazias também entram no denominador quando houver menos de cinco resultados.

| Ranking | Acertos no top 5 | Precisão na amostra |
| --- | ---: | ---: |
| Palavras-chave | 12 de 25 | 48% |
| Expressões | 16 de 25 | 64% |

Os dois resultados usam referências próprias. Os percentuais descrevem o desempenho nos cinco textos da base, e uma avaliação com outros documentos pode produzir valores diferentes.

## 8. Limitações e verificação

- **Frequência e assunto.** Termos genéricos podem liderar se forem repetidos. Arquivos longos podem contribuir com mais ocorrências para o consolidado. O painel de contribuições ajuda a identificar essa concentração.
- **Agrupamento.** O stemming pode unir formas de sentidos distintos ou manter separadas algumas flexões relacionadas. O radical é uma chave de contagem e pode parecer uma palavra incompleta.
- **Expressões.** O ranking cobre pares. Construções como `processamento de linguagem natural` podem aparecer parcialmente, conforme as regras de adjacência e remoção de stopwords.
- **Entrada.** O modo de upload trabalha com texto simples em UTF-8. Para analisar o conteúdo de um PDF ou DOCX, extraia o texto e cole na interface ou salve em `.txt`.

Os [testes automatizados](../tests/) verificam validação, empates, consolidação, limites dos pares, exclusões, CSV e fluxos do Streamlit. Os passos de execução e desenvolvimento estão no [README](../README.md#validação-e-desenvolvimento).

Como teste de ponta a ponta, envie os dois textos do exemplo, selecione N igual a 5 e confira se `redes` tem frequência 4 no consolidado. Alterne para **Expressões**, abra **Ver contribuição por arquivo** e confira se `redes seguras` apresenta as contagens 2 e 1. Por fim, baixe o CSV e verifique o total 3 na primeira linha.
