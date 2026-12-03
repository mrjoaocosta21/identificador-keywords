# Listas de stopwords

| Arquivo | Entradas | Fonte | Data da cópia |
| --- | ---: | --- | --- |
| `stopwords_pt.txt` | 203 | [Snowball para português](https://snowballstem.org/algorithms/portuguese/stop.txt) | 24/11/2026 |
| `stopwords_en.txt` | 174 | [Snowball para inglês](https://snowballstem.org/algorithms/english/stop.txt) | 03/12/2026 |

As cópias preservam as palavras e a ordem de origem. Foram retirados comentários,
linhas vazias e eventuais duplicatas. O aviso de licença acompanha os dados.
[Licença do Snowball](LICENSE-Snowball.txt)

A aplicação carrega a lista do idioma selecionado e aplica a mesma normalização
usada para comparar os tokens. Os arquivos acompanham o código para que a
análise funcione offline após a instalação das dependências.
