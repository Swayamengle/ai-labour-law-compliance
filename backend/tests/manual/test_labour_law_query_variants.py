import sys
import os

# Ensure the backend directory is in the Python path so we can import 'app'
backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from app.services.query_service import generate_query_embedding
from app.services.vector_store_service import search_collection_chunks
from app.services.rag_service import LABOUR_LAW_COLLECTION_NAME

def main():
    queries = [
        "deductions from wages",
        "deductions from remuneration",
        "employer deductions from employee wages",
        "deductions for overpayments loans and advances",
        "permissible deductions from wages under Indian labour law",
        "The employer may deduct amounts owed by an employee from wages",
        "deductions from wages subject to applicable law"
    ]
    
    top_k = 15
    summary_rows = []
    
    print("=" * 80)
    print("LABOUR LAW QUERY VARIANTS TEST")
    print("=" * 80)
    print(f"Collection: {LABOUR_LAW_COLLECTION_NAME}")
    print(f"TOP_K: {top_k}\n")
    
    for query_idx, query in enumerate(queries, start=1):
        print("*" * 80)
        print(f"TEST {query_idx}: {query}")
        print("*" * 80)
        
        query_embedding = generate_query_embedding(query)
        results = search_collection_chunks(
            query_embedding=query_embedding,
            collection_name=LABOUR_LAW_COLLECTION_NAME,
            top_k=top_k,
        )
        
        found_clause = None
        
        if not results:
            print("No results returned.\n")
            summary_rows.append((query, "NO", "N/A", "N/A", "N/A", "N/A"))
            continue
            
        for i, res in enumerate(results):
            rank = i + 1
            distance = res.get("distance", 0.0)
            cosine_sim = 1.0 - (distance / 2.0)
            
            metadata = res.get("metadata", {})
            source_pdf = metadata.get("source_pdf", res.get("filename", "Unknown"))
            act_name = metadata.get("act_name", "Unknown Act")
            category = metadata.get("category", "Unknown")
            year = metadata.get("year", "Unknown")
            chunk_number = res.get("chunk_number", "Unknown")
            text = res.get("text", "")
            
            text_lower = text.lower()
            
            # Identify relevant Code on Wages provision about deductions
            # Look for an act mentioning "wages" and text mentioning "deduct"
            is_relevant = ("wage" in act_name.lower() or "wages" in source_pdf.lower()) and "deduct" in text_lower
            
            if is_relevant and not found_clause:
                found_clause = {
                    "rank": rank,
                    "distance": distance,
                    "cosine_sim": cosine_sim,
                    "source_pdf": source_pdf,
                    "chunk": chunk_number
                }
                    
            print(f"--- RANK {rank} ---")
            print(f"Distance: {distance:.4f} | Cosine: {cosine_sim:.4f}")
            print(f"Source PDF: {source_pdf} | Act: {act_name} | Year: {year}")
            print(f"Category: {category} | Chunk: {chunk_number}")
            print(f"Text:\n{text}\n")
            
        if found_clause:
            summary_rows.append((
                query,
                "YES",
                str(found_clause["rank"]),
                f"{found_clause['distance']:.4f}",
                f"{found_clause['cosine_sim']:.4f}",
                f"{found_clause['source_pdf']} (Ch {found_clause['chunk']})"
            ))
            print(f">>> Relevant Code on Wages provision found at Rank {found_clause['rank']}\n")
        else:
            summary_rows.append((query, "NO", "N/A", "N/A", "N/A", "N/A"))
            print(">>> Relevant Code on Wages provision NOT found in top 15\n")

    print("=" * 140)
    print("SUMMARY TABLE")
    print("=" * 140)
    print(f"{'Query':<65} | {'Found?':<6} | {'Rank':<4} | {'Distance':<8} | {'Cosine':<6} | {'Source PDF'}")
    print("-" * 140)
    for row in summary_rows:
        print(f"{row[0]:<65} | {row[1]:<6} | {row[2]:<4} | {row[3]:<8} | {row[4]:<6} | {row[5]}")

if __name__ == "__main__":
    main()
