"""Validate numeric references without claiming semantic entailment."""

import re

REFERENCE = re.compile(r"\[(\d+)\]")
SENTENCES = re.compile(r"(?<=\])\s+(?=[A-ZĄĆĘŁŃÓŚŹŻ])|(?<=[.!?])\s+(?!\[\d+\])|\n+")
NO_INFORMATION = {
    "Nie znaleziono wystarczających informacji w dokumentach.",
    "Not enough information was found in the documents.",
}


def analyze_citations(answer: str, sources: list[dict]) -> dict:
    available = {source["source_number"]: source for source in sources}
    references = [int(value) for value in REFERENCE.findall(answer)]
    cited_numbers = set(references) & available.keys()
    invalid_numbers = sorted(set(references) - available.keys())
    uncited = []
    if answer.strip() not in NO_INFORMATION:
        for item in SENTENCES.split(answer.strip()):
            sentence = item.strip()
            if sentence and not REFERENCE.search(sentence):
                uncited.append(sentence)
    return {
        "cited_sources": [source for source in sources if source["source_number"] in cited_numbers],
        "invalid_citations": invalid_numbers,
        "uncited_sentences": uncited,
    }
