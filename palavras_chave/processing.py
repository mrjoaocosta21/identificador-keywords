"""Normalização, filtragem de stopwords e stemming por idioma."""

import unicodedata
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass, field
from pathlib import Path

from nltk.stem import SnowballStemmer

from .models import Document, PreprocessingTrace

_STOPWORD_FILES = {
    "portuguese": "stopwords_pt.txt",
    "english": "stopwords_en.txt",
}
_APOSTROPHES = {"'", "’"}


def _without_accents(text: str) -> str:
    """Remove marcas diacríticas sem depender de tabelas externas."""

    return "".join(
        character
        for character in unicodedata.normalize("NFD", text)
        if unicodedata.category(character) != "Mn"
    )


def _is_internal_apostrophe(text: str, index: int) -> bool:
    return 0 < index < len(text) - 1 and text[index - 1].isalpha() and text[index + 1].isalpha()


def _separate_words(text: str, *, keep_apostrophes: bool) -> str:
    """Substitui pontuação, números e símbolos por separadores."""

    return "".join(
        character
        if character.isalpha()
        or character.isspace()
        or (keep_apostrophes and character in _APOSTROPHES and _is_internal_apostrophe(text, index))
        else " "
        for index, character in enumerate(text)
    )


def _word_spans(text: str, *, keep_apostrophes: bool) -> Iterator[tuple[int, int]]:
    """Mantém as posições das palavras para verificar a vizinhança no original."""

    start = None
    for index, character in enumerate(text):
        if character.isalpha() or (
            keep_apostrophes and character in _APOSTROPHES and _is_internal_apostrophe(text, index)
        ):
            if start is None:
                start = index
        elif start is not None:
            yield start, index
            start = None
    if start is not None:
        yield start, len(text)


def _within_phrase(gap: str) -> bool:
    if not gap.isspace() or "\u2029" in gap:
        return False
    line_breaks = gap.count("\n") + gap.count("\r") - gap.count("\r\n") + gap.count("\u2028")
    return line_breaks < 2


def _comparison_form(text: str) -> str:
    return _without_accents(text).replace("’", "'")


def _load_stopwords(language: str) -> tuple[str, ...]:
    """Lê a lista local, mantendo a análise disponível sem downloads."""

    path = Path(__file__).parent / "data" / _STOPWORD_FILES[language]
    return tuple(
        line.strip()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    )


@dataclass(frozen=True, slots=True)
class ProcessedDocument:
    """Rastro visível e pares de radical e variante para a contagem."""

    trace: PreprocessingTrace
    occurrences: tuple[tuple[str, str], ...]
    expression_groups: dict[str, Counter[str]] = field(default_factory=dict)
    total_pairs: int = 0


class TextPreprocessor:
    """Executa o pipeline com stopwords e stemmer substituíveis."""

    def __init__(
        self,
        stopwords: Iterable[str] | None = None,
        stemmer: Callable[[str], str] | None = None,
        *,
        language: str = "portuguese",
        excluded_terms: Iterable[str] = (),
    ) -> None:
        if language not in _STOPWORD_FILES:
            raise ValueError(f"Idioma de análise não suportado: {language!r}.")
        self._keep_apostrophes = language == "english"
        words = _load_stopwords(language) if stopwords is None else stopwords
        self._stopwords = frozenset(
            _comparison_form(unicodedata.normalize("NFC", word.lower().strip()))
            for word in words
            if word.strip()
        )
        self._stemmer = SnowballStemmer(language).stem if stemmer is None else stemmer
        excluded = tuple(
            unicodedata.normalize("NFC", term.strip().lower()) for term in excluded_terms
        )
        self._excluded_tokens = frozenset(_comparison_form(term) for term in excluded if term)
        self._excluded_stems = frozenset(self._stem(term) for term in excluded if term)

    def _stem(self, token: str) -> str:
        return _without_accents(self._stemmer(token).lower())

    def process(self, document: Document) -> ProcessedDocument:
        """Preserva a grafia original em minúsculas para o stemming e a exibição.

        O rastro apresenta as formas normalizadas. Em inglês, apóstrofos entre
        letras permanecem no token para tratar contrações e possessivos.
        """

        lowercase_text = unicodedata.normalize("NFC", document.text.lower())
        normalized_text = _without_accents(lowercase_text)
        separated_text = _separate_words(normalized_text, keep_apostrophes=self._keep_apostrophes)

        tokens: list[str] = []
        filtered_tokens: list[str] = []
        stems: list[str] = []
        occurrences: list[tuple[str, str]] = []
        expression_groups: dict[str, Counter[str]] = defaultdict(Counter)
        total_pairs = 0
        previous_end = 0
        previous_occurrence = None

        for start, end in _word_spans(lowercase_text, keep_apostrophes=self._keep_apostrophes):
            adjacent = previous_end > 0 and _within_phrase(lowercase_text[previous_end:start])
            total_pairs += adjacent
            previous_end = end
            original_token = lowercase_text[start:end]
            token = _comparison_form(original_token)
            tokens.append(token)
            if token in self._stopwords or token in self._excluded_tokens:
                previous_occurrence = None
                continue
            stem = self._stem(original_token)
            if stem in self._excluded_stems:
                previous_occurrence = None
                continue
            filtered_tokens.append(token)
            stems.append(stem)
            occurrence = (stem, original_token)
            occurrences.append(occurrence)
            if adjacent and previous_occurrence is not None:
                previous_stem, previous_token = previous_occurrence
                pair_stem = f"{previous_stem} {stem}"
                pair_variant = f"{previous_token} {original_token}"
                expression_groups[pair_stem][pair_variant] += 1
            previous_occurrence = occurrence

        trace = PreprocessingTrace(
            lowercase_text=lowercase_text,
            normalized_text=normalized_text,
            separated_text=separated_text,
            tokens=tuple(tokens),
            filtered_tokens=tuple(filtered_tokens),
            stems=tuple(stems),
        )
        return ProcessedDocument(
            trace=trace,
            occurrences=tuple(occurrences),
            expression_groups=expression_groups,
            total_pairs=total_pairs,
        )
