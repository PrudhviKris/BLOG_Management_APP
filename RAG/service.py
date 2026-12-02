import os

import requests

from RAG.vector_store import search_documents


# ============================================================
# CONFIGURATION
# ============================================================

OLLAMA_URL = os.getenv(
    "OLLAMA_URL",
    "http://127.0.0.1:11434/api/generate"
)

OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")

RELEVANCE_THRESHOLD = float(os.getenv("RAG_RELEVANCE_THRESHOLD", "0.50"))


# ============================================================
# RELEVANCE MESSAGE
# ============================================================

IRRELEVANT_MESSAGE = (
    "Please ask relevant queries or issues related to "
    "the Blog Management System."
)


# ============================================================
# SEARCH KNOWLEDGE BASE
# ============================================================

def retrieve_context(
    question: str,
    limit: int = 3
):

    results = search_documents(
        query=question,
        limit=limit
    )

    if not results:
        return None

    best_result = results[0]

    if best_result.score < RELEVANCE_THRESHOLD:
        return None

    context_parts = []

    for result in results:

        context_parts.append(
            f"""
Question:
{result.payload["question"]}

Answer:
{result.payload["answer"]}
"""
        )

    return "\n".join(context_parts)


# ============================================================
# GENERATE ANSWER USING OLLAMA
# ============================================================

def generate_answer(
    question: str,
    context: str
):

    prompt = f"""
You are the AI Assistant for the Blog_APP Blog Management System.

IMPORTANT RULES:

1. Answer ONLY using the information provided in the
   KNOWLEDGE CONTEXT below.

2. Do NOT use your general knowledge.

3. Do NOT invent features, buttons, pages, URLs, API endpoints,
   database behavior, subscription limits, or procedures.

4. If a specific detail is not present in the knowledge context,
   do not make it up.

5. If the context is insufficient to answer the question, respond:
   "I don't have enough information about that Blog_APP feature yet."

6. Keep answers concise and directly related to the user's question.

KNOWLEDGE CONTEXT:
{context}

USER QUESTION:
{question}

ANSWER:
"""

    response = requests.post(
        OLLAMA_URL,
        json={
            "model": OLLAMA_MODEL,
            "prompt": prompt,
            "stream": False,
        },
        timeout=120
    )

    response.raise_for_status()

    data = response.json()

    return data["response"].strip()


# ============================================================
# MAIN RAG FUNCTION
# ============================================================

def ask_ai(question: str):

    question = question.strip()

    if not question:
        return "Please enter a question."

    context = retrieve_context(question)

    if context is None:

        return IRRELEVANT_MESSAGE

    return generate_answer(
        question=question,
        context=context
    )


# ============================================================
# TEST
# ============================================================

if __name__ == "__main__":

    questions = [
        "How many posts can I create with Premium?",
        "How do I upload a picture?",
        "Where can I see my dashboard?",
        "What is Data Science?",
    ]

    for question in questions:

        print("\n" + "=" * 70)
        print(f"QUESTION: {question}")
        print("=" * 70)

        answer = ask_ai(question)

        print("\nAI ANSWER:")
        print(answer)