"""Interface local do identificador de palavras-chave.

Execute com: python -m streamlit run app.py
"""

import logging
from math import ceil
from pathlib import Path
from string import punctuation
from typing import NamedTuple

import streamlit as st
from streamlit.typing import UploadedFile

from palavras_chave import (
    AnalysisReport,
    AnalysisService,
    Document,
    InputError,
    Keyword,
    Ranking,
    TextPreprocessor,
)
from palavras_chave.export import ranking_csv
from palavras_chave.inputs import (
    MAX_DOCUMENTS,
    MAX_FILE_BYTES,
    MAX_TOTAL_CHARACTERS,
    decode_text_file,
    parse_excluded_terms,
)
from palavras_chave.models import EMPTY_RANKING, DocumentAnalysis

LOGGER = logging.getLogger(__name__)
BASE_DIR = Path(__file__).resolve().parent
UI_DIR = BASE_DIR / "interface"
DEFAULT_LANGUAGE = "portuguese"
LANGUAGE_LABELS = {"portuguese": "Português", "english": "Inglês"}
EXAMPLE_FILES = {"portuguese": "pln.txt", "english": "pln_en.txt"}
TEXT_MODE = "Colar texto"
FILE_MODE = "Enviar arquivos .txt"
WORD_RANKING = "Palavras-chave"
EXPRESSION_RANKING = "Expressões"
RANKING_PAGE_SIZE = 25
PREVIEW_CHARACTERS = 4_000
PREVIEW_TOKENS = 200
MARKDOWN_ESCAPES = str.maketrans({character: f"\\{character}" for character in punctuation})


class AnalysisInput(NamedTuple):
    mode: str
    top_n: int
    content: str | tuple[str, ...]
    exclusions: str = ""
    language: str = DEFAULT_LANGUAGE


def clear_input_error() -> None:
    st.session_state.pop("input_error", None)


def reset_workspace() -> None:
    """Limpa o conteúdo, as exclusões e os resultados da sessão."""
    clear_input_error()
    st.session_state.pop("report", None)
    st.session_state.pop("report_input", None)
    st.session_state["text_content"] = ""
    st.session_state["excluded_terms"] = ""
    st.session_state["upload_generation"] = st.session_state.get("upload_generation", 0) + 1


def load_example() -> None:
    """Carrega um texto curto para a primeira análise e para o seminário."""
    clear_input_error()
    st.session_state["input_mode"] = TEXT_MODE
    language = st.session_state.get("analysis_language", DEFAULT_LANGUAGE)
    st.session_state["text_content"] = (BASE_DIR / "exemplos" / EXAMPLE_FILES[language]).read_text(
        encoding="utf-8"
    )


def analyze_input(selection: AnalysisInput, text: str, uploads: list[UploadedFile]) -> None:
    clear_input_error()
    try:
        with st.spinner("Preparando os termos e calculando as frequências…"):
            if selection.mode == TEXT_MODE:
                if not text.strip():
                    raise InputError("Cole um texto ou use o exemplo antes de iniciar a análise.")
                documents = [Document(name="Texto colado", text=text)]
            else:
                if not uploads:
                    raise InputError("Selecione pelo menos um arquivo .txt para analisar.")
                if len(uploads) > MAX_DOCUMENTS:
                    raise InputError(f"Selecione no máximo {MAX_DOCUMENTS} documentos por análise.")
                documents = []
                for upload in uploads:
                    if upload.size > MAX_FILE_BYTES:
                        raise InputError(f"O arquivo {upload.name!r} ultrapassa o limite de 1 MB.")
                    documents.append(decode_text_file(upload.name, upload.getvalue()))
            excluded_terms = parse_excluded_terms(selection.exclusions, language=selection.language)
            preprocessor = TextPreprocessor(
                language=selection.language, excluded_terms=excluded_terms
            )
            report = AnalysisService(preprocessor).analyze(documents, top_n=selection.top_n)
            st.session_state["report"] = report
            st.session_state["report_input"] = selection
            st.session_state["result_scope"] = -1
            st.session_state["trace_document"] = 0
            reset_ranking_page()
    except InputError as error:
        st.session_state["input_error"] = str(error)
    except OSError:
        LOGGER.exception("Falha ao ler os recursos locais do processamento.")
        st.session_state["input_error"] = (
            "Não foi possível carregar os recursos da análise. "
            "Verifique se a pasta palavras_chave/data acompanha o projeto."
        )


def render_input() -> AnalysisInput:
    with st.container(key="analysis_input", border=True):
        st.header("Adicione o conteúdo")
        with st.container(horizontal=True, vertical_alignment="top", gap="small"):
            mode = st.radio(
                "Origem do conteúdo",
                [TEXT_MODE, FILE_MODE],
                horizontal=True,
                key="input_mode",
                on_change=clear_input_error,
                width="content",
            )
            language = st.selectbox(
                "Idioma do texto",
                list(LANGUAGE_LABELS),
                key="analysis_language",
                format_func=LANGUAGE_LABELS.__getitem__,
                help="A escolha vale para todos os documentos desta análise.",
                width=152,
                on_change=clear_input_error,
            )

        text = ""
        uploads: list[UploadedFile] = []
        if mode == TEXT_MODE:
            text = st.text_area(
                "Texto para analisar",
                key="text_content",
                persist_state="page",
                height=144,
                max_chars=MAX_TOTAL_CHARACTERS,
                placeholder=(
                    "Ex.: Artificial intelligence identifies patterns in text."
                    if language == "english"
                    else "Ex.: A inteligência artificial identifica padrões em textos."
                ),
                on_change=clear_input_error,
            )
            st.caption("O texto é processado somente nesta sessão e não é salvo em arquivo.")
            st.button("Usar texto de exemplo", type="tertiary", on_click=load_example)
        else:
            uploads = st.file_uploader(
                "Selecione os documentos",
                type=["txt"],
                accept_multiple_files=True,
                key=f"uploads_{st.session_state.get('upload_generation', 0)}",
                on_change=clear_input_error,
            )
            st.caption("Até 20 arquivos .txt em UTF-8, com 1 MB por arquivo.")

        actions = st.container(gap="small")
        with st.expander("Opções da análise"):
            top_n = st.number_input(
                "Resultados (N)",
                min_value=1,
                value=10,
                step=1,
                key="top_n",
                width=144,
                on_change=clear_input_error,
            )
            exclusions = st.text_input(
                "Termos para ignorar",
                key="excluded_terms",
                placeholder="study, result" if language == "english" else "estudo, resultado",
                on_change=clear_input_error,
            ).strip()
            st.caption(
                "Separe as palavras por vírgula. "
                "Variantes com o mesmo radical também serão ignoradas."
            )
        content = text if mode == TEXT_MODE else tuple(upload.file_id for upload in uploads)
        selection = AnalysisInput(mode, top_n, content, exclusions=exclusions, language=language)

        with actions:
            if st.button("Analisar conteúdo", type="primary", width="stretch"):
                analyze_input(selection, text, uploads)

            if error := st.session_state.get("input_error"):
                st.error(error)
            elif selection == st.session_state.get("report_input"):
                st.markdown("[Ver resultados](#resultados-da-analise)")

        has_content = st.session_state.get("text_content") or uploads or exclusions
        if has_content or "report" in st.session_state:
            st.button("Limpar análise", type="tertiary", on_click=reset_workspace)

    return selection


def reset_ranking_page() -> None:
    st.session_state["ranking_page"] = 1


def render_document_counts(keywords: tuple[Keyword, ...], names: tuple[str, ...]) -> None:
    with st.expander("Ver contribuição por arquivo"):
        by_term = {item.term: item for item in keywords}
        selected = st.selectbox("Termo para detalhar", list(by_term))
        counts = dict(by_term[selected].document_counts)
        st.table(
            [
                {
                    "Arquivo": f"{index + 1} · {name.translate(MARKDOWN_ESCAPES)}",
                    "Frequência": counts.get(index, 0),
                }
                for index, name in enumerate(names)
            ],
            hide_index=True,
            border="horizontal",
            alt="Contribuição de cada arquivo para o termo selecionado",
        )


def render_ranking(
    ranking: Ranking,
    top_n: int,
    scope: int,
    *,
    expressions: bool,
    document_names: tuple[str, ...],
) -> None:
    """Mostra o ranking e os detalhes da análise."""
    if not ranking.keywords:
        if expressions:
            st.info("Nenhuma expressão encontrada. São necessárias duas palavras vizinhas válidas.")
        else:
            st.info(
                "Nenhuma palavra-chave foi encontrada. Experimente um texto com mais conteúdo "
                "ou revise os termos excluídos."
            )
        render_ranking_metrics(ranking, expressions=expressions)
        return

    if expressions:
        st.caption("Cada expressão reúne duas palavras vizinhas que passaram pela filtragem.")
    else:
        st.caption("A frequência soma as ocorrências das palavras agrupadas pelo mesmo radical.")
    page = 1
    shown_count = len(ranking.keywords)
    if shown_count > RANKING_PAGE_SIZE:
        page = st.number_input(
            "Página do ranking",
            min_value=1,
            max_value=ceil(shown_count / RANKING_PAGE_SIZE),
            key="ranking_page",
            width=200,
        )
    start = (page - 1) * RANKING_PAGE_SIZE
    page_keywords = ranking.keywords[start : start + RANKING_PAGE_SIZE]
    if shown_count > RANKING_PAGE_SIZE:
        st.caption(f"Posições {start + 1} a {start + len(page_keywords)} de {shown_count}.")
    term_label = "Expressão" if expressions else "Termo"
    ranking_label = "expressões" if expressions else "palavras-chave"
    with st.container(key="ranking_table"):
        st.table(
            [{term_label: item.term, "Frequência": item.frequency} for item in page_keywords],
            hide_index=True,
            border="horizontal",
            alt=f"Ranking de {ranking_label}",
        )
    if top_n > ranking.unique_terms:
        st.caption(
            f"Você pediu {top_n} resultados. Foram encontrados {ranking.unique_terms} grupos; "
            "todos estão disponíveis no ranking."
        )

    file_prefix = "ranking-expressoes" if expressions else "ranking"
    file_suffix = "geral" if scope == -1 else f"documento-{scope + 1}"
    st.download_button(
        "Baixar ranking em CSV",
        data=ranking_csv(ranking),
        file_name=f"{file_prefix}-{file_suffix}.csv",
        mime="text/csv",
        on_click="ignore",
        help="Exporta todas as posições do ranking selecionado, com radical e variantes.",
    )

    render_ranking_metrics(ranking, expressions=expressions)

    with st.expander("Ver radicais e variantes"):
        st.table(
            [
                {
                    term_label: item.term,
                    "Radical": item.stem,
                    "Variantes": ", ".join(
                        f"{variant} × {count}"
                        for variant, count in getattr(item, "variant_counts", ())
                    )
                    or ", ".join(item.variants),
                }
                for item in page_keywords
            ],
            hide_index=True,
            border="horizontal",
            alt="Radicais e variantes dos termos desta página",
        )

    if document_names and getattr(page_keywords[0], "document_counts", ()):
        render_document_counts(page_keywords, document_names)

    with st.expander("Comparar frequências no gráfico"):
        chart_keywords = ranking.keywords[:15]
        st.bar_chart(
            {
                "Termo": [item.term for item in chart_keywords],
                "Frequência": [item.frequency for item in chart_keywords],
            },
            x="Termo",
            y="Frequência",
            horizontal=True,
            sort="-Frequência",
            height=max(240, len(chart_keywords) * 30),
            alt=(
                "Comparação das frequências dos primeiros termos do ranking. "
                "Os mesmos valores estão disponíveis na tabela acima."
            ),
        )
        st.caption("O gráfico compara até 15 grupos. Consulte o ranking para ver os demais.")


def render_ranking_metrics(ranking: Ranking, *, expressions: bool) -> None:
    labels = (
        "Pares identificados" if expressions else "Palavras identificadas",
        "Após filtragem",
        "Grupos de expressões" if expressions else "Radicais distintos",
    )
    values = (ranking.total_tokens, ranking.retained_tokens, ranking.unique_terms)
    with st.container(key="ranking_metrics"):
        st.subheader("Resumo do processamento")
        for column, label, value in zip(st.columns(3), labels, values, strict=True):
            column.metric(label, f"{value:,}".replace(",", "."), border=True)


def render_trace(analysis: DocumentAnalysis, language: str) -> None:
    """Expõe uma prévia limitada das transformações, sem alterar a análise completa."""
    trace = analysis.trace
    stages = {
        "Texto original": analysis.document.text,
        "Conversão para minúsculas": trace.lowercase_text,
        "Remoção de acentos": trace.normalized_text,
        "Separação por pontuação": trace.separated_text,
        "Palavras separadas (tokens)": " · ".join(trace.tokens[:PREVIEW_TOKENS]),
        "Remoção de stopwords e exclusões": " · ".join(trace.filtered_tokens[:PREVIEW_TOKENS]),
        "Stemming e agrupamento": "\n".join(
            f"{token} → {stem}"
            for token, stem in zip(
                trace.filtered_tokens[:PREVIEW_TOKENS], trace.stems[:PREVIEW_TOKENS], strict=True
            )
        ),
    }
    selected = st.selectbox("Etapa do processamento", list(stages), key="trace_stage")
    preview = stages[selected]
    st.code(
        preview[:PREVIEW_CHARACTERS] or "Nenhum termo nesta etapa.", language=None, wrap_lines=True
    )
    st.caption(
        "Esta prévia mostra até 4.000 caracteres ou 200 termos. "
        "A contagem considera todo o documento."
    )
    st.caption(
        f"O Snowball aplica as regras de {LANGUAGE_LABELS[language].lower()} "
        "à grafia em minúsculas. "
        "A comparação de stopwords e os radicais finais usam a forma sem acentos."
    )


def render_results(report: AnalysisReport, selection: AnalysisInput) -> None:
    """Permite explorar o consolidado e cada documento do relatório."""
    previous_input: AnalysisInput | None = st.session_state.get("report_input")
    st.header("Resultados da análise", anchor="resultados-da-analise")
    count = len(report.documents)
    document_label = "documento processado" if count == 1 else "documentos processados"
    text_source = count == 1 and report.documents[0].document.name == "Texto colado"
    source = "Texto colado" if text_source else "Arquivos .txt"
    language = getattr(previous_input, "language", DEFAULT_LANGUAGE)
    st.caption(
        f"{source} · {LANGUAGE_LABELS[language]} · {count} {document_label} "
        f"· até {report.top_n} resultados por ranking"
    )
    applied_exclusions = parse_excluded_terms(
        getattr(previous_input, "exclusions", ""), language=language
    )
    if applied_exclusions:
        st.caption(f"Exclusões aplicadas: {', '.join(applied_exclusions)}")
    if selection != previous_input or st.session_state.get("input_error"):
        st.info(
            "Há alterações pendentes. O ranking e o CSV correspondem à última análise. "
            "Selecione Analisar conteúdo para atualizar."
        )
    else:
        with st.container(key="analysis_success"):
            st.success("Análise concluída.", icon=":material/check_circle:")
    scope = -1
    if count > 1:
        scope = st.selectbox(
            "Resultado para visualizar",
            [-1, *range(count)],
            format_func=lambda index: (
                "Todos os documentos"
                if index == -1
                else f"{index + 1}. {report.documents[index].document.name}"
            ),
            key="result_scope",
            on_change=reset_ranking_page,
        )
    view = st.radio(
        "Tipo de ranking",
        [WORD_RANKING, EXPRESSION_RANKING],
        key="ranking_type",
        horizontal=True,
        on_change=reset_ranking_page,
    )
    expressions = view == EXPRESSION_RANKING
    if scope == -1:
        words = report.overall
        phrases = getattr(report, "overall_expressions", EMPTY_RANKING)
    else:
        document = report.documents[scope]
        words = document.ranking
        phrases = getattr(document, "expressions", EMPTY_RANKING)
    ranking = phrases if expressions else words
    names = (
        tuple(item.document.name for item in report.documents)
        if scope == -1 and not text_source
        else ()
    )
    render_ranking(ranking, report.top_n, scope, expressions=expressions, document_names=names)

    with st.expander("Entenda o processamento"):
        trace_index = scope if scope >= 0 else 0
        if count > 1 and scope == -1:
            trace_index = st.selectbox(
                "Documento para acompanhar as etapas",
                list(range(count)),
                format_func=lambda index: f"{index + 1}. {report.documents[index].document.name}",
                key="trace_document",
            )
        render_trace(report.documents[trace_index], language)


def main() -> None:
    """Compõe a página com entrada, feedback e exploração do relatório da sessão."""
    st.set_page_config(
        page_title="Identificador de palavras-chave",
        page_icon="🔎",
        layout="centered",
    )
    st.html(UI_DIR / "styles.css")
    st.html(UI_DIR / "localization.html", unsafe_allow_javascript=True)
    with st.container(key="analysis_intro", gap="small"):
        st.html('<p class="app-eyebrow">Análise de texto</p>')
        st.title("Identificador de :primary[palavras-chave]")
        st.write(
            "Extraia e compare palavras e expressões relevantes em português ou inglês."
        )
    selection = render_input()

    if report := st.session_state.get("report"):
        with st.container(key="analysis_results", border=True):
            render_results(report, selection)

    with st.expander("Como interpretar os resultados"):
        st.write(
            "Stopwords são palavras comuns, como artigos e preposições, retiradas antes "
            "da contagem. Stemming reduz as palavras a radicais para agrupar algumas "
            "variações. Esses radicais podem não ser palavras completas."
        )
        st.write(
            "A relevância usada aqui é a frequência absoluta. Ela indica repetição, "
            "mas não garante importância semântica. O stemming também pode reunir "
            "palavras com sentidos diferentes."
        )
        st.write(
            "O ranking consolidado soma ocorrências de todos os documentos. "
            "Textos maiores podem contribuir com mais ocorrências. "
            "Empates são resolvidos pela ordem alfabética do termo representativo."
        )
        st.caption(
            "Limites: 20 documentos, 1 MB por arquivo e 2 milhões de caracteres por análise. "
            "Arquivos .txt devem estar em UTF-8. Números isolados são desconsiderados."
        )
    st.caption("Projeto acadêmico · Inteligência Artificial · Engenharia da Computação")


if __name__ == "__main__":
    main()
