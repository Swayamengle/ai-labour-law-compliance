import sys
import os
sys.path.append(os.path.join(os.getcwd(), 'backend'))

from dotenv import load_dotenv
load_dotenv('backend/.env')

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
