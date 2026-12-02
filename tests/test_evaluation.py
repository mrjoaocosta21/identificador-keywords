"""Confere a correspondência por radical na avaliação de relevância."""

from avaliacao.__main__ import reference_stems, top_matches
from palavras_chave import AnalysisService, Document, TextPreprocessor


def test_evaluation_matches_inflections_within_the_requested_cutoff():
    preprocessor = TextPreprocessor()
    report = AnalysisService(preprocessor).analyze(
        [Document("Texto", "Redes seguras. Dados dados.")]
    )

    expected_words = reference_stems(preprocessor, ["rede"], expressions=False)
    expected_expressions = reference_stems(preprocessor, ["rede segura"], expressions=True)

    assert top_matches(report.overall, expected_words, 1) == ()
    assert top_matches(report.overall, expected_words, 5) == ("redes",)
    assert top_matches(report.overall_expressions, expected_expressions, 5) == ("redes seguras",)
