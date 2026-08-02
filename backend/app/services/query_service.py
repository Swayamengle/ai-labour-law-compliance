from app.services.embedding_service import generate_embeddings


def generate_query_embedding(query: str) -> list[float]:
    """
    Generate an embedding for a user's search query.

    Uses the same BGE model as document embeddings.
    """

    embeddings = generate_embeddings([query])

    return embeddings[0]