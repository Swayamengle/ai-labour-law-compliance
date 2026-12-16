import sys
import os

# Ensure the backend directory is in the Python path so we can import 'app'
backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from app.services.query_service import generate_query_embedding
from app.services.vector_store_service import search_similar_chunks
from app.services.rag_service import TOP_K

def main():
    query = "My contract allows deductions from salary for absence. Is this compliant with the Code on Wages?"
    document_id = 78
    
    print("=" * 60)
    print("CONTRACT RETRIEVAL TEST")
    print("=" * 60)
    print(f"\nQuery:\n{query}\n")
    print(f"Document ID: {document_id}")
    
    print("Generating query embedding...")
    query_embedding = generate_query_embedding(query)
    
    print(f"Searching 'employment_contracts' with top_k={TOP_K}...")
    
    # We call search_similar_chunks exactly as it is called in rag_service.py
    # This uses the default similarity_threshold=0.75 and collection_name="employment_contracts"
    results = search_similar_chunks(
        query_embedding=query_embedding,
        document_id=document_id,
        top_k=TOP_K,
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
        doc_id = res.get("document_id", "Unknown")
        filename = res.get("filename", "Unknown")
        chunk_number = res.get("chunk_number", "Unknown")
        text = res.get("text", "")
        
        print("-" * 60)
        print(f"RESULT {rank}")
        print("-" * 60)
        print(f"Distance: {distance:.4f}")
        print(f"Cosine similarity: {cosine_sim:.4f}")
        print(f"Document ID: {doc_id}")
        print(f"Filename: {filename}")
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
