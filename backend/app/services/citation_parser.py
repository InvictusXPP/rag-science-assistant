"""Validate numeric references without claiming semantic entailment."""

import re

REFERENCE = re.compile(r"\[\s*\d+(?:\s*,\s*\d+)*\s*\]")
SENTENCES = re.compile(
    r"(?<=\])\s+(?=[A-ZĄĆĘŁŃÓŚŹŻ])|(?<=[.!?])\s+(?!\[\s*\d)|\n+"
)
ABBREVIATION = re.compile(
    r"(?:\b(?:ang|pol|np|itd|itp|m\.in|dr|prof|mgr|inż|str|rys|tab|por|zob|nr|vs|e\.g|i\.e|et\s+al))\.$",
    re.IGNORECASE,
)
NO_INFORMATION = {
    "Nie znaleziono wystarczających informacji w dokumentach.",
    "Not enough information was found in the documents.",
}


def split_sentences(answer: str) -> list[str]:
    """Split likely sentences while keeping common abbreviations in context."""
    result = []
    start = 0
    for boundary in SENTENCES.finditer(answer):
        candidate = answer[start:boundary.start()].strip()
        after = answer[boundary.end():]
        if "\n" in boundary.group() and candidate.endswith(":") and re.match(r"\s*\d+[.)]\s+", after):
            continue
        if re.search(r"(?:^|\n)\s*\d+[.)]$", candidate):
            continue
        if "\n" not in boundary.group() and ABBREVIATION.search(candidate):
            continue
        if candidate:
            result.append(candidate)
        start = boundary.end()
    remainder = answer[start:].strip()
    if remainder:
        result.append(remainder)
    return result


def analyze_citations(answer: str, sources: list[dict]) -> dict:
    available = {source["source_number"]: source for source in sources}
    references = [int(number) for ref in REFERENCE.findall(answer) for number in re.findall(r"\d+", ref)]
    cited_numbers = set(references) & available.keys()
    invalid_numbers = sorted(set(references) - available.keys())
    uncited = []
    if answer.strip() not in NO_INFORMATION:
        for item in split_sentences(answer.strip()):
            sentence = item.strip()
            sentence_numbers = {int(number) for ref in REFERENCE.findall(sentence) for number in re.findall(r"\d+", ref)}
            if sentence and not sentence_numbers.intersection(available):
                uncited.append(sentence)
    return {
        "cited_sources": [source for source in sources if source["source_number"] in cited_numbers],
        "invalid_citations": invalid_numbers,
        "uncited_sentences": uncited,
    }
