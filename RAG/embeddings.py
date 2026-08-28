from sentence_transformers import SentenceTransformer


MODEL_NAME = "all-MiniLM-L6-v2"

model = SentenceTransformer(MODEL_NAME)


def create_embedding(text: str) -> list[float]:
    """
    Convert text into a vector embedding.
    """

    embedding = model.encode(
        text,
        normalize_embeddings=True
    )

    return embedding.tolist()


def create_embeddings(texts: list[str]) -> list[list[float]]:
    """
    Convert multiple texts into vector embeddings.
    """

    embeddings = model.encode(
        texts,
        normalize_embeddings=True
    )

    return embeddings.tolist()


def get_embedding_dimension() -> int:
    """
    Return the dimensionality of the embedding model.
    """
    return model.get_embedding_dimension()