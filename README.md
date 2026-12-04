# Identificador Automático de Palavras-Chave

Projeto da disciplina de Inteligência Artificial do bacharelado em Engenharia da Computação. A aplicação analisa textos em **português ou inglês** e gera rankings de **palavras-chave** e **expressões de duas palavras** por frequência absoluta.

O projeto usa Python, Streamlit e PLN baseado em regras, com o algoritmo Snowball do NLTK para agrupar variantes como `rede` e `redes`. Após instalar as dependências, a análise funciona localmente sem acesso à internet.

[Guia de funcionamento do projeto](docs/funcionamento.md)

## Executar

Use **Python 3.11 ou superior**. Na pasta do projeto, execute os comandos abaixo no Linux ou macOS.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

No Windows, execute no PowerShell.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Abra [http://127.0.0.1:8501](http://127.0.0.1:8501). Para experimentar, escolha o **Idioma do texto**, cole um texto ou envie um dos arquivos da pasta [`exemplos/`](exemplos/) e clique em **Analisar conteúdo**. Quando a análise terminar, clique em **Ver resultados** para ir ao ranking. Use `Ctrl+C` no terminal para encerrar.

As versões de execução estão fixadas em [requirements.txt](requirements.txt) e são as mesmas da seção `[project]` do [pyproject.toml](pyproject.toml), usada no build da Vercel.

## Usar a aplicação

1. Em **Adicione o conteúdo**, escolha **Colar texto** ou **Enviar arquivos .txt**. Selecione **Português** ou **Inglês** em **Idioma do texto**. O idioma escolhido vale para todos os arquivos.
2. Para personalizar a análise, abra **Opções da análise**. Você pode alterar o número de resultados ou ignorar termos separados por vírgula, como `estudo, resultado` ou `study, result`.
3. Clique em **Analisar conteúdo** e use **Ver resultados** para chegar à seção **Resultados da análise**.
4. Selecione **Palavras-chave** ou **Expressões**. Ao enviar vários arquivos, use **Resultado para visualizar** para alternar entre **Todos os documentos** e um arquivo individual.
5. Use **Baixar ranking em CSV** para exportar o ranking selecionado. Abaixo da tabela e do botão de exportação, o **Resumo do processamento** mostra as contagens. Os detalhes incluem variantes, contribuição por arquivo quando disponível, gráfico de frequências e etapas do processamento.

Ao editar o conteúdo, o idioma, N ou as exclusões, clique em **Analisar conteúdo** para atualizar o resultado. **Limpar análise** remove a entrada, as exclusões e o relatório da sessão.

O modo escuro é o tema inicial. Para escolher manualmente, abra o menu **⋮** no canto superior direito e selecione **Dark** ou **Light**. A barra usa o modo `viewer` do Streamlit, que oculta o botão **Deploy** e as opções de desenvolvimento. [Configuração do Streamlit](https://docs.streamlit.io/develop/api-reference/configuration/config.toml#client)

## Interface, temas e acessibilidade

O cabeçalho usa um único `h1`, escala tipográfica responsiva e um detalhe bicolor para destacar a finalidade da aplicação sem competir com o formulário. Cards, controles, tabelas e estados de feedback compartilham os mesmos tokens visuais nos modos claro e escuro.

| Papel | Tema claro | Tema escuro |
| --- | --- | --- |
| Fundo da página | `#F2F4F7` | `#121A24` |
| Superfície dos cards | `#FFFFFF` | `#1E2A38` |
| Cor primária | `#155E75` | `#63CFC2` |
| Complementar decorativa | `#9A3F24` | `#F0A3AD` |
| Texto principal | `#172B3A` | `#E2E8F0` |
| Fundo de sucesso | `#CFEFD8` | `#1C4B2D` |
| Texto de sucesso | `#074C22` | `#D1FADE` |

A complementar terracota/coral aparece somente em detalhes do cabeçalho e como segunda cor categórica dos gráficos. Ela não é usada em botões, links ou validação, pois esses tons se aproximam visualmente do estado de erro. O aviso **Análise concluída** combina ícone, texto, borda e cor, evitando depender exclusivamente do verde.

A interface mantém foco visível, rótulos associados aos campos, alvos interativos com pelo menos 44 px e contraste mínimo de `4,5:1` para os pares de texto verificados. Placeholders funcionam como exemplos; instruções importantes permanecem visíveis abaixo dos campos.

| Limite | Valor |
| --- | --- |
| Formato dos arquivos | `.txt` em UTF-8, com ou sem BOM |
| Documentos por análise | Até 20 |
| Tamanho de cada arquivo | Até 1.000.000 bytes |
| Texto colado ou soma dos documentos | Até 2.000.000 de caracteres |
| Resultados por ranking | N inteiro positivo, com padrão de 10 |

## Publicar na Vercel

1. Faça commit das alterações que quer publicar e envie a branch ao GitHub.
2. Em [New Project na Vercel](https://vercel.com/new), importe o repositório e mantenha a raiz do projeto e os comandos de build padrão.
3. Confirme que o **Fluid Compute** está ativo nas configurações, pois o Streamlit usa WebSocket. O pacote do Streamlit usa **Large Functions**, que a Vercel ativa em projetos novos. Se estiver reutilizando um projeto e o recurso estiver desativado, adicione `VERCEL_SUPPORT_LARGE_FUNCTIONS` com valor `1` em **Environment Variables**. No painel da Vercel, clique em **Deploy**. [Large Functions na Vercel](https://vercel.com/changelog/vercel-functions-can-now-be-up-to-5-gb-in-package-size)
4. No endereço gerado, teste um texto colado, o upload de um `.txt` e **Baixar ranking em CSV**.

O [`pyproject.toml`](pyproject.toml) indica à Vercel a entrada `asgi:app` e o [`.python-version`](.python-version) define Python 3.13 para o build. O [`vercel.json`](vercel.json) define explicitamente os estilos, a localização, o tema, as listas de stopwords e os exemplos incluídos no pacote; mantenha essa lista sincronizada conforme a seção **Manutenção dos exemplos**. [Runtime Python](https://vercel.com/docs/functions/runtimes/python) · [WebSockets na Vercel](https://vercel.com/docs/functions/websockets)

Para testar essa mesma entrada localmente, execute na raiz do repositório, com as dependências instaladas.

```sh
python -m uvicorn asgi:app --host 127.0.0.1 --port 8501
```

Na Vercel, uma reconexão pode chegar a outra instância e reiniciar a análise, que fica em memória. Se o app estiver rodando em várias instâncias, uploads e downloads também podem falhar quando a requisição chega a uma instância diferente da que mantém a sessão. [Sessões e reconexões na Vercel](https://vercel.com/docs/functions/websockets#manage-persistent-state) · [Sessões e uploads no Streamlit](https://docs.streamlit.io/develop/concepts/architecture/architecture#websockets-and-session-management)

## Organização do código

| Arquivo ou diretório | Responsabilidade |
| --- | --- |
| [app.py](app.py) | Entrada, organização dos componentes e exibição dos resultados no Streamlit |
| [asgi.py](asgi.py) | Entrada ASGI do Streamlit para a Vercel |
| [.streamlit/config.toml](.streamlit/config.toml) | Temas, barra do aplicativo, endereço local e limites do servidor Streamlit |
| [interface/](interface/) | CSS responsivo, localização dos controles e referências visuais da interface |
| [palavras_chave/](palavras_chave/) | Validação, pré-processamento, contagem, modelos de dados e exportação |
| [avaliacao/](avaliacao/) | Textos anotados e cálculo de precisão no top 5 |
| [exemplos/](exemplos/) | Arquivos de exemplo para experimentar a aplicação |
| [tests/](tests/) | Testes do processamento, da interface, da exportação e da avaliação |

Para editar a interface, comece em `render_input()` para o formulário, `render_results()` e `render_ranking()` para a área de resultados, e `main()` para o título e a organização da página. Em `.streamlit/config.toml`, a seção `[theme]` define a fonte e as seções `[theme.dark]` e `[theme.light]` definem as paletas, incluindo cores semânticas e categóricas. As superfícies, a hierarquia do cabeçalho, os estados de foco e os ajustes responsivos ficam em [interface/styles.css](interface/styles.css). O arquivo [interface/design.md](interface/design.md) reúne as dicas visuais usadas como referência.

### Manutenção dos exemplos

A pasta [`exemplos/`](exemplos/) contém textos em português e inglês para testes manuais. A constante `EXAMPLE_FILES` em [app.py](app.py) define quais arquivos o botão **Usar texto de exemplo** carrega. Ao renomear ou substituir esses arquivos, atualize também `EXAMPLE_FILES`, a propriedade `includeFiles` de [vercel.json](vercel.json) e os testes da interface para manter os ambientes local e publicado consistentes.

## Validação e desenvolvimento

Com o ambiente virtual ativado, instale as dependências de desenvolvimento e execute as verificações.

```sh
python -m pip install -r requirements-dev.txt
python -m pytest
python -m ruff check .
python -m ruff format --check .
```

Para reproduzir a avaliação de palavras e expressões nos cinco textos de referência em português, execute o comando abaixo.

```sh
python -m avaliacao
```

O [guia de funcionamento](docs/funcionamento.md) detalha as regras de contagem, a arquitetura, o formato do CSV, a avaliação e as referências teóricas.
