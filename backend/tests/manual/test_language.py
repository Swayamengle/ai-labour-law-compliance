import sys
import os
BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from dotenv import load_dotenv
load_dotenv(os.path.join(BACKEND_DIR, '.env'))

from app.services.rag_service import append_language_instruction
from app.services.gemini_service import generate_answer

prompt = 'What is the Payment of Gratuity Act, 1972 Section 4?'

for lang in ['hi', 'mr', 'gu', 'en']:
    print(f'\n--- Testing {lang} ---')
    full_prompt = append_language_instruction(prompt, lang)
    print(full_prompt)
    try:
        ans = generate_answer(full_prompt)
        print('\nAnswer:')
        print(ans)
    except Exception as e:
        print(e)
