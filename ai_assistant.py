"""AI assistant used by POST /ai/chat.

Answers come from the RAG pipeline (vector search + LLM) when it is available.
If the RAG stack cannot be loaded or the LLM is unreachable, it falls back to the
keyword FAQ matcher so the chat keeps working.

Set AI_ASSISTANT_MODE=faq to skip RAG entirely (used by the tests).
"""

import logging
import os
import threading

from ai_faq import find_faq_answer


logger = logging.getLogger(__name__)

OFF_TOPIC_MESSAGE = (
    "Please ask relevant queries or issues related to "
    "the Blog Management System."
)

FALLBACK_NOTE = "(The AI model is unavailable right now, so this is the closest FAQ answer.)"

_lock = threading.Lock()
_rag = None            # the RAG.service module once loaded
_rag_failed = False    # True if loading RAG failed; we then stay in FAQ mode


def _mode() -> str:
    return os.getenv("AI_ASSISTANT_MODE", "rag").lower()


def _load_rag():
    """Import the RAG stack and sync the vector index once. Returns the module or None."""

    global _rag, _rag_failed

    if _rag is not None or _rag_failed:
        return _rag

    with _lock:
        if _rag is not None or _rag_failed:
            return _rag
        try:
            from RAG import service
            from RAG.vector_store import sync_knowledge_index

            count = sync_knowledge_index()
            logger.info("RAG ready: indexed %d knowledge documents", count)
            _rag = service
        except Exception:
            logger.exception("RAG could not be loaded; using the FAQ fallback")
            _rag_failed = True

    return _rag


def warm_up_in_background() -> None:
    """Load the embedding model and index at startup without blocking requests."""

    if _mode() != "rag":
        return
    threading.Thread(target=_load_rag, name="rag-warmup", daemon=True).start()


def _faq_answer(question: str, note: str | None = None) -> dict:
    faq = find_faq_answer(question)
    if faq is None:
        return {"answer": OFF_TOPIC_MESSAGE, "source": "faq"}
    answer = faq["answer"] if note is None else f"{faq['answer']}\n\n{note}"
    return {"answer": answer, "source": "faq"}


def answer_question(question: str) -> dict:
    """Return {"answer": str, "source": "rag" | "faq"}."""

    question = question.strip()

    if _mode() != "rag":
        return _faq_answer(question)

    rag = _load_rag()
    if rag is None:
        return _faq_answer(question)

    with _lock:
        context = rag.retrieve_context(question)

    if context is None:
        return {"answer": rag.IRRELEVANT_MESSAGE, "source": "rag"}

    try:
        answer = rag.generate_answer(question=question, context=context)
    except Exception as exc:
        logger.warning("LLM call failed (%s); using the FAQ fallback", exc)
        return _faq_answer(question, note=FALLBACK_NOTE)

    return {"answer": answer, "source": "rag"}
