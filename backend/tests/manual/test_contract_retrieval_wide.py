import sys
import os

# Ensure the backend directory is in the Python path so we can import 'app'
backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from app.services.query_service import generate_query_embedding
from app.services.vector_store_service import search_similar_chunks

def main():
    query = "My contract allows deductions from salary for absence. Is this compliant with the Code on Wages?"
    document_id = 78
    top_k = 20
    
    print("=" * 60)
    print(f"WIDE CONTRACT RETRIEVAL TEST (TOP_K={top_k})")
    print("=" * 60)
    print(f"\nQuery:\n{query}\n")
    print(f"Document ID: {document_id}")
    
    print("Generating query embedding...")
    query_embedding = generate_query_embedding(query)
    
    print(f"Searching 'employment_contracts' with top_k={top_k}...")
    
    results = search_similar_chunks(
        query_embedding=query_embedding,
        document_id=document_id,
        top_k=top_k,
    )
    
    if not results:
        print("\nNo results returned.")
        return
        
    found_clause = None
    
    for i, res in enumerate(results):
        rank = i + 1
        distance = res.get("distance", 0.0)
        
        # Calculate Cosine Similarity
        cosine_sim = 1.0 - (distance / 2.0)
        
        filename = res.get("filename", "Unknown")
        chunk_number = res.get("chunk_number", "Unknown")
        text = res.get("text", "")
        
        text_lower = text.lower()
        
        # Attempt to identify the specific Clause 17 / Deductions chunk
        if "deduction" in text_lower and "17" in text_lower:
            if not found_clause:
                found_clause = {
                    "rank": rank,
                    "distance": distance,
                    "cosine_sim": cosine_sim,
                    "chunk": chunk_number
                }
            
        print("-" * 60)
        print(f"RESULT {rank}")
        print("-" * 60)
        print(f"Distance: {distance:.4f}")
        print(f"Cosine similarity: {cosine_sim:.4f}")
        print(f"Filename: {filename}")
        print(f"Chunk: {chunk_number}")
        print("Text:")
        print(f"{text}")
        print()
        
    print("=" * 60)
    print("SUMMARY")
    print("=" * 60)
    
    if found_clause:
        print("1. Deductions Clause (Clause 17) Found? YES")
        print(f"2. Its Rank: {found_clause['rank']}")
        print(f"3. Its Distance: {found_clause['distance']:.4f}")
        print(f"4. Its Cosine similarity: {found_clause['cosine_sim']:.4f}")
    else:
        print("1. Deductions Clause (Clause 17) Found? NO (Not in the top 20)")
        print("2. Its Rank: N/A")
        print("3. Its Distance: N/A")
        print("4. Its Cosine similarity: N/A")
        
    print("\n5. Top 5 Results Overview:")
    for i, res in enumerate(results[:5]):
        rank = i + 1
        distance = res.get("distance", 0.0)
        chunk_number = res.get("chunk_number", "Unknown")
        print(f"   Rank {rank} | Chunk {chunk_number} | Distance {distance:.4f}")

if __name__ == "__main__":
    main()
