import json
import os
import sys

SUPPORTED_LANGUAGES = ["en", "hi", "mr", "gu", "bn", "ta", "te", "kn", "ml", "pa"]

def load_json(path):
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)

def validate_translations():
    i18n_dir = os.path.join(os.getcwd(), 'frontend', 'src', 'i18n')
    
    # 1. Detect invalid language codes
    found_files = [f for f in os.listdir(i18n_dir) if f.endswith('.json')]
    found_langs = [f.replace('.json', '') for f in found_files]
    
    invalid_langs = set(found_langs) - set(SUPPORTED_LANGUAGES)
    if invalid_langs:
        print(f"Error: Found invalid language files: {invalid_langs}")
        sys.exit(1)
        
    en_path = os.path.join(i18n_dir, 'en.json')
    try:
        en_dict = load_json(en_path)
    except Exception as e:
        print(f"Error loading en.json: {e}")
        sys.exit(1)
        
    en_keys = set(en_dict.keys())
    
    # Track stats
    coverage = {}
    has_errors = False
    
    for lang in SUPPORTED_LANGUAGES:
        path = os.path.join(i18n_dir, f"{lang}.json")
        if not os.path.exists(path):
            print(f"Error: Missing language file: {lang}.json")
            coverage[lang] = 0
            has_errors = True
            continue
            
        try:
            lang_dict = load_json(path)
        except Exception as e:
            print(f"Error loading {lang}.json: {e}")
            has_errors = True
            continue
            
        lang_keys = set(lang_dict.keys())
        
        missing_keys = en_keys - lang_keys
        extra_keys = lang_keys - en_keys
        
        empty_translations = [k for k, v in lang_dict.items() if not v or str(v).strip() == '']
        
        if missing_keys:
            print(f"[{lang}] Missing keys: {len(missing_keys)} -> {missing_keys}")
            has_errors = True
        
        if extra_keys:
            print(f"[{lang}] Extra keys not in English: {len(extra_keys)} -> {extra_keys}")
            has_errors = True
            
        if empty_translations:
            print(f"[{lang}] Empty translations: {len(empty_translations)} -> {empty_translations}")
            has_errors = True
            
        valid_keys = len(en_keys) - len(missing_keys) - len(empty_translations)
        coverage[lang] = (valid_keys / len(en_keys)) * 100 if en_keys else 0

    print("\n--- Translation Coverage Report ---")
    for lang in SUPPORTED_LANGUAGES:
        # Note: Duplicate keys in JSON are implicitly overridden by json.load, 
        # so they wouldn't easily be detected without custom parsing, 
        # but we are generating JSONs cleanly from Python dictionaries where keys are unique.
        print(f"{lang.title()}: {coverage.get(lang, 0):.0f}%")
        
    if has_errors:
        print("\nValidation failed with errors.")
        sys.exit(1)
    else:
        print("\nValidation passed. All translations 100% complete.")

if __name__ == '__main__':
    validate_translations()
