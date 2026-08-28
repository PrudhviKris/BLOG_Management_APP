from RAG.documents import FAQ_DOCUMENTS
from RAG.vector_store import create_collection, add_document


def index_knowledge():

    create_collection()

    print("\nIndexing Blog_APP knowledge...\n")

    for document in FAQ_DOCUMENTS:

        add_document(
            document_id=document["id"],
            question=document["question"],
            answer=document["answer"],
        )

        print(
            f"Indexed {document['id']}: "
            f"{document['question']}"
        )

    print("\nKnowledge indexing completed successfully.")


if __name__ == "__main__":
    index_knowledge()