import json
import os

voice_translations = {
  "en": {
    "voice.unsupported": "Voice input is not supported in this browser.",
    "voice.ttsUnsupported": "Text-to-speech is not supported in this browser.",
    "voice.ttsNoVoice": "Voice playback is unavailable for this language on this device.",
    "voice.micDenied": "Microphone access was denied.",
    "voice.micError": "An error occurred with voice recognition."
  },
  "hi": {
    "voice.unsupported": "इस ब्राउज़र में वॉयस इनपुट समर्थित नहीं है।",
    "voice.ttsUnsupported": "इस ब्राउज़र में टेक्स्ट-टू-स्पीच समर्थित नहीं है।",
    "voice.ttsNoVoice": "इस डिवाइस पर इस भाषा के लिए वॉयस प्लेबैक उपलब्ध नहीं है।",
    "voice.micDenied": "माइक्रोफ़ोन एक्सेस अस्वीकृत कर दिया गया।",
    "voice.micError": "वॉयस रिकग्निशन के साथ एक त्रुटि हुई।"
  },
  "mr": {
    "voice.unsupported": "या ब्राउझरमध्ये व्हॉइस इनपुट समर्थित नाही.",
    "voice.ttsUnsupported": "या ब्राउझरमध्ये टेक्स्ट-टू-स्पीच समर्थित नाही.",
    "voice.ttsNoVoice": "या डिव्हाइसवर या भाषेसाठी व्हॉइस प्लेबॅक अनुपलब्ध आहे.",
    "voice.micDenied": "मायक्रोफोन प्रवेश नाकारला गेला.",
    "voice.micError": "व्हॉइस रेकग्निशनमध्ये त्रुटी आली."
  },
  "gu": {
    "voice.unsupported": "આ બ્રાઉઝરમાં વૉઇસ ઇનપુટ સપોર્ટેડ નથી.",
    "voice.ttsUnsupported": "આ બ્રાઉઝરમાં ટેક્સ્ટ-ટુ-સ્પીચ સપોર્ટેડ નથી.",
    "voice.ttsNoVoice": "આ ઉપકરણ પર આ ભાષા માટે વૉઇસ પ્લેબૅક અનુપલબ્ધ છે.",
    "voice.micDenied": "માઇક્રોફોનની ઍક્સેસ નકારવામાં આવી હતી.",
    "voice.micError": "વૉઇસ રેકગ્નિશન સાથે ભૂલ આવી."
  },
  "bn": {
    "voice.unsupported": "এই ব্রাউজারে ভয়েস ইনপুট সমর্থিত নয়।",
    "voice.ttsUnsupported": "এই ব্রাউজারে টেক্সট-টু-স্পিচ সমর্থিত নয়।",
    "voice.ttsNoVoice": "এই ডিভাইসে এই ভাষার জন্য ভয়েস প্লেব্যাক অনুপলব্ধ।",
    "voice.micDenied": "মাইক্রোফোন অ্যাক্সেস অস্বীকার করা হয়েছে।",
    "voice.micError": "ভয়েস রিকগনিশনে একটি ত্রুটি ঘটেছে।"
  },
  "ta": {
    "voice.unsupported": "இந்த உலாவியில் குரல் உள்ளீடு ஆதரிக்கப்படவில்லை.",
    "voice.ttsUnsupported": "இந்த உலாவியில் உரையிலிருந்து பேச்சு ஆதரிக்கப்படவில்லை.",
    "voice.ttsNoVoice": "இந்தச் சாதனத்தில் இந்த மொழிக்கு குரல் பின்னணி கிடைக்கவில்லை.",
    "voice.micDenied": "மைக்ரோஃபோன் அணுகல் மறுக்கப்பட்டது.",
    "voice.micError": "குரல் அங்கீகாரத்தில் பிழை ஏற்பட்டது."
  },
  "te": {
    "voice.unsupported": "ఈ బ్రౌజర్‌లో వాయిస్ ఇన్‌పుట్ మద్దతు లేదు.",
    "voice.ttsUnsupported": "ఈ బ్రౌజర్‌లో టెక్స్ట్-టు-స్పీచ్ మద్దతు లేదు.",
    "voice.ttsNoVoice": "ఈ పరికరంలో ఈ భాషకు వాయిస్ ప్లేబ్యాక్ అందుబాటులో లేదు.",
    "voice.micDenied": "మైక్రోఫోన్ యాక్సెస్ తిరస్కరించబడింది.",
    "voice.micError": "వాయిస్ గుర్తింపుతో లోపం ఏర్పడింది."
  },
  "kn": {
    "voice.unsupported": "ಈ ಬ್ರೌಸರ್‌ನಲ್ಲಿ ಧ್ವನಿ ಇನ್‌ಪುಟ್ ಬೆಂಬಲಿತವಾಗಿಲ್ಲ.",
    "voice.ttsUnsupported": "ಈ ಬ್ರೌಸರ್‌ನಲ್ಲಿ ಪಠ್ಯದಿಂದ ಭಾಷಣ ಬೆಂಬಲಿತವಾಗಿಲ್ಲ.",
    "voice.ttsNoVoice": "ಈ ಸಾಧನದಲ್ಲಿ ಈ ಭಾಷೆಗೆ ಧ್ವನಿ ಪ್ಲೇಬ್ಯಾಕ್ ಲಭ್ಯವಿಲ್ಲ.",
    "voice.micDenied": "ಮೈಕ್ರೊಫೋನ್ ಪ್ರವೇಶವನ್ನು ನಿರಾಕರಿಸಲಾಗಿದೆ.",
    "voice.micError": "ಧ್ವನಿ ಗುರುತಿಸುವಿಕೆಯೊಂದಿಗೆ ದೋಷ ಸಂಭವಿಸಿದೆ."
  },
  "ml": {
    "voice.unsupported": "ഈ ബ്രൗസറിൽ വോയ്‌സ് ഇൻപുട്ട് പിന്തുണയ്ക്കുന്നില്ല.",
    "voice.ttsUnsupported": "ഈ ബ്രൗസറിൽ ടെക്‌സ്‌റ്റ്-ടു-സ്പീച്ച് പിന്തുണയ്ക്കുന്നില്ല.",
    "voice.ttsNoVoice": "ഈ ഉപകരണത്തിൽ ഈ ഭാഷയ്‌ക്ക് വോയ്‌സ് പ്ലേബാക്ക് ലഭ്യമല്ല.",
    "voice.micDenied": "മൈക്രോഫോൺ ആക്സസ് നിഷേധിച്ചു.",
    "voice.micError": "വോയ്‌സ് റെക്കഗ്നിഷനിൽ ഒരു പിശക് സംഭവിച്ചു."
  },
  "pa": {
    "voice.unsupported": "ਇਸ ਬ੍ਰਾਊਜ਼ਰ ਵਿੱਚ ਵੌਇਸ ਇਨਪੁਟ ਸਮਰਥਿਤ ਨਹੀਂ ਹੈ।",
    "voice.ttsUnsupported": "ਇਸ ਬ੍ਰਾਊਜ਼ਰ ਵਿੱਚ ਟੈਕਸਟ-ਟੂ-ਸਪੀਚ ਸਮਰਥਿਤ ਨਹੀਂ ਹੈ।",
    "voice.ttsNoVoice": "ਇਸ ਡਿਵਾਈਸ 'ਤੇ ਇਸ ਭਾਸ਼ਾ ਲਈ ਵੌਇਸ ਪਲੇਬੈਕ ਉਪਲਬਧ ਨਹੀਂ ਹੈ।",
    "voice.micDenied": "ਮਾਈਕ੍ਰੋਫੋਨ ਪਹੁੰਚ ਤੋਂ ਇਨਕਾਰ ਕੀਤਾ ਗਿਆ ਸੀ।",
    "voice.micError": "ਵੌਇਸ ਰਿਕੋਗਨਿਸ਼ਨ ਵਿੱਚ ਇੱਕ ਤਰੁੱਟੀ ਆਈ।"
  }
}

base_dir = os.path.join(os.getcwd(), 'frontend', 'src', 'i18n')

for lang, new_keys in voice_translations.items():
    path = os.path.join(base_dir, f"{lang}.json")
    if os.path.exists(path):
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        data.update(new_keys)
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"Updated {lang}.json with voice translations")

