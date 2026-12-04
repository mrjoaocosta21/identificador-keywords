"""Exercita a interface Streamlit com os componentes reais da aplicação."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


@pytest.fixture
def app():
    instance = AppTest.from_file(str(APP_PATH), default_timeout=15).run()
    assert not instance.exception
    return instance


def click(app, label):
    return next(button for button in app.button if button.label == label).click().run()


def submit_text(app, text):
    app.text_area(key="text_content").set_value(text)
    return click(app, "Analisar conteúdo")


def test_initial_page_offers_analysis_and_example(app):
    assert app.title[0].value == "Identificador de :primary[palavras-chave]"
    assert app.text_area(key="text_content").value == ""
    assert {button.label for button in app.button} == {
        "Usar texto de exemplo",
        "Analisar conteúdo",
    }
    assert "report" not in app.session_state


def test_empty_text_submission_shows_validation_error(app):
    click(app, "Analisar conteúdo")

    assert not app.exception
    assert app.error
    assert "report" not in app.session_state
    assert not app.success


def test_example_loads_and_produces_a_ranking(app):
    click(app, "Usar texto de exemplo")
    assert app.text_area(key="text_content").value.strip()

    click(app, "Analisar conteúdo")

    assert not app.exception
    assert app.success
    assert not app.error
    assert app.session_state["report"].overall.keywords
    assert not app.table[0].value.empty
    assert list(app.table[0].value.columns) == ["Termo", "Frequência"]
    assert list(app.table[1].value.columns) == ["Termo", "Radical", "Variantes"]


def test_only_stopwords_produces_empty_state_without_an_exception(app):
    submit_text(app, "o e de as não")

    assert not app.exception
    assert app.success
    assert not app.error
    assert any("Nenhuma palavra-chave" in message.value for message in app.info)
    assert app.session_state["report"].overall.keywords == ()
    assert not app.table


def test_top_n_can_be_changed_and_reanalyzed(app):
    app.number_input(key="top_n").set_value(1)
    submit_text(app, "dados dados redes textos")
    assert len(app.session_state["report"].overall.keywords) == 1

    app.number_input(key="top_n").set_value(2).run()
    assert app.session_state["report"].top_n == 1
    assert any("alterações pendentes" in message.value for message in app.info)
    click(app, "Analisar conteúdo")

    assert not app.exception
    assert app.session_state["report"].top_n == 2
    assert len(app.table[0].value) == 2
    assert app.session_state["report"].overall.unique_terms == 3
    assert not app.info


def test_reset_clears_text_and_previous_results(app):
    submit_text(app, "dados dados redes")
    assert app.success

    click(app, "Limpar análise")

    assert not app.exception
    assert app.text_area(key="text_content").value == ""
    assert "report" not in app.session_state
    assert not app.success
    assert not app.table


def test_invalid_resubmission_keeps_previous_successful_report(app):
    submit_text(app, "dados dados redes")
    assert app.success
    previous_report = app.session_state["report"]

    submit_text(app, "")

    assert not app.exception
    assert app.error
    assert app.session_state["report"] == previous_report
    assert not app.success
    assert any("alterações pendentes" in message.value for message in app.info)
    assert app.table


def test_paginated_ranking_keeps_details_in_sync_and_resets_for_new_analysis(app):
    click(app, "Usar texto de exemplo")
    app.number_input(key="top_n").set_value(30)
    click(app, "Analisar conteúdo")

    assert len(app.table[0].value) == 25
    app.number_input(key="ranking_page").set_value(2).run()
    assert len(app.table[0].value) == 5
    assert app.table[0].value["Termo"].tolist() == app.table[1].value["Termo"].tolist()

    click(app, "Analisar conteúdo")
    assert app.number_input(key="ranking_page").value == 1
    assert len(app.table[0].value) == 25


def test_upload_mode_requires_at_least_one_file(app):
    app.radio(key="input_mode").set_value("Enviar arquivos .txt").run()
    click(app, "Analisar conteúdo")

    assert not app.exception
    assert app.error
    assert "pelo menos um arquivo" in app.error[0].value
    assert "report" not in app.session_state


def test_real_utf8_upload_is_analyzed_and_keeps_accents(app):
    app.radio(key="input_mode").set_value("Enviar arquivos .txt").run()
    app.file_uploader[0].set_value(
        ("ciência.txt", "química químicas química".encode(), "text/plain")
    )
    click(app, "Analisar conteúdo")

    assert not app.exception
    assert app.success
    report = app.session_state["report"]
    assert report.documents[0].document.name == "ciência.txt"
    assert report.overall.keywords[0].term == "química"
    assert report.overall.keywords[0].frequency == 3


def test_two_real_uploads_support_individual_rankings_and_trace(app):
    app.radio(key="input_mode").set_value("Enviar arquivos .txt").run()
    app.file_uploader[0].set_value(
        [
            ("primeiro.txt", b"dados dados redes", "text/plain"),
            ("segundo.txt", b"redes textos dados", "text/plain"),
        ]
    )
    click(app, "Analisar conteúdo")

    assert not app.exception
    report = app.session_state["report"]
    assert len(report.documents) == 2
    assert report.overall.keywords[0].frequency == 3
    app.selectbox(key="result_scope").set_value(1).run()
    assert not app.exception
    assert set(app.table[0].value["Frequência"]) == {1}
    assert app.code[0].value == "redes textos dados"

    app.selectbox(key="trace_stage").set_value("Stemming e agrupamento").run()
    assert not app.exception
    assert "→" in app.code[0].value


def test_invalid_utf8_upload_shows_error_and_no_results(app):
    app.radio(key="input_mode").set_value("Enviar arquivos .txt").run()
    app.file_uploader[0].set_value(("texto.txt", b"dados\xff", "text/plain"))
    click(app, "Analisar conteúdo")

    assert not app.exception
    assert app.error
    assert "UTF-8" in app.error[0].value
    assert "report" not in app.session_state


def test_changing_input_mode_preserves_the_report_and_text_draft(app):
    submit_text(app, "dados redes")
    assert app.success
    previous_report = app.session_state["report"]
    app.text_area(key="text_content").set_value("dados redes e novos termos").run()

    app.radio(key="input_mode").set_value("Enviar arquivos .txt").run()

    assert not app.exception
    assert app.session_state["report"] == previous_report
    assert any("alterações pendentes" in message.value for message in app.info)
    assert not app.success
    assert app.file_uploader

    app.radio(key="input_mode").set_value("Colar texto").run()
    assert app.text_area(key="text_content").value == "dados redes e novos termos"
    assert app.session_state["report"] == previous_report
    assert any("alterações pendentes" in message.value for message in app.info)


def test_expressions_have_their_own_ranking_and_empty_state(app):
    submit_text(app, "Inteligência artificial. Inteligência artificial. Inteligência. Artificial.")
    app.radio(key="ranking_type").set_value("Expressões").run()

    assert app.table[0].value.to_dict("records") == [
        {"Expressão": "inteligência artificial", "Frequência": 2}
    ]
    assert app.table[1].value["Variantes"].tolist() == ["inteligência artificial × 2"]

    submit_text(app, "Inteligência. Artificial.")
    assert not app.table
    assert any("Nenhuma expressão encontrada" in message.value for message in app.info)


def test_exclusions_are_applied_on_submit_and_reset_with_the_analysis(app):
    submit_text(app, "Dados estudos seguros. Estudo acadêmico.")
    previous_report = app.session_state["report"]

    app.text_input(key="excluded_terms").set_value("estudo acadêmico").run()
    assert any("alterações pendentes" in message.value for message in app.info)
    click(app, "Analisar conteúdo")
    assert app.error
    assert app.session_state["report"] == previous_report

    app.text_input(key="excluded_terms").set_value("ESTUDO, estudo").run()
    click(app, "Analisar conteúdo")
    assert not app.error
    assert "estudo" not in app.table[0].value["Termo"].tolist()
    assert "estudos" not in app.table[0].value["Termo"].tolist()
    assert app.session_state["report"].overall.retained_tokens == 3

    click(app, "Limpar análise")
    assert app.text_input(key="excluded_terms").value == ""


def test_consolidated_ranking_displays_contribution_by_file(app):
    app.radio(key="input_mode").set_value("Enviar arquivos .txt").run()
    app.file_uploader[0].set_value(
        [
            ("um.txt", b"rede redes", "text/plain"),
            ("dois.txt", b"redes", "text/plain"),
            ("outro.txt", b"computadores", "text/plain"),
        ]
    )
    click(app, "Analisar conteúdo")

    assert app.table[1].value["Variantes"].iloc[0] == "rede × 1, redes × 2"
    assert app.table[2].value["Frequência"].tolist() == [2, 1, 0]


def test_changing_language_keeps_the_previous_report_until_reanalysis(app):
    text = "The connected networks and the connecting network."
    submit_text(app, text)
    assert app.selectbox(key="analysis_language").value == "portuguese"
    assert "the" in app.table[0].value["Termo"].tolist()
    previous_report = app.session_state["report"]

    app.selectbox(key="analysis_language").set_value("english").run()
    assert app.text_area(key="text_content").value == text
    assert app.session_state["report"] == previous_report
    assert any("alterações pendentes" in message.value for message in app.info)
    assert any("· Português ·" in caption.value for caption in app.caption)

    click(app, "Analisar conteúdo")
    assert not app.exception
    assert app.success
    assert "the" not in app.table[0].value["Termo"].tolist()
    assert any("· Inglês ·" in caption.value for caption in app.caption)


def test_example_matches_the_selected_language(app):
    app.selectbox(key="analysis_language").set_value("english").run()
    click(app, "Usar texto de exemplo")
    assert app.text_area(key="text_content").value.startswith("Natural language processing")
