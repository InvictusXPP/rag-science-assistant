import os
import logging
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

ENV_PATH = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(ENV_PATH)
logger = logging.getLogger(__name__)


def _get_model_name() -> str:
    return os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")


def _get_client():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return None
    return genai.Client(api_key=api_key)


def generate_llm_answer(prompt: str) -> str:
    """Send the RAG prompt to Gemini and return its answer."""
    client = _get_client()
    if client is None:
        raise ValueError(
            "Brak GEMINI_API_KEY. Ustaw klucz w pliku backend/.env."
        )

    response = client.models.generate_content(
        model=_get_model_name(),
        contents=prompt,
        config=types.GenerateContentConfig(temperature=0.2),
    )
    answer = (response.text or "").strip()
    if not answer:
        raise RuntimeError("Gemini zwrócił pustą odpowiedź.")
    return answer


def generate_search_query(question: str) -> str:
    """
    Convert a question into a short English semantic query.
    If Gemini is not configured or the request fails, fall back to the
    original question so that the retrieval endpoint can still be tested.
    """
    client = _get_client()
    if client is None:
        logger.warning("Przeformułowanie pominięto: brak klucza Gemini; użyto oryginalnego pytania.")
        return question.strip()

    prompt = f"""
Convert the user's question into a short English semantic search query
for retrieving relevant fragments from scientific papers.

Rules:
- Return only the search query.
- Do not answer the question.
- Do not add explanations.
- Keep scientific terms precise.
- If the question is already in English, rewrite it as a clean search query.

User question:
{question}

Search query:
""".strip()

    try:
        response = client.models.generate_content(
            model=_get_model_name(),
            contents=prompt,
            config=types.GenerateContentConfig(temperature=0.0),
        )
        result = (response.text or "").strip()
        if not result:
            logger.warning("Przeformułowanie zwróciło pustą odpowiedź; użyto oryginalnego pytania.")
            return question.strip()
        return result
    except Exception as exc:
        logger.warning("Przeformułowanie nie powiodło się (%s); użyto oryginalnego pytania.", type(exc).__name__)
        return question.strip()
