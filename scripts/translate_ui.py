import json
import os
import sys
sys.path.append(os.path.join(os.getcwd(), 'backend'))

from dotenv import load_dotenv
load_dotenv('backend/.env')

from app.services.gemini_service import generate_answer

LANGUAGES = {
    "hi": "Hindi",
    "mr": "Marathi",
    "gu": "Gujarati",
    "bn": "Bengali",
    "ta": "Tamil",
    "te": "Telugu",
    "kn": "Kannada",
    "ml": "Malayalam",
    "pa": "Punjabi"
}

en_json_path = os.path.join(os.getcwd(), 'frontend', 'src', 'i18n', 'en.json')
with open(en_json_path, 'r', encoding='utf-8') as f:
    en_data = json.load(f)

for lang_code, lang_name in LANGUAGES.items():
    output_path = os.path.join(os.getcwd(), 'frontend', 'src', 'i18n', f'{lang_code}.json')
    if os.path.exists(output_path):
        print(f"Skipping {lang_code}, file exists.")
        continue
        
    print(f"Translating to {lang_name}...")
    
    prompt = f"""
    Translate the following JSON object containing UI strings from English to {lang_name}.
    Return ONLY a valid JSON object matching the exact keys, with values translated.
    Do NOT translate technical terms like AI, Legal AI, PDF, RAG, ChromaDB.
    Keep the translation natural for UI buttons and labels.
    Return ONLY valid JSON.
    
    {json.dumps(en_data, indent=2)}
    """
    
    try:
        response = generate_answer(prompt)
        
        # Clean up response if it contains markdown formatting
        if response.startswith("```json"):
            response = response[7:]
        if response.startswith("```"):
            response = response[3:]
        if response.endswith("```"):
            response = response[:-3]
            
        translated_json = json.loads(response.strip())
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(translated_json, f, ensure_ascii=False, indent=2)
            
        print(f"Successfully generated {lang_code}.json")
    except Exception as e:
        print(f"Failed for {lang_code}: {e}")
