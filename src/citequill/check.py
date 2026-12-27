"""Compare each claim in an article with the best matching passage in the sources."""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from itertools import pairwise
from math import log

from .text import Number, negated, numbers, sentences, terms

SUPPORTED, CONFLICT, UNSUPPORTED = "supported", "conflict", "unsupported"
STRONG, WEAK = 0.6, 0.45
CLAIM_WORDS = re.compile(
    r"\b(?:best|worst|most|least|first|only|always|never|every|all|proven?|shows?|causes?|leads? to|increases?|"
    r"reduces?|improves?|prevents?|according to|found|report(?:s|ed)|surveys?|stud(?:y|ies)|research|"
    r"(?:fast|cheap|larg|small|strong|high|low)e(?:r|st))\b",
    re.I,
)


@dataclass
class Passage:
    source: str
    text: str
    terms: set[str] = field(repr=False, default_factory=set)
    numbers: list[Number] = field(repr=False, default_factory=list)


@dataclass
class Finding:
    claim: str
    verdict: str
    reason: str
    coverage: float
    source: str = ""
    evidence: str = ""


@dataclass
class Report:
    findings: list[Finding]
    skipped: int

    def count(self, verdict: str) -> int:
        return sum(f.verdict == verdict for f in self.findings)

    @property
    def support(self) -> float:
        return self.count(SUPPORTED) / len(self.findings) if self.findings else 1.0


def is_claim(sentence: str) -> bool:
    """Worth checking: has a number, a name, or wording that asserts a fact."""
    if sentence.endswith("?") or len(terms(sentence)) < 2:
        return False
    named = re.search(r"(?<=[a-z,;] )[A-Z][a-z]+", sentence)
    return bool(numbers(sentence) or named or CLAIM_WORDS.search(sentence))


class Library:
    def __init__(self, sources: dict[str, str]):
        self.passages: list[Passage] = []
        for name, text in sources.items():
            lines = sentences(text)
            # Single sentences give precise evidence; pairs catch facts split across two.
            for chunk in [*lines, *(" ".join(pair) for pair in pairwise(lines))]:
                self.passages.append(Passage(name, chunk, terms(chunk), numbers(chunk)))
        self.seen = Counter(t for p in self.passages for t in p.terms)

    def weight(self, term: str) -> float:
        return log(1 + (len(self.passages) + 1) / (self.seen[term] + 1))

    def coverage(self, wanted: set[str], passage: Passage) -> float:
        total = sum(map(self.weight, wanted))
        return sum(map(self.weight, wanted & passage.terms)) / total if total else 0.0

    def check(self, claim: str) -> Finding:
        wanted, figures = terms(claim), numbers(claim)
        best: tuple[tuple[float, int], Passage, list[Number], float] | None = None
        for passage in self.passages:
            coverage = self.coverage(wanted, passage)
            if not coverage:
                continue
            missing = [f for f in figures if not any(f.matches(n) for n in passage.numbers)]
            found = 1 - len(missing) / len(figures) if figures else 0
            # Matching figures break near-ties; then the shorter passage is the better quote.
            rank = (round(coverage + 0.15 * found, 2), -len(passage.text))
            if best is None or rank > best[0]:
                best = (rank, passage, missing, coverage)
        if best is None:
            return Finding(claim, UNSUPPORTED, "nothing similar in the sources", 0.0)
        _, passage, missing, coverage = best
        verdict, reason = self._judge(claim, passage, missing, coverage)
        return Finding(claim, verdict, reason, round(coverage, 2), passage.source, passage.text)

    @staticmethod
    def _judge(claim: str, passage: Passage, missing: list[Number], coverage: float) -> tuple[str, str]:
        listed = ", ".join(n.raw for n in missing)
        if coverage < WEAK:
            return UNSUPPORTED, "no passage covers this"
        if missing:
            # A percentage can only contradict another percentage.
            kinds = {n.kind == "%" for n in missing}
            rivals = [n.raw for n in passage.numbers if (n.kind == "%") in kinds]
            if rivals:
                return CONFLICT, f"article says {listed}; source says {', '.join(dict.fromkeys(rivals))}"
            return UNSUPPORTED, f"{listed} is not in the sources"
        if negated(claim) != negated(passage.text) and coverage >= STRONG:
            return CONFLICT, "one says it is so, the other says it is not"
        if coverage < STRONG:
            return UNSUPPORTED, "only partly covered"
        return SUPPORTED, "matches"


def check(article: str, sources: dict[str, str]) -> Report:
    library = Library(sources)
    lines = sentences(article)
    claims = [s for s in lines if is_claim(s)]
    return Report([library.check(c) for c in claims], len(lines) - len(claims))
