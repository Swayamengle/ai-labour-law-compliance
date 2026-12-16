# Repository Utility Scripts

These scripts are run from the repository root (`Legal-ai-project/`) to generate and validate frontend i18n translation files under `frontend/src/i18n/` (using `backend/.env` for Gemini API access when generating translations):

- `translate_ui.py` — Translates `frontend/src/i18n/en.json` into supported Indian languages
- `write_translations.py` / `write_full_translations.py` — Bulk translation generation helpers
- `patch_voice_translations.py` — Patches voice UI translation keys
- `validate_translations.py` — Validates i18n JSON key parity across locales
