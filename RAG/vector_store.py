from pathlib import Path

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    PointStruct,
    VectorParams,
)

from RAG.embeddings import (
    create_embedding,
    get_embedding_dimension,
)


# ---------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

QDRANT_PATH = BASE_DIR / "rag_data"

COLLECTION_NAME = "blog_app_knowledge"


# ---------------------------------------------------------
# LOCAL QDRANT CLIENT
# ---------------------------------------------------------

client = QdrantClient(
    path=str(QDRANT_PATH)
)


# ---------------------------------------------------------
# CREATE COLLECTION
# ---------------------------------------------------------

def create_collection():
    """
    Create the local Qdrant collection if it does not exist.
    """

    existing_collections = [
        collection.name
        for collection in client.get_collections().collections
    ]

    if COLLECTION_NAME not in existing_collections:

        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(
                size=get_embedding_dimension(),
                distance=Distance.COSINE,
            ),
        )

        print(
            f"Created Qdrant collection: {COLLECTION_NAME}"
        )

    else:

        print(
            f"Qdrant collection already exists: "
            f"{COLLECTION_NAME}"
        )


# ---------------------------------------------------------
# ADD DOCUMENT
# ---------------------------------------------------------

def add_document(
    document_id: int,
    question: str,
    answer: str,
):
    """
    Add one FAQ/document to Qdrant.
    """

    text = f"""
Question:
{question}

Answer:
{answer}
"""

    vector = create_embedding(text)

    point = PointStruct(
        id=document_id,
        vector=vector,
        payload={
            "question": question,
            "answer": answer,
            "text": text,
        },
    )

    client.upsert(
        collection_name=COLLECTION_NAME,
        points=[point],
    )


# ---------------------------------------------------------
# SEARCH DOCUMENTS
# ---------------------------------------------------------

def search_documents(
    query: str,
    limit: int = 3,
):
    """
    Search for the most relevant documents.
    """

    query_vector = create_embedding(query)

    results = client.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vector,
        limit=limit,
        with_payload=True,
    ).points

    return results

# ---------------------------------------------------------
# KEEP THE INDEX IN SYNC WITH THE KNOWLEDGE BASE
# ---------------------------------------------------------

def sync_knowledge_index():
    """
    Create the collection if needed and (re)index every FAQ document.

    Document ids are fixed, so re-running only overwrites existing points.
    Safe to call on every startup; the knowledge base is small.
    """

    from RAG.documents import FAQ_DOCUMENTS

    existing = [c.name for c in client.get_collections().collections]

    if COLLECTION_NAME not in existing:
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(
                size=get_embedding_dimension(),
                distance=Distance.COSINE,
            ),
        )

    for document in FAQ_DOCUMENTS:
        add_document(
            document_id=document["id"],
            question=document["question"],
            answer=document["answer"],
        )

    return len(FAQ_DOCUMENTS)
