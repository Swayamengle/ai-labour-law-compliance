import sys
import os

# Ensure the backend directory is in the Python path so we can import 'app'
backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from app.services.query_service import generate_query_embedding
from app.services.vector_store_service import search_similar_chunks

def main():
    queries = [
        "deductions",
        "deductions from remuneration",
        "amounts deducted from salary or remuneration",
        "The Employee authorises the Company to deduct",
        "deductions from salary"
    ]
    
    document_id = 78
    top_k = 10
    
    summary_rows = []
    
    print("=" * 80)
    print("CONTRACT QUERY VARIANTS TEST")
    print("=" * 80)
    print(f"Document ID: {document_id}")
    print(f"TOP_K: {top_k}\n")
    
    for query_idx, query in enumerate(queries, start=1):
        print("*" * 80)
        print(f"TEST {query_idx}: {query}")
        print("*" * 80)
        
        query_embedding = generate_query_embedding(query)
        results = search_similar_chunks(
            query_embedding=query_embedding,
            document_id=document_id,
            top_k=top_k,
        )
        
        found_clause = None
        
        if not results:
            print("No results returned.\n")
            summary_rows.append((query, "NO", "N/A", "N/A", "N/A"))
            continue
            
        for i, res in enumerate(results):
            rank = i + 1
            distance = res.get("distance", 0.0)
            cosine_sim = 1.0 - (distance / 2.0)
            chunk_number = res.get("chunk_number", "Unknown")
            text = res.get("text", "")
            
            text_lower = text.lower()
            # Attempt to identify the specific Clause 17 / Deductions chunk
            if "deduction" in text_lower and "17" in text_lower:
                if not found_clause:
                    found_clause = {
                        "rank": rank,
                        "distance": distance,
                        "cosine_sim": cosine_sim
                    }
                    
            print(f"--- RANK {rank} ---")
            print(f"Distance: {distance:.4f} | Cosine: {cosine_sim:.4f} | Chunk: {chunk_number}")
            print(f"Text:\n{text}\n")
            
        if found_clause:
            summary_rows.append((
                query,
                "YES",
                str(found_clause["rank"]),
                f"{found_clause['distance']:.4f}",
                f"{found_clause['cosine_sim']:.4f}"
            ))
            print(f">>> Clause 17 Found at Rank {found_clause['rank']}\n")
        else:
            summary_rows.append((query, "NO", "N/A", "N/A", "N/A"))
            print(">>> Clause 17 NOT Found in top 10\n")

    print("=" * 80)
    print("SUMMARY TABLE")
    print("=" * 80)
    print(f"{'Query':<50} | {'Found?':<6} | {'Rank':<4} | {'Distance':<8} | {'Cosine'}")
    print("-" * 80)
    for row in summary_rows:
        print(f"{row[0]:<50} | {row[1]:<6} | {row[2]:<4} | {row[3]:<8} | {row[4]}")
        
if __name__ == "__main__":
    main()
