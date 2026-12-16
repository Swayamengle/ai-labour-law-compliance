import sys
import os

# Ensure the backend directory is in the Python path so we can import 'app'
backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from app.services.query_service import generate_query_embedding
from app.services.vector_store_service import search_collection_chunks
from app.services.rag_service import LABOUR_LAW_COLLECTION_NAME, LABOUR_LAW_TOP_K

def main():
    query = "My contract allows deductions from salary for absence. Is this compliant with the Code on Wages?"
    
    print("=" * 60)
    print("RETRIEVAL TEST")
    print("=" * 60)
    print(f"\nQuery:\n{query}\n")
    
    print("Generating query embedding...")
    query_embedding = generate_query_embedding(query)
    
    print(f"Searching ChromaDB collection '{LABOUR_LAW_COLLECTION_NAME}' with top_k={LABOUR_LAW_TOP_K}...")
    
    # We call search_collection_chunks exactly as it is called in rag_service.py
    # This uses the default similarity_threshold in vector_store_service.py
    results = search_collection_chunks(
        query_embedding=query_embedding,
        collection_name=LABOUR_LAW_COLLECTION_NAME,
        top_k=LABOUR_LAW_TOP_K,
    )
    
    if not results:
        print("\nNo results returned.")
        return
        
    for i, res in enumerate(results):
        rank = i + 1
        distance = res.get("distance", 0.0)
        
        # Calculate Cosine Similarity from Squared L2 Distance:
        # Squared L2 = 2 - 2 * Cosine_Similarity
        # Cosine_Similarity = 1 - (Squared L2 / 2)
        cosine_sim = 1.0 - (distance / 2.0)
        
        metadata = res.get("metadata", {})
        source_pdf = metadata.get("source_pdf", res.get("filename", "Unknown"))
        act_name = metadata.get("act_name", "Unknown Act")
        category = metadata.get("category", "Unknown")
        year = metadata.get("year", "Unknown")
        chunk_number = res.get("chunk_number", "Unknown")
        text = res.get("text", "")
        
        print("-" * 60)
        print(f"RESULT {rank}")
        print("-" * 60)
        print(f"Distance: {distance:.4f}")
        print(f"Cosine similarity: {cosine_sim:.4f}")
        print(f"Source PDF: {source_pdf}")
        print(f"Act: {act_name}")
        print(f"Category: {category}")
        print(f"Year: {year}")
        print(f"Chunk: {chunk_number}")
        print("Text:")
        print(f"{text}")
        print()
        
    print("=" * 60)
    print("SUMMARY")
    print("=" * 60)
    
    distances = [res.get("distance", 0.0) for res in results]
    cosine_sims = [1.0 - (d / 2.0) for d in distances]
    
    print(f"- Number of results returned: {len(results)}")
    print(f"- Closest distance: {min(distances):.4f}")
    print(f"- Farthest distance: {max(distances):.4f}")
    print(f"- Closest cosine similarity: {max(cosine_sims):.4f}")
    print(f"- Farthest cosine similarity: {min(cosine_sims):.4f}")

if __name__ == "__main__":
    main()
