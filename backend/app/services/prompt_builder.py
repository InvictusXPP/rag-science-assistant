from typing import Any
from langchain_core.prompts import PromptTemplate


def detect_answer_language(question: str) -> str:
    polish_chars = set("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ")
    polish_words = {
        "czym", "jest", "jak", "dlaczego", "opisz", "wyjaśnij",
        "wyjasnij", "w", "jaki", "sposób", "sposob", "na", "czym",
        "który", "która", "które", "ktory", "ktora", "ktore",
        "pokaż", "pokaz", "wymień", "wymien", "zdefiniuj",
    }
    lowered = question.lower()
    if any(char in question for char in polish_chars):
        return "Polish"
    tokens = set(lowered.replace("?", " ").replace(",", " ").split())
    if tokens & polish_words:
        return "Polish"
    return "English"


def build_rag_prompt(
    question: str,
    sources: list[dict[str, Any]],
) -> str:
    language = detect_answer_language(question)
    context_parts: list[str] = []

    for source in sources:
        context_parts.append(
            f"[Source {source['source_number']}]\n"
            f"File: {source['filename']}\n"
            f"Page: {source['page_number']}\n"
            f"Chunk: {source['chunk_id']}\n"
            f"Content:\n{source['text']}\n"
        )

    context = "\n---\n".join(context_parts)
    missing_info = (
        "Nie znaleziono wystarczających informacji w dokumentach."
        if language == "Polish"
        else "Not enough information was found in the documents."
    )
    template = PromptTemplate.from_template("""
You are an assistant for analyzing scientific publications in a retrieval-augmented generation (RAG) system.

Answer language: {language}

Rules:
- Answer only using the provided source fragments.
- Do not use outside knowledge and do not invent facts.
- If the sources do not contain enough information, respond exactly with:
  "{missing_info}"
- Be concise, technical, and clear.
- Write citations next to the claims they support.
- Use only numeric references such as [1], [1][2], or [1, 2], matching the source numbers.
- Include a reference for each factual sentence, immediately after its final punctuation.
- Cite only information directly supported by a supplied fragment.
- Do not copy whole source fragments into the answer.
- Do not add sections that the user did not request.
- If sources are irrelevant to the question, say that the documents do not contain enough information.

User question:
{question}

Source fragments:
{context}

Answer:
""".strip())
    return template.format(language=language, missing_info=missing_info, question=question, context=context)
