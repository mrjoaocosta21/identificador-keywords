"""Coordenação da análise e rankings individuais e consolidados."""

from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

from .inputs import InputError, validate_documents
from .models import (
    AnalysisReport,
    Document,
    DocumentAnalysis,
    Keyword,
    Ranking,
)
from .processing import TextPreprocessor


def _build_ranking(
    groups: Mapping[str, Counter[str]],
    total_tokens: int,
    retained_tokens: int,
    top_n: int,
    document_counts: Mapping[str, list[tuple[int, int]]] | None = None,
) -> Ranking:
    """Escolhe representantes e ordena sem limitar as métricas globais."""

    ranked_groups = sorted(
        (
            (min(variants, key=lambda term: (-variants[term], term)), stem, variants.total())
            for stem, variants in groups.items()
        ),
        key=lambda group: (-group[2], group[0]),
    )
    keywords = []
    for term, stem, frequency in ranked_groups[:top_n]:
        variant_counts = tuple(sorted(groups[stem].items()))
        contributions = document_counts.get(stem, ()) if document_counts is not None else ()
        keywords.append(
            Keyword(
                term=term,
                stem=stem,
                frequency=frequency,
                variants=tuple(variant for variant, _ in variant_counts),
                variant_counts=variant_counts,
                document_counts=tuple(contributions),
            )
        )
    return Ranking(
        keywords=tuple(keywords),
        total_tokens=total_tokens,
        retained_tokens=retained_tokens,
        unique_terms=len(groups),
    )


@dataclass
class _CorpusCounts:
    """Acumula os grupos completos antes de aplicar o limite do ranking."""

    groups: dict[str, Counter[str]] = field(default_factory=lambda: defaultdict(Counter))
    document_counts: dict[str, list[tuple[int, int]]] = field(
        default_factory=lambda: defaultdict(list)
    )
    total_tokens: int = 0
    retained_tokens: int = 0

    def add_document(
        self, index: int, groups: Mapping[str, Counter[str]], total_tokens: int, top_n: int
    ) -> Ranking:
        retained_tokens = 0
        for stem, variants in groups.items():
            count = variants.total()
            self.groups[stem].update(variants)
            self.document_counts[stem].append((index, count))
            retained_tokens += count
        self.total_tokens += total_tokens
        self.retained_tokens += retained_tokens
        return _build_ranking(groups, total_tokens, retained_tokens, top_n)

    def build(self, top_n: int) -> Ranking:
        return _build_ranking(
            self.groups, self.total_tokens, self.retained_tokens, top_n, self.document_counts
        )


class AnalysisService:
    """Orquestra o processamento sem conhecer o mecanismo da interface."""

    def __init__(self, preprocessor: TextPreprocessor | None = None) -> None:
        self._preprocessor = TextPreprocessor() if preprocessor is None else preprocessor

    def analyze(self, documents: Sequence[Document], top_n: int = 10) -> AnalysisReport:
        """Analisa uma coleção e reaproveita suas contagens no consolidado."""

        if isinstance(top_n, bool) or not isinstance(top_n, int) or top_n <= 0:
            raise InputError("A quantidade de palavras-chave deve ser um inteiro positivo.")
        validate_documents(documents)

        words = _CorpusCounts()
        expressions = _CorpusCounts()
        document_analyses: list[DocumentAnalysis] = []

        for index, document in enumerate(documents):
            processed = self._preprocessor.process(document)
            groups: defaultdict[str, Counter[str]] = defaultdict(Counter)
            for stem, variant in processed.occurrences:
                groups[stem][variant] += 1

            trace = processed.trace
            document_analyses.append(
                DocumentAnalysis(
                    document=document,
                    trace=trace,
                    ranking=words.add_document(index, groups, len(trace.tokens), top_n),
                    expressions=expressions.add_document(
                        index, processed.expression_groups, processed.total_pairs, top_n
                    ),
                )
            )

        return AnalysisReport(
            overall=words.build(top_n),
            documents=tuple(document_analyses),
            top_n=top_n,
            overall_expressions=expressions.build(top_n),
        )
