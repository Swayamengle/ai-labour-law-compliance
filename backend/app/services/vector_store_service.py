"""
vector_store_service.py

Persistent vector storage and similarity search for contract chunk
embeddings, backed by ChromaDB's PersistentClient.

Data is stored on disk under chroma_db/ so it survives process restarts.
The client and collection are initialized lazily via a module-level
singleton, mirroring the pattern used in embedding_service.py.

This module intentionally does NOT:
    - generate embeddings (see app.services.embedding_service)
    - call document_service.py or any API route
It only knows how to store and retrieve chunk vectors + metadata.
"""

import logging
from typing import Any, Dict, List, Optional

import chromadb
from chromadb.api.models.Collection import Collection

logger = logging.getLogger(__name__)

# Directory where ChromaDB persists its data. Relative to the process's
# working directory, consistent with UPLOAD_DIR/EXTRACTED_DIR conventions
# used elsewhere in this project (uploads/, extracted/).
CHROMA_PERSIST_DIR = "chroma_db"

COLLECTION_NAME = "employment_contracts"

# Module-level singletons, lazily initialized.
_client: Optional[chromadb.api.ClientAPI] = None

# Cache of collection handles, keyed by collection name, so multiple
# collections (e.g. "employment_contracts" and "labour_laws") can be
# used within the same process without one silently overwriting the
# other's cached handle.
_collections: Dict[str, Collection] = {}


def _get_collection(collection_name: str = COLLECTION_NAME) -> Collection:
    """
    Lazily initialize the ChromaDB PersistentClient and the requested
    collection (created automatically if it does not already exist),
    then return the cached collection instance for that name.

    Args:
        collection_name: Name of the ChromaDB collection to get or
            create. Defaults to COLLECTION_NAME ("employment_contracts")
            to preserve existing behavior for all current callers.

    Returns:
        The ChromaDB Collection instance for `collection_name`.

    Raises:
        RuntimeError: If the ChromaDB client or collection cannot be
            initialized (e.g. unwritable/corrupted persist directory).
            The original exception is chained for debugging.
    """
    global _client

    if _client is None:
        logger.info(
            "Initializing ChromaDB PersistentClient at '%s'...", CHROMA_PERSIST_DIR
        )
        try:
            _client = chromadb.PersistentClient(path=CHROMA_PERSIST_DIR)
        except Exception as e:
            logger.exception("Failed to initialize ChromaDB vector store.")
            raise RuntimeError(
                f"Could not initialize ChromaDB PersistentClient at "
                f"'{CHROMA_PERSIST_DIR}'."
            ) from e

    if collection_name not in _collections:
        try:
            _collections[collection_name] = _client.get_or_create_collection(
                name=collection_name
            )
        except Exception as e:
            logger.exception(
                "Failed to get/create ChromaDB collection '%s'.", collection_name
            )
            raise RuntimeError(
                f"Could not get/create collection '{collection_name}' at "
                f"'{CHROMA_PERSIST_DIR}'."
            ) from e
        logger.info(
            "ChromaDB collection '%s' ready (%d existing item(s)).",
            collection_name, _collections[collection_name].count(),
        )

    return _collections[collection_name]


def store_document_chunks(
    document_id: int,
    filename: str,
    user_id: int,
    chunks: List[str],
    embeddings: List[List[float]],
    collection_name: str = COLLECTION_NAME,
    metadata: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Store a document's chunk texts and embeddings in the vector store.

    Each chunk is stored with:
        - a unique, deterministic id: "doc{document_id}_chunk{chunk_number}"
        - the original chunk text
        - its embedding vector
        - metadata: document_id, filename, chunk_number, user_id

    IDs are deterministic per (document_id, chunk_number), so re-running
    this function for the same document safely overwrites the previous
    entries (via upsert) instead of raising a duplicate-id error or
    creating duplicate rows.

    Args:
        document_id: Primary key of the document in PostgreSQL.
        filename: Original filename of the uploaded document, stored as
            metadata for easy reference in search results.
        user_id: ID of the user who owns the document, stored as metadata
            so results can be filtered/scoped per user later.
        chunks: List of chunk text strings, in order.
        embeddings: List of embedding vectors, one per chunk, in the same
            order as `chunks`.
        collection_name: Name of the ChromaDB collection to store into.
            Defaults to COLLECTION_NAME ("employment_contracts"), so
            existing callers are unaffected.

    Returns:
        A dict summarizing the operation:
            {
                "document_id": int,
                "chunk_count": int,
                "ids": List[str],
            }
        chunk_count is 0 and ids is [] if `chunks` is empty.

    Raises:
        ValueError: If `chunks` and `embeddings` have mismatched lengths,
            or if either contains invalid elements.
        RuntimeError: If the underlying ChromaDB write fails.
    """
    if len(chunks) != len(embeddings):
        raise ValueError(
            f"chunks (len={len(chunks)}) and embeddings (len={len(embeddings)}) "
            "must be the same length."
        )

    if not chunks:
        logger.warning(
            "store_document_chunks called with no chunks for document_id=%d.",
            document_id,
        )
        return {"document_id": document_id, "chunk_count": 0, "ids": []}

    for i, chunk in enumerate(chunks):
        if not isinstance(chunk, str) or not chunk.strip():
            raise ValueError(f"chunks[{i}] must be a non-empty string.")

    for i, vector in enumerate(embeddings):
        if not isinstance(vector, list) or not vector:
            raise ValueError(f"embeddings[{i}] must be a non-empty list of floats.")

    collection = _get_collection(collection_name)

    ids: List[str] = [f"doc{document_id}_chunk{i + 1}" for i in range(len(chunks))]
    total_chunks = len(chunks)

    metadatas: List[Dict[str, Any]] = []

    for i in range(total_chunks):

        chunk_metadata = {
            "document_id": document_id,
            "filename": filename,
            "chunk_number": i + 1,
            "total_chunks": total_chunks,
            "user_id": user_id,
            "chunk_id": f"doc{document_id}_chunk{i + 1}",
        }

        # Merge any caller-supplied metadata
        if metadata:
            chunk_metadata.update(metadata)

        # Defensive metadata sanitization: ChromaDB requires str, int, float, or bool.
        for key, value in list(chunk_metadata.items()):
            if value is None:
                if key == "year":
                    fallback = 0
                elif key in ("chunk_number", "total_chunks", "document_id", "user_id"):
                    fallback = 0
                else:
                    fallback = "unknown"
                logger.warning(
                    "Metadata sanitization triggered: field '%s' was None. Applying fallback value: %r", 
                    key, fallback
                )
                chunk_metadata[key] = fallback
            elif not isinstance(value, (str, int, float, bool)):
                fallback = str(value)
                logger.warning(
                    "Metadata sanitization triggered: field '%s' of type %s is not supported by ChromaDB. Applying fallback value: %r", 
                    key, type(value).__name__, fallback
                )
                chunk_metadata[key] = fallback

        metadatas.append(chunk_metadata)

    logger.info(
        "Storing %d chunk(s) for document_id=%d (filename='%s', user_id=%d)...",
        len(chunks), document_id, filename, user_id,
    )

    try:
        # upsert (not add) so re-processing the same document_id safely
        # overwrites existing entries for matching ids instead of raising
        # a duplicate-id error.
        collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=chunks,
            metadatas=metadatas,
        )
    except Exception as e:
        logger.exception(
            "Failed to store chunks for document_id=%d in ChromaDB.", document_id
        )
        raise RuntimeError(
            f"Failed to store {len(chunks)} chunk(s) for document_id={document_id} "
            "in the vector store."
        ) from e

    logger.info(
        "Stored %d chunk(s) for document_id=%d successfully.", len(chunks), document_id
    )

    return {"document_id": document_id, "chunk_count": len(chunks), "ids": ids}


def search_similar_chunks(
    query_embedding: List[float],
    document_ids: List[int],
    top_k: int = 15,
    similarity_threshold: float = 1.0,
    collection_name: str = COLLECTION_NAME,
) -> List[Dict[str, Any]]:
    """
    Search the vector store for the chunks most similar to a query
    embedding.

    Args:
        query_embedding: The embedding vector to search against (e.g.
            produced by app.services.embedding_service.generate_embeddings
            for a single query string).
        document_ids: List of document IDs to restrict the search to.
        top_k: Maximum number of results to return. Defaults to 15.
        collection_name: Name of the ChromaDB collection to store into.
        Defaults to COLLECTION_NAME ("employment_contracts").

        metadata:
            Optional metadata to merge into every stored chunk.
            This allows specialised collections (such as labour laws)
            to store additional fields like act_name, category, year,
            and source_pdf without affecting normal document uploads.

    Returns:
        A list of result dicts, ordered from most to least similar:
            [
                {
                    "id": str,
                    "text": str,
                    "distance": float,
                    "metadata": {
                        "document_id": int,
                        "filename": str,
                        "chunk_number": int,
                        "user_id": int,
                    },
                },
                ...
            ]
        Returns an empty list if the collection is empty or
        `query_embedding` is empty.

    Raises:
        ValueError: If `top_k` is not a positive integer.
        RuntimeError: If the underlying ChromaDB query fails.
    """
    if top_k <= 0:
        raise ValueError(f"top_k must be a positive integer, got {top_k}.")

    if not query_embedding:
        logger.warning("search_similar_chunks called with empty query_embedding.")
        return []

    collection = _get_collection(collection_name)

    results_count = collection.get(
        where={"document_id": {"$in": document_ids}},
        include=[]
    )

    existing_count = len(results_count["ids"])

    if existing_count == 0:
        logger.warning(
            "No chunks found for document_ids=%s.",
            document_ids,
        )
        return []

    effective_top_k = min(top_k, existing_count)

    logger.info(
        "Searching for top %d similar chunk(s) (collection size=%d)...",
        effective_top_k, existing_count,
    )

    try:
        results = collection.query(
             query_embeddings=[query_embedding],
             n_results=effective_top_k,
             where={
                 "document_id": {"$in": document_ids},
             },
             include=["documents", "metadatas", "distances"],
        )
    except Exception as e:
        logger.exception("ChromaDB similarity search failed.")
        raise RuntimeError("Failed to search the vector store.") from e

    formatted_results = _format_query_results(results, similarity_threshold)

    logger.info(
        "Search returned %d result(s).",
        len(formatted_results),
    )

    return formatted_results


def _format_query_results(
    results: Dict[str, Any],
    similarity_threshold: float,
) -> List[Dict[str, Any]]:
    """
    Shared formatter for ChromaDB `collection.query()` output, used by
    both `search_similar_chunks()` (document-scoped) and
    `search_collection_chunks()` (whole-collection). Behavior is
    unchanged from the original inline logic in `search_similar_chunks()`.

    Filters out results beyond `similarity_threshold`, builds the
    standard result dict (id, text, distance, document_id, filename,
    chunk_number, total_chunks, user_id, metadata), and sorts by
    ascending distance (most similar first).

    Args:
        results: Raw return value of `collection.query(...)`.
        similarity_threshold: Maximum distance to include in results.

    Returns:
        List of formatted result dicts, sorted by ascending distance.
    """
    ids = results.get("ids", [[]])[0]
    documents = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0]

    formatted_results: List[Dict[str, Any]] = []

    for i in range(len(ids)):

        distance = distances[i]

        if distance > similarity_threshold:
            continue

        formatted_results.append(
            {
                "id": ids[i],
                "text": documents[i],
                "distance": distance,
                "document_id": metadatas[i]["document_id"],
                "filename": metadatas[i]["filename"],
                "chunk_number": metadatas[i]["chunk_number"],
                "total_chunks": metadatas[i]["total_chunks"],
                "user_id": metadatas[i]["user_id"],
                "metadata": metadatas[i],
            }
        )

    formatted_results.sort(
        key=lambda x: x["distance"]
    )

    return formatted_results


def search_collection_chunks(
    query_embedding: List[float],
    collection_name: str,
    top_k: int = 15,
    similarity_threshold: float = 1.0,
) -> List[Dict[str, Any]]:
    """
    Search an entire ChromaDB collection for the chunks most similar to
    a query embedding, with NO document_id scoping.

    This is the collection-wide counterpart to `search_similar_chunks()`
    (which stays document-scoped and unchanged). It exists for
    developer-owned collections such as "labour_laws", where a query
    should be matched against every ingested source, not one document.

    Does not filter by user_id or perform any authentication - callers
    (e.g. rag_service.py) remain responsible for deciding which
    collection(s) a given query is allowed to search.

    Args:
        query_embedding: The embedding vector to search against (e.g.
            produced by app.services.embedding_service.generate_embeddings
            for a single query string).
        collection_name: Name of the ChromaDB collection to search
            (e.g. "labour_laws"). Unlike `search_similar_chunks()`, this
            is required and has no default, since calling it without
            specifying a collection would silently search
            "employment_contracts" - the caller should always be
            explicit here.
        top_k: Maximum number of results to return. Defaults to 15.
        similarity_threshold: Maximum distance to include in results.
            Defaults to 0.75, matching `search_similar_chunks()`.

    Returns:
        A list of result dicts in the same shape as
        `search_similar_chunks()`:
            [
                {
                    "id": str,
                    "text": str,
                    "distance": float,
                    "document_id": int,
                    "filename": str,
                    "chunk_number": int,
                    "total_chunks": int,
                    "user_id": int,
                    "metadata": dict,  # includes act_name, category,
                                       # year, source_pdf for labour-law
                                       # chunks, since store_document_chunks
                                       # merges caller-supplied metadata in.
                },
                ...
            ]
        Returns an empty list if the collection is empty or
        `query_embedding` is empty.

    Raises:
        ValueError: If `top_k` is not a positive integer.
        RuntimeError: If the underlying ChromaDB query fails.
    """
    if top_k <= 0:
        raise ValueError(f"top_k must be a positive integer, got {top_k}.")

    if not query_embedding:
        logger.warning("search_collection_chunks called with empty query_embedding.")
        return []

    collection = _get_collection(collection_name)

    existing_count = collection.count()

    if existing_count == 0:
        logger.warning(
            "Collection '%s' is empty; nothing to search.", collection_name
        )
        return []

    effective_top_k = min(top_k, existing_count)

    logger.info(
        "Searching collection '%s' for top %d similar chunk(s) "
        "(collection size=%d)...",
        collection_name, effective_top_k, existing_count,
    )

    try:
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=effective_top_k,
            include=["documents", "metadatas", "distances"],
        )
    except Exception as e:
        logger.exception(
            "ChromaDB similarity search failed for collection '%s'.",
            collection_name,
        )
        raise RuntimeError(
            f"Failed to search the '{collection_name}' vector store collection."
        ) from e

    formatted_results = _format_query_results(results, similarity_threshold)

    logger.info(
        "Collection search on '%s' returned %d result(s).",
        collection_name, len(formatted_results),
    )

    return formatted_results

def delete_document_chunks(
    document_id: int,
    collection_name: str,
) -> Dict[str, Any]:
    """
    Delete every chunk belonging to `document_id` from `collection_name`.

    Used by app.services.labour_law_ingest_service to remove a source's
    old chunks before storing its replacement (changed-content update),
    and by delete_labour_law() (developer-only deletion). Not specific
    to labour law in any way - collection_name is always required,
    deliberately with NO default (unlike store_document_chunks(), which
    defaults to "employment_contracts"), so a caller can never delete
    from the wrong collection by omission.

    Args:
        document_id: The document_id whose chunks should be removed.
        collection_name: Name of the ChromaDB collection to delete
            from. Required - there is no default, so callers must
            always be explicit about which collection they mean.

    Returns:
        {
            "document_id": int,
            "collection_name": str,
            "deleted_count": int,
        }
        deleted_count is the number of chunk ids that existed for this
        document_id immediately before the delete call. 0 if none
        existed (a no-op, not an error).

    Raises:
        RuntimeError: If the underlying ChromaDB delete fails.
    """
    collection = _get_collection(collection_name)

    existing = collection.get(where={"document_id": document_id}, include=[])
    existing_ids = existing.get("ids", [])
    deleted_count = len(existing_ids)

    if deleted_count == 0:
        logger.info(
            "No chunks found for document_id=%d in collection '%s'; "
            "nothing to delete.",
            document_id, collection_name,
        )
        return {
            "document_id": document_id,
            "collection_name": collection_name,
            "deleted_count": 0,
        }

    try:
        collection.delete(where={"document_id": document_id})
    except Exception as e:
        logger.exception(
            "Failed to delete chunks for document_id=%d from collection '%s'.",
            document_id, collection_name,
        )
        raise RuntimeError(
            f"Failed to delete chunks for document_id={document_id} from "
            f"collection '{collection_name}'."
        ) from e

    logger.info(
        "Deleted %d chunk(s) for document_id=%d from collection '%s'.",
        deleted_count, document_id, collection_name,
    )

    return {
        "document_id": document_id,
        "collection_name": collection_name,
        "deleted_count": deleted_count,
    }