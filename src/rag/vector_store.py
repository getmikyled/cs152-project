from pathlib import Path
from src.config.settings import AppSettings, validate_ollama_settings
import chromadb

COLLECTION_NAME = "lecture_document_chunks"
LEGACY_COLLECTION_NAME = "claim_document_chunks"

# Create embedding client
def create_embedding_client(settings: AppSettings):
    from langchain_ollama import OllamaEmbeddings

    return OllamaEmbeddings(
        model=settings.embedding_model,
        base_url=settings.ollama_base_url,
    )

# Create or load a persistent chroma db collection
def create_chroma_collection(processed_dir: Path, embedding_model: str):
    vector_store_dir = processed_dir / "vector_store"
    vector_store_dir.mkdir(parents=True, exist_ok=True)

    client = chromadb.PersistentClient(path=str(vector_store_dir))
    collection_name = COLLECTION_NAME
    try:
        existing = client.get_collection(name=COLLECTION_NAME)
    except Exception:
        existing = None

    if existing is None:
        try:
            existing = client.get_collection(name=LEGACY_COLLECTION_NAME)
            collection_name = LEGACY_COLLECTION_NAME
        except Exception:
            existing = None

    if existing is not None:
        stored_model = (existing.metadata or {}).get("embedding_model")
        if stored_model != embedding_model:
            client.delete_collection(name=collection_name)
            collection_name = COLLECTION_NAME
            print(f"Rebuilding vector store for embedding model {embedding_model}.")

    return client.get_or_create_collection(
        name=collection_name,
        metadata={"hnsw:space": "cosine", "embedding_model": embedding_model},
    )

# Build chunk metadata
def build_chunk_metadata(chunk: dict) -> dict:
    return {
        "document_id": chunk.get("document_id") or chunk.get("claim_id"),
        "chunk_index": chunk["chunk_index"],
        "source_file": chunk["source_file"],
        "text_length": chunk.get("text_length", len(chunk["text"]))
    }

# Getting Existing Vector Ids
def get_existing_vector_ids(collection, chunk_ids: list[str]) -> set[str]:
    if not chunk_ids:
        return set()
    existing_items = collection.get(ids=chunk_ids, include=[])
    return set(existing_items.get("ids", []))

# Check whether every expected chunk id already exists in the vector store
def vector_store_has_all_chunks(collection, chunk_ids: list[str]) -> bool:
    existing_ids = get_existing_vector_ids(collection=collection, chunk_ids=chunk_ids)
    return set(chunk_ids).issubset(existing_ids)

# Create embeddings for loaded chunks and save them into chroma db
def build_vector_store(settings: AppSettings, chunks: list[dict]) -> bool:
    if not chunks:
        print("No chunks available for vector store creation")
        return False

    if not validate_ollama_settings(settings):
        print("Ollama is not running. Start it, then run the pipeline again.")
        return False

    collection = create_chroma_collection(
        settings.processed_data_dir,
        settings.embedding_model,
    )

    # Extract Ids
    ids = [chunk["chunk_id"] for chunk in chunks]

    if vector_store_has_all_chunks(collection=collection, chunk_ids=ids):
        print(f"Skipping vector store rebuild. {len(ids)} chunks already indexed.")
        return False

    embedding_client = create_embedding_client(settings)
    texts = [chunk["text"] for chunk in chunks]
    metadatas = [build_chunk_metadata(chunk) for chunk in chunks]
    embeddings = embedding_client.embed_documents(texts)

    collection.upsert(
        ids=ids,
        documents=texts,
        metadatas=metadatas,
        embeddings=embeddings
    )

    print(f"Vector store updated with {len(ids)} chunks.")
    return True

def delete_document_vectors(settings: AppSettings, document_id: str) -> None:
    collection = create_chroma_collection(
        settings.processed_data_dir,
        settings.embedding_model,
    )
    stored = collection.get(include=["metadatas"])
    ids = stored.get("ids") or []
    metadatas = stored.get("metadatas") or []
    remove_ids = []

    for chunk_id, metadata in zip(ids, metadatas):
        metadata = metadata or {}
        stored_id = metadata.get("document_id") or metadata.get("claim_id")
        if stored_id == document_id or str(chunk_id).startswith(f"{document_id}_chunk_"):
            remove_ids.append(chunk_id)

    if remove_ids:
        collection.delete(ids=remove_ids)
        print(f"Removed {len(remove_ids)} vector chunks for {document_id}.")


# Searching Vector Store
def search_vector_store(
    settings: AppSettings,
    query: str,
    top_k: int = 3,
) -> list[dict]:

    if not validate_ollama_settings(settings):
        print("Ollama is not running. Start it, then run the pipeline again.")
        return []

    embedding_client = create_embedding_client(settings)
    collection = create_chroma_collection(
        settings.processed_data_dir,
        settings.embedding_model,
    )
    query_embedding = embedding_client.embed_query(query)

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        include=["documents", "metadatas", "distances"]
    )

    retrieved_chunks = []
    ids = results.get("ids", [[]])[0]
    documents = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0]

    for chunk_id, document, metadata, distance in zip(
            ids,
            documents,
            metadatas,
            distances
    ):
        retrieved_chunks.append(
            {
                "chunk_id": chunk_id,
                "text": document,
                "metadata": metadata,
                "distance": distance
            }
        )

    return retrieved_chunks

# Print search results
def print_search_results(query: str, results: list[dict]) -> None:
    if not results:
        print("No search results found")
        return

    print(f"Search query: {query}")

    for index, result in enumerate(results, start=1):
        metadata = result["metadata"]
        preview = result["text"][:300].replace("\n", " ")

        print(f"\nResult {index}")
        print(f"Chunk ID: {result['chunk_id']}")
        print(f"Document ID: {metadata.get('document_id') or metadata.get('claim_id')}")
        print(f"Source file: {metadata.get('source_file')}")
        print(f"Chunk index: {metadata.get('chunk_index')}")
        print(f"Cosine distance: {result['distance']}")
        print(f"Preview: {preview}...")
