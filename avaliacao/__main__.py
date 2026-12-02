"""Compara os rankings dos textos de referência com anotações manuais."""

import json
from collections.abc import Iterable
from pathlib import Path

from palavras_chave import AnalysisService, Document, Ranking, TextPreprocessor

TOP_N = 5
CASES_PATH = Path(__file__).with_name("casos.json")


def reference_stems(
    preprocessor: TextPreprocessor, references: Iterable[str], *, expressions: bool
) -> set[str]:
    """Usa a mesma unidade de comparação do ranking para cada referência."""
    stems = set()
    expected_tokens = 2 if expressions else 1
    for term in references:
        processed = preprocessor.process(Document("Referência", term))
        candidates = processed.expression_groups if expressions else processed.trace.stems
        if len(processed.trace.tokens) != expected_tokens or len(candidates) != 1:
            raise ValueError(f"A referência {term!r} precisa corresponder a um único grupo.")
        stems.add(next(iter(candidates)))
    return stems


def top_matches(ranking: Ranking, expected_stems: set[str], top_n: int) -> tuple[str, ...]:
    """Retorna os acertos entre as primeiras posições, na ordem do ranking."""
    return tuple(item.term for item in ranking.keywords[:top_n] if item.stem in expected_stems)


def main() -> None:
    cases = json.loads(CASES_PATH.read_text(encoding="utf-8"))
    if not cases:
        raise SystemExit("Adicione pelo menos um caso em avaliacao/casos.json.")
    preprocessor = TextPreprocessor()
    service = AnalysisService(preprocessor)
    word_hits = 0
    expression_hits = 0
    for case in cases:
        report = service.analyze([Document(case["tema"], case["texto"])], top_n=TOP_N)
        words = reference_stems(preprocessor, case["palavras"], expressions=False)
        expressions = reference_stems(preprocessor, case["expressoes"], expressions=True)
        matched_words = top_matches(report.overall, words, TOP_N)
        matched_expressions = top_matches(report.overall_expressions, expressions, TOP_N)
        word_hits += len(matched_words)
        expression_hits += len(matched_expressions)

        print(case["tema"])
        print(
            f"  Palavras ({len(matched_words)}/{TOP_N})"
            f" — {', '.join(matched_words) or 'sem acertos'}"
        )
        print(
            f"  Expressões ({len(matched_expressions)}/{TOP_N})"
            f" — {', '.join(matched_expressions) or 'sem acertos'}"
        )

    positions = len(cases) * TOP_N
    print(f"\nPrecisão no top {TOP_N} em {len(cases)} textos")
    print(f"  Palavras: {word_hits}/{positions} ({word_hits / positions:.0%})")
    print(f"  Expressões: {expression_hits}/{positions} ({expression_hits / positions:.0%})")


if __name__ == "__main__":
    main()
