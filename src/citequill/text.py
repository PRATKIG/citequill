"""Sentences, terms and numbers."""

from __future__ import annotations

import re
from dataclasses import dataclass

ABBREVIATIONS = re.compile(r"(?:\b(?:Dr|Mr|Mrs|Ms|Prof|St|vs|etc|e\.g|i\.e|approx|No|Fig|Inc|Ltd)|\b[A-Z])\.$")
STOP = set(
    "a about after all also an and any are as at be been before being but by can could did do does for from had has "
    "have he her his how if in into is it its more most much not of on one only or other our over she should so some "
    "such than that the their them then there these they this those to under up was we were what when where which "
    "while who why will with would you your".split()
)
NEGATION = re.compile(r"\b(?:no|not|never|none|neither|nor|without|cannot|fails? to|failed to)\b|n['\u2019]t\b", re.I)
WORD_NUMBERS = {w: str(i) for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve".split()) if i > 1}
SCALES = {"thousand": 1e3, "million": 1e6, "billion": 1e9, "k": 1e3, "m": 1e6, "bn": 1e9, "b": 1e9}
NUMBER = re.compile(
    r"(?<![\w.])(?P<money>[$\u20ac\u00a3]\s?)?(?P<digits>\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)"
    r"(?:(?P<percent>\s?%|\s(?:percent|per cent)\b)|\s?(?P<scale>thousand|million|billion)\b|(?P<short>k|m|bn|b)\b)?",
    re.I,
)


@dataclass(frozen=True)
class Number:
    value: float
    kind: str  # "%", a currency sign, or "" for plain numbers
    step: float  # size of the last digit written, so 12 can match 12.4
    raw: str

    def matches(self, other: Number) -> bool:
        """Is this number a fair rounding of the other one?"""
        same_kind = self.kind == other.kind or "" in (self.kind, other.kind) and "%" not in (self.kind, other.kind)
        return same_kind and abs(self.value - other.value) <= max(self.step, other.step) / 2 + 1e-9


def strip_markdown(text: str) -> str:
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"^\s*#{1,6}\s.*$", "\n", text, flags=re.M)  # headings are not claims
    text = re.sub(r"^\s*(?:[-*+]|\d+\.|>)\s+", "\n\n", text, flags=re.M)
    return re.sub(r"[*_`]{1,3}(?=\S)|(?<=\S)[*_`]{1,3}", "", text)


def sentences(text: str) -> list[str]:
    result = []
    for block in re.split(r"\n\s*\n", strip_markdown(text)):
        pending = ""
        for piece in re.split(r"(?<=[.!?])\s+(?=[\"'\u201c(]?[A-Z0-9$\u20ac\u00a3])", " ".join(block.split())):
            pending = f"{pending} {piece}".strip()
            if not ABBREVIATIONS.search(pending):
                result.append(pending)
                pending = ""
        if pending:
            result.append(pending)
    return [s for s in result if s]


def numbers(text: str) -> list[Number]:
    text = re.sub(r"\b(" + "|".join(WORD_NUMBERS) + r")\b", lambda m: WORD_NUMBERS[m[0].lower()], text, flags=re.I)
    found = []
    for match in NUMBER.finditer(text):
        digits = match["digits"].replace(",", "")
        money = (match["money"] or "").strip()
        scale = SCALES[match["scale"].lower()] if match["scale"] else 1.0
        if match["short"] and money:  # "$5m" is money; "5m" is a length
            scale = SCALES[match["short"].lower()]
        decimals = len(digits.partition(".")[2])
        kind = "%" if match["percent"] else money
        found.append(Number(float(digits) * scale, kind, 10**-decimals * scale if decimals or scale > 1 else 0.999,
                            match[0].strip()))
    return found


def stem(word: str) -> str:
    if len(word) > 4 and word.endswith("ies"):
        word = word[:-3] + "y"
    elif len(word) > 3 and word.endswith("s") and not word.endswith(("ss", "us", "is")):
        word = word[:-1]
    for ending in ("ing", "ed"):
        root = word.removesuffix(ending)
        if root != word and len(root) >= 3 and re.search("[aeiouy]", root):
            word = root[:-1] if root[-1] == root[-2] and root[-1] not in "lsz" else root
            break
    return word.removesuffix("e") if len(word) > 3 else word


def terms(text: str) -> set[str]:
    words = re.findall(r"[^\W\d_]{2,}", text.lower().replace("\u2019", "'"))
    return {stem(w) for w in words if w not in STOP and w not in WORD_NUMBERS}


def negated(text: str) -> bool:
    return bool(NEGATION.search(text))
