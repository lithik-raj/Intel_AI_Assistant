from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import Counter
import html
import ipaddress
import json
import math
import os
import re
import socket
import urllib.parse
import xml.etree.ElementTree as ET

import requests
from flask import Flask, Response, jsonify, render_template, request, session

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, "templates"),
    static_folder=os.path.join(BASE_DIR, "static"),
)
app.secret_key = os.environ.get(
    "FLASK_SECRET_KEY", "intel-ai-assistant-vercel-session-2026"
)

API_KEY = os.environ.get("OPENROUTER_API_KEY", "")

HF_LLM_ENDPOINTS = [
    "https://huggingface-projects-llama-3-2-3b-instruct.hf.space",
    "https://huggingface-projects-gemma-2-2b-it.hf.space",
]

OSM_HEADERS = {
    "User-Agent": "IntelAIAssistant/2.0 (https://intel-ai-assistant.vercel.app)"
}
BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    )
}

SUPPORTED_LANGUAGES = {
    "auto": {"label": "Auto-Detect", "native": "Auto", "bcp47": "en-IN", "tts": "en"},
    "en": {"label": "English", "native": "English", "bcp47": "en-IN", "tts": "en"},
    "ta": {"label": "Tamil / தமிழ்", "native": "தமிழ்", "bcp47": "ta-IN", "tts": "ta"},
    "hi": {"label": "Hindi / हिन्दी", "native": "हिन्दी", "bcp47": "hi-IN", "tts": "hi"},
    "ml": {"label": "Malayalam / മലയാളம்", "native": "മലയാളം", "bcp47": "ml-IN", "tts": "ml"},
    "kn": {"label": "Kannada / ಕನ್ನಡ", "native": "ಕನ್ನಡ", "bcp47": "kn-IN", "tts": "kn"},
}

LANGUAGE_NAME_ENGLISH = {
    "en": "English",
    "ta": "Tamil (தமிழ் script)",
    "hi": "Hindi (हिन्दी Devanagari script)",
    "ml": "Malayalam (മലയാളം script)",
    "kn": "Kannada (ಕನ್ನಡ script)",
}

GREETING_WORDS = {
    "hi", "hello", "hey", "greetings", "good morning", "good afternoon",
    "good evening", "thanks", "thank you", "ok", "okay", "cool", "sure",
}

STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "but", "by", "can", "could",
    "did", "do", "does", "explain", "for", "from", "get", "give", "had",
    "has", "have", "help", "how", "i", "if", "in", "into", "is", "it",
    "its", "just", "know", "like", "make", "me", "more", "my", "need",
    "of", "on", "or", "our", "please", "provide", "show", "so", "some", "tell",
    "that", "the", "their", "them", "then", "there", "these", "they",
    "this", "to", "us", "use", "using", "want", "was", "we", "what",
    "when", "where", "which", "who", "why", "will", "with", "would", "you", "your",
    "image", "photo", "picture", "pic", "pics", "generate", "create", "draw",
}

GENERIC_PLACE_WORDS = {
    "hotel", "restaurant", "cafe", "resort", "lodge", "inn", "bar", "pub",
    "temple", "church", "mosque", "station", "metro", "airport", "mall",
    "hospital", "college", "university", "institute", "park", "beach",
    "tower", "palace", "fort", "bridge", "museum", "monument", "stadium",
    "street", "road", "lane", "avenue", "area", "place", "location", "map",
    "landmark", "building", "city", "town", "village", "office", "campus",
    "theatre", "cinema", "shop", "store", "market", "center", "centre",
}

ACRONYM_MAP = {
    "ai": "AI",
    "ml": "ML",
    "npu": "NPU",
    "cpu": "CPU",
    "gpu": "GPU",
    "api": "API",
    "llm": "LLM",
    "llms": "LLMs",
    "sql": "SQL",
    "css": "CSS",
    "html": "HTML",
    "json": "JSON",
    "http": "HTTP",
    "https": "HTTPS",
    "jwt": "JWT",
    "oauth": "OAuth",
    "rag": "RAG",
    "cnn": "CNN",
    "ui": "UI",
    "ux": "UX",
    "sdk": "SDK",
    "cli": "CLI",
    "ide": "IDE",
    "nlp": "NLP",
    "cv": "CV",
    "x86": "x86",
    "cors": "CORS",
    "wsl": "WSL",
    "os": "OS",
    "io": "I/O",
    "cicd": "CI/CD",
}

TOPIC_RULES = [
    ("Intel Core & NPU Architecture", [], ["core ultra", "npu", "neural processing", "lunar lake", "arrow lake", "meteor lake", "openvino"], 1, 10),
    ("Intel Xeon Server CPUs", [], ["xeon", "server cpu", "granite rapids", "emerald rapids", "data center"], 1, 9),
    ("Intel Arc GPU & Graphics", [], ["intel arc", "xess", "arc gpu", "ray tracing"], 1, 9),
    ("Intel Processor Architecture", [], ["intel", "processor", "microarchitecture", "hyper-threading", "x86", "cpu cache"], 1, 4),
    ("Python Flask Debugging", ["flask"], ["debug", "debugging", "bug", "traceback", "error", "exception", "session", "cookie", "cors", "werkzeug", "500", "404", "fix"], 1, 10),
    ("Python Flask Web API", ["flask"], ["flask", "jinja", "blueprint", "route", "render_template"], 1, 6),
    ("Python FastAPI Backend", [], ["fastapi", "uvicorn", "pydantic", "asgi", "starlette"], 1, 7),
    ("Python Data Engineering", ["python", "pandas", "numpy"], ["pandas", "numpy", "dataframe", "matplotlib", "etl", "csv"], 1, 6),
    ("Python Software Engineering", [], ["python", "pip", "virtualenv", "pytest", "asyncio"], 1, 3),
    ("LLM & Transformer Architecture", [], ["transformer", "self-attention", "attention", "llm", "gpt", "fine-tuning", "rag", "embedding", "tokenization", "huggingface"], 1, 6),
    ("Deep Learning & Neural Nets", [], ["pytorch", "tensorflow", "neural network", "backpropagation", "gradient descent", "deep learning", "cnn", "convolutional"], 1, 5),
    ("Machine Learning Modeling", [], ["machine learning", "scikit-learn", "random forest", "isolation forest", "classification", "regression", "tf-idf"], 1, 4),
    ("Live News & Headlines", [], ["news", "headlines", "breaking news", "current affairs", "world news"], 1, 5),
    ("Frontend Web Development", [], ["javascript", "typescript", "react", "next.js", "html", "css", "localstorage"], 1, 4),
    ("Database Design & Queries", [], ["sql", "postgresql", "mysql", "sqlite", "mongodb", "redis", "database", "schema"], 1, 4),
    ("Cloud & Serverless Deployment", [], ["vercel", "serverless", "docker", "kubernetes", "aws"], 1, 4),
    ("Security & Authentication", [], ["jwt", "oauth", "authentication", "encryption", "tls", "vulnerability"], 1, 4),
    ("Algorithms & Systems Design", [], ["algorithm", "data structure", "big o", "concurrency", "binary tree"], 1, 4),
]

NATIVE_FALLBACKS = {
    "ta": {
        "hello": "வணக்கம். நான் உங்கள் Intel AI உதவியாளர். தொழில்நுட்பம், செயற்கை நுண்ணறிவு, இடங்கள், செய்திகள் மற்றும் வரைபடங்களில் உதவத் தயாராக உள்ளேன்.",
        "intel": "Intel Core Ultra செயலிகள், Xeon சர்வர் CPUகள் மற்றும் Intel Arc GPUகள் உள்ளூர் AI பணிகளை விரைவுபடுத்த ஒருங்கிணைந்த NPU மற்றும் உயர் செயல்திறன் கணக்கீட்டை வழங்குகின்றன.",
        "ai": "நவீன செயற்கை நுண்ணறிவு அமைப்புகள் தரவுகளிலிருந்து சிக்கலான வடிவங்களைக் கற்றுக்கொள்ள ஆழமான கற்றல், நரம்பியல் வலையமைப்புகள் மற்றும் டிரான்ஸ்ஃபார்மர் கட்டமைப்புகளைப் பயன்படுத்துகின்றன.",
        "python": "Python நிரலாக்க மொழி PyTorch, TensorFlow, Flask மற்றும் FastAPI ஆகியவற்றுடன் இணைந்து வேகமான AI மற்றும் வலை சேவைகளை உருவாக்க உதவுகிறது.",
        "generic": "உங்கள் கேள்வி பெறப்பட்டது. கட்டிடக்கலை விளக்கம், படிப்படியான வழிகாட்டி அல்லது சோதனை உதவிக்கு நான் தொடர்ந்து உதவ முடியும்.",
    },
    "hi": {
        "hello": "नमस्ते। मैं आपका Intel AI सहायक हूँ। मैं कंप्यूटिंग, आर्टिफिशियल इंटेलिजेंस, स्थानों की जानकारी, समाचार और तकनीकी आरेखों में आपकी सहायता कर सकता हूँ।",
        "intel": "Intel Core Ultra प्रोसेसर, Xeon सर्वर CPU और Intel Arc GPU स्थानीय AI कार्यों को तेज करने के लिए एकीकृत NPU और उच्च-प्रदर्शन कंप्यूटिंग प्रदान करते हैं।",
        "ai": "आधुनिक AI प्रणालियाँ डेटा से जटिल पैटर्न सीखने के लिए न्यूरल नेटवर्क, ट्रांसफ़ॉर्मर और डीप लर्निंग आर्किटेक्चर का उपयोग करती हैं।",
        "python": "Python अधिकांश AI और बैकएंड सेवाओं की नींव है, जो PyTorch, TensorFlow और Flask या FastAPI के साथ त्वरित API निर्माण सक्षम बनाता है।",
        "generic": "आपका प्रश्न प्राप्त हुआ। मैं आर्किटेक्चर, कोडिंग पैटर्न या चरणबद्ध विश्लेषण में सहायता कर सकता हूँ।",
    },
    "ml": {
        "hello": "നമസ്കാരം. ഞാൻ നിങ്ങളുടെ Intel AI അസിസ്റ്റന്റാണ്. കമ്പ്യൂട്ടിംഗ്, ആർട്ടിഫിഷ്യൽ ഇന്റലിജൻസ്, സ്ഥല വിവരങ്ങൾ, വാർത്തകൾ, ഡയഗ്രമുകൾ എന്നിവയിൽ സഹായിക്കാൻ തയ്യാറാണ്.",
        "intel": "Intel Core Ultra പ്രോസസറുകൾ, Xeon സെർവർ CPU-കൾ, Intel Arc GPU-കൾ എന്നിവ ലോക്കൽ AI വർക്ക്ലോഡുകൾ വേഗത്തിലാക്കാൻ സംയോജിത NPU ഉപയോഗിക്കുന്നു.",
        "ai": "ആധുനിക AI സംവിധാനങ്ങൾ ഡാറ്റയിൽ നിന്ന് പാറ്റേണുകൾ പഠിക്കാൻ ന്യൂറൽ നെറ്റ്‌വർക്കുകളും ട്രാൻസ്‌ഫോർമർ ആർക്കിടെക്ചറുകളും ഉപയോഗിക്കുന്നു.",
        "python": "PyTorch, TensorFlow, Flask, FastAPI എന്നിവയ്ക്കൊപ്പം ശക്തമായ AI, ബാക്കെൻഡ് സേവനങ്ങൾ നിർമ്മിക്കാൻ Python സഹായിക്കുന്നു.",
        "generic": "നിങ്ങളുടെ ചോദ്യം ലഭിച്ചു. ആർക്കിടെക്ചർ വിശദീകരണത്തിനും സാങ്കേതിക സഹായത്തിനും ഞാൻ തയ്യാറാണ്.",
    },
    "kn": {
        "hello": "ನಮಸ್ಕಾರ. ನಾನು ನಿಮ್ಮ Intel AI ಸಹಾಯಕ. ಕಂಪ್ಯೂಟಿಂಗ್, ಕೃತಕ ಬುದ್ಧಿಮತ್ತೆ, ಸ್ಥಳಗಳ ಮಾಹಿತಿ, ಸುದ್ದಿ ಮತ್ತು ತಾಂತ್ರಿಕ ರೇಖಾಚಿತ್ರಗಳಲ್ಲಿ ಸಹಾಯ ಮಾಡಲು ಸಿದ್ಧನಿದ್ದೇನೆ.",
        "intel": "Intel Core Ultra ಪ್ರೊಸೆಸರ್‌ಗಳು, Xeon ಸರ್ವರ್ CPUಗಳು ಮತ್ತು Intel Arc GPUಗಳು ಸ್ಥಳೀಯ AI ಕಾರ್ಯಗಳನ್ನು ವೇಗಗೊಳಿಸಲು ಸಂಯೋಜಿತ NPU ಬಳಸುತ್ತವೆ.",
        "ai": "ಆಧುನಿಕ AI ವ್ಯವಸ್ಥೆಗಳು ಡೇಟಾದಿಂದ ಸಂಕೀರ್ಣ ಮಾದರಿಗಳನ್ನು ಕಲಿಯಲು ನ್ಯೂರಲ್ ನೆಟ್‌ವರ್ಕ್‌ಗಳು ಮತ್ತು ಟ್ರಾನ್ಸ್‌ಫಾರ್ಮರ್ ಆರ್ಕಿಟೆಕ್ಚರ್‌ಗಳನ್ನು ಬಳಸುತ್ತವೆ.",
        "python": "PyTorch, TensorFlow, Flask ಮತ್ತು FastAPI ಜೊತೆಗೆ ವೇಗವಾದ AI ಮತ್ತು ವೆಬ್ API ಸೇವೆಗಳನ್ನು ನಿರ್ಮಿಸಲು Python ಸಹಾಯ ಮಾಡುತ್ತದೆ.",
        "generic": "ನಿಮ್ಮ ಪ್ರಶ್ನೆ ಸ್ವೀಕರಿಸಲಾಗಿದೆ. ಆರ್ಕಿಟೆಕ್ಚರ್ ವಿವರಣೆ ಮತ್ತು ತಾಂತ್ರಿಕ ಮಾರ್ಗದರ್ಶನದಲ್ಲಿ ನಾನು ಸಹಾಯ ಮಾಡಬಲ್ಲೆ.",
    },
}


def _normalize_messages(raw_messages):
    if not isinstance(raw_messages, list):
        return []
    cleaned = []
    for item in raw_messages:
        if isinstance(item, dict):
            user_txt = str(item.get("user", "")).strip()
            bot_txt = str(item.get("bot", "")).strip()
            if user_txt or bot_txt:
                cleaned.append({"user": user_txt, "bot": bot_txt})
        elif isinstance(item, str) and item.strip():
            cleaned.append({"user": item.strip(), "bot": ""})
    return cleaned


def predict_conversation_topic(messages, fallback_text=""):
    """Predict a concise 2-5 word topic title from multi-turn conversation text."""
    normalized = _normalize_messages(messages)
    user_turns = [m["user"] for m in normalized if m.get("user")]
    if fallback_text and str(fallback_text).strip():
        fb = str(fallback_text).strip()
        if not user_turns or user_turns[-1] != fb:
            user_turns.append(fb)

    if not user_turns:
        return "New conversation"

    substantive_turns = [
        t for t in user_turns
        if re.sub(r"[^a-z0-9\s]", "", t.lower()).strip() not in GREETING_WORDS
    ]
    if not substantive_turns:
        return "General Technical Inquiry"

    combined_user = " ".join(substantive_turns).lower()
    bot_context = " ".join(m.get("bot", "")[:180] for m in normalized).lower()

    best_topic = None
    best_score = 0
    for title, required_any, keywords, min_hits, weight in TOPIC_RULES:
        if required_any and not any(req in combined_user for req in required_any):
            continue
        user_hits = sum(1 for kw in keywords if kw in combined_user)
        bot_hits = sum(1 for kw in keywords if kw in bot_context)
        if user_hits >= min_hits:
            score = weight + user_hits * 3 + bot_hits
            if score > best_score:
                best_score = score
                best_topic = title

    if best_topic:
        return best_topic

    tokens = re.findall(r"[a-zA-Z0-9][a-zA-Z0-9\+\-\.#]{1,}", " ".join(substantive_turns))
    filtered = []
    for tok in tokens:
        low = tok.lower().strip(".-")
        if not low or low in STOP_WORDS or low.isdigit():
            continue
        filtered.append(low)

    if not filtered:
        raw_head = substantive_turns[0].strip()
        return (raw_head[:34] + "...") if len(raw_head) > 36 else raw_head

    counts = Counter(filtered)
    ordered_unique = []
    seen = set()
    for w in filtered:
        if w not in seen:
            seen.add(w)
            ordered_unique.append(w)

    top_words = sorted(ordered_unique, key=lambda w: (-counts[w], ordered_unique.index(w)))[:4]
    selected = [w for w in ordered_unique if w in top_words][:4]

    formatted = []
    for w in selected:
        if w in ACRONYM_MAP:
            formatted.append(ACRONYM_MAP[w])
        elif len(w) <= 3 and w.isupper():
            formatted.append(w)
        else:
            formatted.append(w.capitalize())

    title = " ".join(formatted)
    if len(title) > 38:
        title = " ".join(formatted[:3])
    return title or "General Technical Inquiry"


def _get_history():
    history = session.get("chat_history", [])
    return history if isinstance(history, list) else []


def _get_topic(history=None):
    hist = _get_history() if history is None else history
    stored = session.get("chat_topic", "")
    if hist:
        predicted = predict_conversation_topic(hist)
        if predicted and predicted != "New conversation":
            return predicted
    return stored or "New conversation"


def _save_history(history, topic=None):
    trimmed = [
        {
            "user": str(item.get("user", ""))[:350],
            "bot": str(item.get("bot", ""))[:900],
        }
        for item in history[-6:]
    ]
    while len(json.dumps(trimmed)) > 2600 and len(trimmed) > 1:
        trimmed.pop(0)
    resolved_topic = topic or predict_conversation_topic(history or trimmed)
    session["chat_history"] = trimmed
    session["chat_topic"] = resolved_topic[:60]
    session.modified = True
    return resolved_topic


def _resolve_context_history(payload):
    client_history = _normalize_messages(payload.get("history"))
    if client_history:
        return client_history
    return _get_history()


# ---------------------------------------------------------------------------
# Multilingual detection, translation, and TTS helpers
# ---------------------------------------------------------------------------

def detect_script_language(text):
    if not text:
        return "en"
    if re.search(r"[\u0B80-\u0BFF]", text):
        return "ta"
    if re.search(r"[\u0900-\u097F]", text):
        return "hi"
    if re.search(r"[\u0D00-\u0D7F]", text):
        return "ml"
    if re.search(r"[\u0C80-\u0CFF]", text):
        return "kn"
    return "en"


def resolve_target_language(requested_lang, user_message="", reply_text=""):
    lang = str(requested_lang or "auto").strip().lower()
    if lang in ("en", "ta", "hi", "ml", "kn"):
        return lang
    detected = detect_script_language(user_message)
    if detected != "en":
        return detected
    if reply_text:
        detected_reply = detect_script_language(reply_text)
        if detected_reply != "en":
            return detected_reply
    return "en"


def translate_text(text, target_lang):
    """Translate text into target_lang via public Google Translate API when needed."""
    cleaned = str(text or "").strip()
    if not cleaned or target_lang not in ("ta", "hi", "ml", "kn"):
        return cleaned
    if detect_script_language(cleaned) == target_lang:
        return cleaned

    paragraphs = [p.strip() for p in cleaned.split("\n\n") if p.strip()]
    out_paragraphs = []
    for para in paragraphs:
        if len(para) <= 850:
            chunks = [para]
        else:
            chunks = [para[i:i + 850] for i in range(0, len(para), 850)]
        translated_chunks = []
        for chunk in chunks:
            try:
                resp = requests.get(
                    "https://translate.googleapis.com/translate_a/single",
                    params={
                        "client": "gtx",
                        "sl": "auto",
                        "tl": target_lang,
                        "dt": "t",
                        "q": chunk,
                    },
                    headers=BROWSER_HEADERS,
                    timeout=5,
                )
                if resp.ok:
                    parsed = resp.json()
                    if isinstance(parsed, list) and parsed and isinstance(parsed[0], list):
                        joined = "".join(
                            seg[0] for seg in parsed[0] if isinstance(seg, list) and seg and seg[0]
                        ).strip()
                        if joined:
                            translated_chunks.append(joined)
                            continue
            except Exception:
                pass
            translated_chunks.append(chunk)
        out_paragraphs.append(" ".join(translated_chunks))
    return "\n\n".join(out_paragraphs) if out_paragraphs else cleaned


def clean_text_for_tts(text):
    txt = str(text or "")
    txt = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r"\1", txt)
    txt = re.sub(r"https?://\S+", "", txt)
    txt = re.sub(r"[#*_`>~]+", " ", txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    return txt


def chunk_tts_text(text, max_chars=175, max_total=1200):
    cleaned = clean_text_for_tts(text)[:max_total]
    if not cleaned:
        return []
    sentences = re.split(r"(?<=[.!?।,;:\n])\s+", cleaned)
    chunks = []
    current = ""
    for sent in sentences:
        part = sent.strip()
        if not part:
            continue
        while len(part) > max_chars:
            cut = part.rfind(" ", 0, max_chars)
            if cut <= 20:
                cut = max_chars
            head = part[:cut].strip()
            if current:
                chunks.append(current.strip())
                current = ""
            chunks.append(head)
            part = part[cut:].strip()
        if not part:
            continue
        if len(current) + len(part) + 1 <= max_chars:
            current = f"{current} {part}".strip() if current else part
        else:
            if current:
                chunks.append(current.strip())
            current = part
    if current:
        chunks.append(current.strip())
    return chunks


def synthesize_tts_mp3(text, lang_code):
    """Synthesize fluent MP3 bytes for en, ta, hi, ml, kn using chunked Google Translate TTS."""
    tl = SUPPORTED_LANGUAGES.get(lang_code, SUPPORTED_LANGUAGES["en"])["tts"]
    chunks = chunk_tts_text(text)
    if not chunks:
        return b""

    audio_parts = []
    for chunk in chunks:
        fetched = b""
        tts_headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
            "Referer": "https://translate.google.com/",
        }
        for client_id in ["tw-ob", "gtx"]:
            try:
                resp = requests.get(
                    "https://translate.google.com/translate_tts",
                    params={
                        "ie": "UTF-8",
                        "client": client_id,
                        "tl": tl,
                        "q": chunk,
                        "ttsspeed": "1.0",
                    },
                    headers=tts_headers,
                    timeout=6,
                )
                if resp.ok and resp.content and len(resp.content) > 100:
                    fetched = resp.content
                    break
            except Exception:
                continue
        if fetched:
            audio_parts.append(fetched)
    return b"".join(audio_parts)


# ---------------------------------------------------------------------------
# Intent classification
# ---------------------------------------------------------------------------

def classify_intent(user_message, explicit_mode="auto"):
    mode = str(explicit_mode or "auto").strip().lower()
    if mode in ("place", "ai_image", "diagram", "news", "chat"):
        return mode

    low = user_message.lower().strip()

    diagram_core = [
        "workflow", "architecture", "diagram", "flowchart", "pipeline",
        "dataflow", "schematic", "system design", "backpropagation",
        "self-attention", "attention mechanism", "convolutional", "cnn",
        "rag", "retrieval augmented", "neural network", "deep learning",
        "transformer", "resnet", "lstm", "gan", "diffusion", "encoder", "decoder",
    ]
    visual_cue = any(
        w in low for w in [
            "diagram", "flowchart", "workflow", "architecture", "pipeline",
            "schematic", "visualize", "visual", "image", "draw", "chart", "map out",
        ]
    )
    if any(k in low for k in [
        "diagram", "flowchart", "workflow", "architecture", "pipeline", "schematic",
    ]) and any(t in low for t in [
        "neural", "deep learning", "transformer", "attention", "cnn", "rag",
        "model", "ml", "ai", "llm", "flask", "api", "database", "cloud",
        "kubernetes", "docker", "npu", "intel", "system", "network", "algorithm",
    ]):
        return "diagram"
    if visual_cue and any(k in low for k in diagram_core):
        return "diagram"

    if any(k in low for k in [
        "news", "headlines", "breaking news", "current affairs",
        "latest updates", "world news", "tech news", "ai news", "today news",
    ]):
        return "news"

    explicit_art_styles = [
        "ai image", "ai art", "cyberpunk", "watercolor", "3d render",
        "digital art", "wallpaper", "illustration of", "photorealistic",
        "synthwave", "oil painting", "anime", "concept art",
    ]
    if any(k in low for k in explicit_art_styles):
        return "ai_image"

    ai_art_cues = explicit_art_styles + [
        "generate image", "generate an image", "create an image",
        "create image", "draw an image", "paint ", "futuristic", "fantasy",
        "render of",
    ]
    place_nouns = [
        "hotel", "restaurant", "cafe", "resort", "temple", "church", "mosque",
        "station", "metro", "airport", "mall", "hospital", "college",
        "university", "institute", "park", "beach", "tower", "palace",
        "fort", "bridge", "museum", "monument", "stadium", "street", "road",
        "mahal", "soudha", "gate", "landmark", "city", "town", "village",
        "whitefield", "bengaluru", "bangalore", "chennai", "mumbai", "delhi",
        "hyderabad", "paris", "london", "tokyo", "new york",
    ]

    has_place_noun = any(re.search(rf"\b{re.escape(p)}\b", low) for p in place_nouns)
    has_media_request = any(
        w in low for w in [
            "image", "photo", "picture", "pic", "pics", "map",
            "location", "where is", "address", "coordinates", "look like",
        ]
    )
    has_location_prep = bool(re.search(r"\b(at|in|near)\s+[a-z]{3,}", low))

    if has_place_noun and (has_media_request or "where" in low or "visit" in low or "about" in low):
        return "place"
    if has_media_request and has_location_prep and not any(k in low for k in ai_art_cues):
        return "place"

    if any(k in low for k in ai_art_cues):
        return "ai_image"

    if re.search(r"\b(generate|create|make|draw|render)\b.*\b(image|photo|picture|art|scene)\b", low):
        if has_place_noun:
            return "place"
        return "ai_image"

    if re.search(r"\b(provide|show|give|find|get)\b.*\b(image|photo|picture)\b", low):
        return "place"

    return "chat"


# ---------------------------------------------------------------------------
# Security-hardened Image Proxy helper
# ---------------------------------------------------------------------------

def _is_safe_public_url(raw_url):
    try:
        parsed = urllib.parse.urlparse(raw_url)
    except Exception:
        return False
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return False
    host = parsed.hostname.strip().lower()
    if host in ("localhost", "0.0.0.0") or host.endswith(".local"):
        return False
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
            return False
    except ValueError:
        try:
            resolved = socket.getaddrinfo(host, None)[0][4][0]
            ip = ipaddress.ip_address(resolved)
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
                return False
        except Exception:
            return False
    return True


def _proxy_image_url(raw_url):
    return "/api/image-proxy?url=" + urllib.parse.quote(raw_url, safe="")


# ---------------------------------------------------------------------------
# Real Place / Hotel / Landmark Open-Data Lookup
# ---------------------------------------------------------------------------

def _parse_place_query(user_message):
    cleaned = user_message.strip()
    cleaned = re.sub(
        r"^(?:please\s+)?(?:provide|give|show|find|get|fetch|search|display)"
        r"(?:\s+me)?(?:\s+(?:the|a|an))?\s+(?:real\s+)?"
        r"(?:images?|photos?|pictures?|pics?|map|location|details|info)"
        r"(?:\s+(?:of|for|about))?\s+",
        "",
        cleaned,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(r"[?!.]+$", "", cleaned).strip()

    entity = cleaned
    locality = ""
    prep_match = re.search(r"^(.+?)\s+(?:at|in|near)\s+([a-zA-Z0-9,\-\s]{2,})$", cleaned, re.IGNORECASE)
    if prep_match:
        entity = prep_match.group(1).strip()
        locality = prep_match.group(2).strip()
    return cleaned, entity, locality


def _extract_distinctive_tokens(text):
    raw = re.findall(r"[a-zA-Z0-9]{2,}", str(text).lower())
    return [t for t in raw if t not in STOP_WORDS and t not in GENERIC_PLACE_WORDS]


def _matches_entity_tokens(candidate_text, entity_tokens, locality_tokens=None):
    if not entity_tokens:
        return False
    low = str(candidate_text or "").lower()
    matched = [t for t in entity_tokens if re.search(rf"\b{re.escape(t)}\b", low)]
    if len(entity_tokens) >= 2:
        if len(matched) >= 2:
            return True
        # Require at least one distinctive non-generic token AND locality/entity word
        if len(matched) == 1 and len(matched[0]) >= 5 and locality_tokens:
            loc_hit = any(re.search(rf"\b{re.escape(lt)}\b", low) for lt in locality_tokens)
            return loc_hit
        return False
    return len(matched) == 1 and len(matched[0]) >= 4


def _osm_tile_card_data(lat, lon, zoom=15):
    lat_f = float(lat)
    lon_f = float(lon)
    n = 2 ** zoom
    x_float = (lon_f + 180.0) / 360.0 * n
    lat_rad = math.radians(lat_f)
    y_float = (1.0 - math.asinh(math.tan(lat_rad)) / math.pi) / 2.0 * n

    tile_x = int(math.floor(x_float))
    tile_y = int(math.floor(y_float))
    frac_x = x_float - tile_x
    frac_y = y_float - tile_y

    x_pair = [tile_x - 1, tile_x] if frac_x < 0.5 else [tile_x, tile_x + 1]
    y_pair = [tile_y - 1, tile_y] if frac_y < 0.5 else [tile_y, tile_y + 1]

    marker_x_pct = ((1.0 + frac_x) / 2.0 if frac_x < 0.5 else frac_x / 2.0) * 100.0
    marker_y_pct = ((1.0 + frac_y) / 2.0 if frac_y < 0.5 else frac_y / 2.0) * 100.0

    tiles = []
    for ty in y_pair:
        for tx in x_pair:
            tile_url = f"https://tile.openstreetmap.org/{zoom}/{tx}/{ty}.png"
            tiles.append(_proxy_image_url(tile_url))

    return {
        "zoom": zoom,
        "tiles": tiles,
        "marker_x_pct": round(marker_x_pct, 2),
        "marker_y_pct": round(marker_y_pct, 2),
    }


def _nominatim_search(query, limit=5):
    try:
        resp = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={
                "q": query,
                "format": "jsonv2",
                "limit": limit,
                "addressdetails": 1,
                "extratags": 1,
            },
            headers=OSM_HEADERS,
            timeout=5,
        )
        if resp.ok:
            data = resp.json()
            return data if isinstance(data, list) else []
    except Exception:
        pass
    return []


def _pick_best_osm_hit(hits, prefer_area=False):
    if not hits:
        return None
    if not prefer_area:
        return hits[0]
    preferred_types = {"suburb", "neighbourhood", "quarter", "city_district", "town", "city", "village", "administrative"}
    for hit in hits:
        if hit.get("type") in preferred_types or hit.get("addresstype") in preferred_types:
            return hit
    for hit in hits:
        if hit.get("category") != "railway":
            return hit
    return hits[0]


def _search_wikimedia_commons(query, entity_tokens, locality_tokens, limit=5):
    try:
        resp = requests.get(
            "https://commons.wikimedia.org/w/api.php",
            params={
                "action": "query",
                "generator": "search",
                "gsrsearch": query,
                "gsrnamespace": 6,
                "gsrlimit": limit,
                "prop": "imageinfo",
                "iiprop": "url|mime|extmetadata",
                "iiurlwidth": 800,
                "format": "json",
            },
            headers=OSM_HEADERS,
            timeout=5,
        )
        if not resp.ok:
            return []
        pages = resp.json().get("query", {}).get("pages", {})
        results = []
        for page in pages.values():
            title = str(page.get("title", "")).replace("File:", "")
            info = (page.get("imageinfo") or [{}])[0]
            mime = str(info.get("mime", ""))
            thumb = info.get("thumburl") or info.get("url")
            desc_url = info.get("descriptionurl") or ""
            if not thumb or not mime.startswith("image/") or "svg" in mime:
                continue
            if "logo" in title.lower():
                continue
            if _matches_entity_tokens(title, entity_tokens, locality_tokens):
                results.append({
                    "type": "photo",
                    "url": _proxy_image_url(thumb),
                    "raw_url": thumb,
                    "title": title.rsplit(".", 1)[0],
                    "caption": "Verified Wikimedia Commons photo",
                    "source_name": "Wikimedia Commons",
                    "source_url": desc_url or thumb,
                })
        return results
    except Exception:
        return []


def _search_wikipedia_summary(query, entity_tokens, locality_tokens):
    try:
        search_resp = requests.get(
            "https://en.wikipedia.org/w/api.php",
            params={
                "action": "query",
                "list": "search",
                "srsearch": query,
                "srlimit": 4,
                "format": "json",
            },
            headers=OSM_HEADERS,
            timeout=5,
        )
        if not search_resp.ok:
            return None
        hits = search_resp.json().get("query", {}).get("search", [])
        for hit in hits:
            title = hit.get("title", "")
            if _matches_entity_tokens(title, entity_tokens, locality_tokens):
                sum_resp = requests.get(
                    "https://en.wikipedia.org/api/rest_v1/page/summary/" + urllib.parse.quote(title),
                    headers=OSM_HEADERS,
                    timeout=5,
                )
                if sum_resp.ok:
                    data = sum_resp.json()
                    thumb = (data.get("thumbnail") or {}).get("source") or (data.get("originalimage") or {}).get("source")
                    page_url = ((data.get("content_urls") or {}).get("desktop") or {}).get("page", "")
                    return {
                        "title": data.get("title", title),
                        "extract": data.get("extract", ""),
                        "page_url": page_url,
                        "thumb": thumb,
                    }
    except Exception:
        pass
    return None


def _search_openverse_images(query, entity_tokens, locality_tokens, limit=6):
    try:
        resp = requests.get(
            "https://api.openverse.org/v1/images/",
            params={"q": query, "page_size": limit},
            headers=OSM_HEADERS,
            timeout=5,
        )
        if not resp.ok:
            return []
        results = []
        for item in resp.json().get("results", []):
            title = str(item.get("title", "")).strip()
            img_url = item.get("url") or item.get("thumbnail") or ""
            src_url = item.get("foreign_landing_url") or img_url
            if not img_url:
                continue
            if _matches_entity_tokens(f"{title} {img_url}", entity_tokens, locality_tokens):
                results.append({
                    "type": "photo",
                    "url": _proxy_image_url(img_url),
                    "raw_url": img_url,
                    "title": title or query,
                    "caption": f"Openverse CC ({item.get('license', 'CC')})",
                    "source_name": "Openverse",
                    "source_url": src_url,
                })
        return results
    except Exception:
        return []


def lookup_real_place(user_message):
    cleaned, entity, locality = _parse_place_query(user_message)
    entity_tokens = _extract_distinctive_tokens(entity)
    locality_tokens = _extract_distinctive_tokens(locality)

    osm_hit = None
    exact_location_match = False

    # 1. OpenStreetMap exact query
    search_variants = [cleaned]
    if entity and locality:
        search_variants.append(f"{entity} {locality}")
        stripped_ent = " ".join(_extract_distinctive_tokens(entity))
        if stripped_ent:
            search_variants.append(f"{stripped_ent} {locality}")

    for variant in dict.fromkeys(search_variants):
        hits = _nominatim_search(variant, limit=5)
        if hits:
            candidate = hits[0]
            cand_name = f"{candidate.get('name', '')} {candidate.get('display_name', '')}"
            if _matches_entity_tokens(cand_name, entity_tokens, locality_tokens):
                osm_hit = candidate
                exact_location_match = True
                break

    # 2. Locality fallback if exact establishment is not in OSM
    if not osm_hit and locality:
        loc_queries = [f"{locality}, India", locality] if "bengaluru" not in locality.lower() and "bangalore" not in locality.lower() else [locality]
        for lq in loc_queries:
            hits = _nominatim_search(lq, limit=5)
            if hits:
                osm_hit = _pick_best_osm_hit(hits, prefer_area=True)
                break
    elif not osm_hit and cleaned:
        hits = _nominatim_search(cleaned, limit=5)
        if hits:
            osm_hit = _pick_best_osm_hit(hits, prefer_area=True)

    # 3. Search verified photos in parallel (Wikipedia, Wikimedia Commons, Openverse)
    with ThreadPoolExecutor(max_workers=3) as pool:
        wiki_fut = pool.submit(_search_wikipedia_summary, cleaned, entity_tokens, locality_tokens)
        commons_fut = pool.submit(_search_wikimedia_commons, cleaned, entity_tokens, locality_tokens)
        ov_fut = pool.submit(_search_openverse_images, cleaned, entity_tokens, locality_tokens)
        wiki_info = wiki_fut.result()
        commons_photos = commons_fut.result()
        ov_photos = ov_fut.result()

    media_items = []
    seen_raw = set()
    if wiki_info and wiki_info.get("thumb"):
        raw = wiki_info["thumb"]
        seen_raw.add(raw)
        media_items.append({
            "type": "photo",
            "url": _proxy_image_url(raw),
            "raw_url": raw,
            "title": wiki_info.get("title", cleaned),
            "caption": "Verified Wikipedia photo",
            "source_name": "Wikipedia",
            "source_url": wiki_info.get("page_url") or raw,
        })

    for photo in commons_photos + ov_photos:
        raw = photo.get("raw_url", "")
        if raw and raw not in seen_raw:
            seen_raw.add(raw)
            media_items.append(photo)
        if len(media_items) >= 3:
            break

    # 4. Build verified OpenStreetMap map card if coordinates were resolved
    map_data = None
    sources = []
    if osm_hit:
        lat = float(osm_hit["lat"])
        lon = float(osm_hit["lon"])
        osm_type = osm_hit.get("osm_type", "node")
        osm_id = osm_hit.get("osm_id", "")
        osm_url = (
            f"https://www.openstreetmap.org/{osm_type}/{osm_id}"
            if osm_id
            else f"https://www.openstreetmap.org/?mlat={lat:.5f}&mlon={lon:.5f}#map=16/{lat:.5f}/{lon:.5f}"
        )
        addr = osm_hit.get("address") or {}
        city = addr.get("city") or addr.get("town") or addr.get("state_district") or addr.get("county") or ""
        state = addr.get("state") or ""
        country = addr.get("country") or ""
        tile_card = _osm_tile_card_data(lat, lon, zoom=16 if exact_location_match else 15)
        map_data = {
            "label": osm_hit.get("name") or (cleaned if exact_location_match else locality or cleaned),
            "exact_match": exact_location_match,
            "display_name": osm_hit.get("display_name", ""),
            "city": city,
            "state": state,
            "country": country,
            "lat": round(lat, 5),
            "lon": round(lon, 5),
            "osm_url": osm_url,
            "google_maps_url": f"https://www.google.com/maps/search/?api=1&query={urllib.parse.quote_plus(cleaned)}",
            **tile_card,
        }
        sources.append({
            "title": f"OpenStreetMap: {map_data['label']}",
            "url": osm_url,
            "kind": "Map Data",
        })

    # Optional locality Wikipedia reference when exact entity has no CC photo
    locality_wiki = None
    if not media_items and locality:
        loc_tokens = _extract_distinctive_tokens(locality)
        locality_wiki = _search_wikipedia_summary(locality, loc_tokens, [])

    if wiki_info and wiki_info.get("page_url"):
        sources.append({
            "title": f"Wikipedia: {wiki_info['title']}",
            "url": wiki_info["page_url"],
            "kind": "Encyclopedia",
        })
    elif locality_wiki and locality_wiki.get("page_url"):
        sources.append({
            "title": f"Wikipedia (Area): {locality_wiki['title']}",
            "url": locality_wiki["page_url"],
            "kind": "Area Reference",
        })

    for photo in media_items:
        if photo.get("source_url"):
            sources.append({
                "title": f"{photo['source_name']}: {photo['title']}",
                "url": photo["source_url"],
                "kind": "Image Source",
            })

    # Direct verified web & map lookup links (especially useful for local establishments)
    q_enc = urllib.parse.quote_plus(cleaned)
    sources.append({
        "title": f"Google Maps Search: {cleaned}",
        "url": f"https://www.google.com/maps/search/?api=1&query={q_enc}",
        "kind": "Maps",
    })
    sources.append({
        "title": f"Bing Images Search: {cleaned}",
        "url": f"https://www.bing.com/images/search?q={q_enc}",
        "kind": "Web Images",
    })
    sources.append({
        "title": f"Wikimedia Commons Search: {cleaned}",
        "url": f"https://commons.wikimedia.org/w/index.php?search={q_enc}&title=Special:MediaSearch&type=image",
        "kind": "Open Media",
    })

    # Build clear, truthful natural-language summary
    parts = []
    if media_items:
        if wiki_info and wiki_info.get("extract"):
            parts.append(wiki_info["extract"])
        else:
            parts.append(f"Found {len(media_items)} verified public image(s) for '{cleaned}'.")
    else:
        parts.append(
            f"No verified Creative Commons or open-index photograph was returned specifically for '{cleaned}'."
        )
        if map_data:
            area_label = map_data["label"] or locality or cleaned
            if exact_location_match:
                parts.append(
                    f"Verified OpenStreetMap record found for {area_label} at coordinates {map_data['lat']}, {map_data['lon']} ({map_data['display_name']})."
                )
            else:
                parts.append(
                    f"Showing the verified OpenStreetMap location card for the surrounding area ({area_label}: {map_data['lat']}, {map_data['lon']}) along with direct Google Maps and web image lookup links."
                )
        if locality_wiki and locality_wiki.get("extract"):
            parts.append(locality_wiki["extract"][:280].rsplit(" ", 1)[0] + ".")

    if map_data and media_items:
        parts.append(
            f"Location: {map_data['display_name']} (Coordinates: {map_data['lat']}, {map_data['lon']})."
        )

    return {
        "reply": "\n\n".join(parts),
        "media": media_items,
        "map_data": map_data,
        "sources": sources,
        "topic_override": _format_place_topic(cleaned),
    }


def _format_place_topic(cleaned_place):
    words = [w for w in re.findall(r"[a-zA-Z0-9]+", cleaned_place) if w.lower() not in {"at", "in", "near", "the", "of"}]
    if not words:
        return "Place & Map Lookup"
    title = " ".join(w.capitalize() for w in words[:4])
    return title[:40]


# ---------------------------------------------------------------------------
# Study Material & Architecture SVG Diagram Builder
# ---------------------------------------------------------------------------

def _svg_wrap(title, subtitle, width, height, body):
    safe_title = html.escape(title)
    safe_sub = html.escape(subtitle)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="100%" role="img" aria-label="{safe_title}" '
        f'style="background:#ffffff;border:1px solid #cbd5e1;border-radius:10px;font-family:\'IBM Plex Sans\',system-ui,sans-serif;">'
        f'<defs>'
        f'<marker id="arrowBlue" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">'
        f'<path d="M 0 1 L 10 5 L 0 9 z" fill="#0369a1"/></marker>'
        f'<marker id="arrowSlate" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">'
        f'<path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/></marker>'
        f'<marker id="arrowAmber" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">'
        f'<path d="M 0 1 L 10 5 L 0 9 z" fill="#b45309"/></marker>'
        f'</defs>'
        f'<rect x="0" y="0" width="{width}" height="48" fill="#f8fafc" rx="10"/>'
        f'<line x1="0" y1="48" x2="{width}" y2="48" stroke="#e2e8f0" stroke-width="1"/>'
        f'<text x="20" y="23" font-size="14" font-weight="600" fill="#0f172a">{safe_title}</text>'
        f'<text x="20" y="39" font-size="11" fill="#64748b">{safe_sub}</text>'
        f'{body}</svg>'
    )


def _svg_node(x, y, w, h, step_tag, title, detail, accent=False):
    fill = "#f0f9ff" if accent else "#f8fafc"
    stroke = "#0369a1" if accent else "#cbd5e1"
    tag_fill = "#0369a1" if accent else "#475569"
    return (
        f'<g>'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{fill}" stroke="{stroke}" stroke-width="1.4"/>'
        f'<text x="{x + 10}" y="{y + 18}" font-size="10" font-family="\'IBM Plex Mono\',monospace" font-weight="600" fill="{tag_fill}">{html.escape(step_tag)}</text>'
        f'<text x="{x + 10}" y="{y + 36}" font-size="12.5" font-weight="600" fill="#0f172a">{html.escape(title)}</text>'
        f'<text x="{x + 10}" y="{y + 53}" font-size="10.5" fill="#475569">{html.escape(detail)}</text>'
        f'</g>'
    )


def _diagram_neural_network():
    nodes = [
        _svg_node(20, 74, 136, 70, "01 INPUT", "Feature Vector x", "Shape: (B, D_in)", False),
        _svg_node(182, 74, 152, 70, "02 HIDDEN 1", "Dense + ReLU", "h1 = max(0, W1*x + b1)", True),
        _svg_node(360, 74, 152, 70, "03 HIDDEN 2", "Dense + Norm", "h2 = act(W2*h1 + b2)", True),
        _svg_node(538, 74, 136, 70, "04 OUTPUT", "Logits & Softmax", "y_hat = softmax(W3*h2)", False),
        _svg_node(700, 74, 136, 70, "05 LOSS", "Cross-Entropy L", "L(y, y_hat) scalar", False),
    ]
    arrows = [
        '<line x1="156" y1="109" x2="178" y2="109" stroke="#0369a1" stroke-width="1.8" marker-end="url(#arrowBlue)"/>',
        '<line x1="334" y1="109" x2="356" y2="109" stroke="#0369a1" stroke-width="1.8" marker-end="url(#arrowBlue)"/>',
        '<line x1="512" y1="109" x2="534" y2="109" stroke="#0369a1" stroke-width="1.8" marker-end="url(#arrowBlue)"/>',
        '<line x1="674" y1="109" x2="696" y2="109" stroke="#0369a1" stroke-width="1.8" marker-end="url(#arrowBlue)"/>',
    ]
    back_box = (
        '<rect x="182" y="182" width="654" height="84" rx="8" fill="#fffbeb" stroke="#f59e0b" stroke-width="1.3"/>'
        '<text x="198" y="203" font-size="11" font-family="\'IBM Plex Mono\',monospace" font-weight="600" fill="#b45309">06 BACKPROPAGATION &amp; OPTIMIZER LOOP (TRAINING PHASE)</text>'
        '<text x="198" y="224" font-size="12" fill="#0f172a">1. Chain Rule Gradients: dL/dW3, dL/dW2, dL/dW1 computed backward from Loss L</text>'
        '<text x="198" y="244" font-size="12" fill="#475569">2. Adam / SGD Weight Update: W &lt;- W - lr * (m_hat / (sqrt(v_hat) + eps)) -&gt; Repeat Epoch</text>'
        '<path d="M 768 144 L 768 178" stroke="#b45309" stroke-width="1.8" stroke-dasharray="4 3" marker-end="url(#arrowAmber)"/>'
        '<path d="M 258 182 L 258 148" stroke="#b45309" stroke-width="1.8" stroke-dasharray="4 3" marker-end="url(#arrowAmber)"/>'
        '<path d="M 436 182 L 436 148" stroke="#b45309" stroke-width="1.8" stroke-dasharray="4 3" marker-end="url(#arrowAmber)"/>'
        '<text x="20" y="216" font-size="11" font-weight="600" fill="#0f172a">Forward Pass</text>'
        '<text x="20" y="232" font-size="10.5" fill="#0369a1">Blue arrows: tensors</text>'
        '<text x="20" y="248" font-size="10.5" fill="#b45309">Amber dashed: grads</text>'
    )
    svg = _svg_wrap(
        "Deep Learning Neural Network & Backpropagation Workflow",
        "Forward tensor propagation, loss evaluation, reverse-mode autodiff, and parameter update",
        856,
        286,
        "".join(nodes + arrows) + back_box,
    )
    sources = [
        {"title": "PyTorch Autograd & Neural Networks Tutorial", "url": "https://pytorch.org/tutorials/beginner/blitz/neural_networks_tutorial.html", "kind": "Documentation"},
        {"title": "Dive into Deep Learning (MLP & Backpropagation)", "url": "https://d2l.ai/chapter_multilayer-perceptrons/backprop.html", "kind": "Textbook"},
        {"title": "3Blue1Brown: What is Backpropagation?", "url": "https://www.3blue1brown.com/topics/neural-networks", "kind": "Study Guide"},
        {"title": "Wikipedia: Backpropagation", "url": "https://en.wikipedia.org/wiki/Backpropagation", "kind": "Reference"},
    ]
    explanation = (
        "Deep Learning Neural Network Workflow:\n"
        "1. Forward Pass: Input features x flow through stacked linear transforms (W*x + b) and non-linear activations (ReLU/GELU) to produce output logits.\n"
        "2. Loss Evaluation: A loss function (Cross-Entropy or MSE) measures prediction error against ground truth y.\n"
        "3. Backpropagation: Reverse-mode automatic differentiation applies the chain rule to compute gradients dL/dW for every layer.\n"
        "4. Optimization: Optimizers such as AdamW or SGD update weights iteratively until validation loss converges."
    )
    return "Neural Network & Backpropagation Workflow", svg, explanation, sources


def _diagram_transformer():
    nodes = [
        _svg_node(20, 74, 140, 70, "01 EMBEDDING", "Tokens + Pos Enc", "X + PE(pos, 2i)", False),
        _svg_node(186, 74, 148, 70, "02 PROJECTION", "Q, K, V Matrices", "Q=XW_q, K=XW_k, V=XW_v", True),
        _svg_node(360, 74, 174, 70, "03 SELF-ATTENTION", "Scaled Dot-Product", "softmax(QK^T / sqrt(d_k))V", True),
        _svg_node(560, 74, 142, 70, "04 RESIDUAL", "Add & LayerNorm", "Norm(x + MultiHead)", False),
        _svg_node(728, 74, 128, 70, "05 FFN + HEAD", "MLP & Logits", "Linear -> Softmax", False),
    ]
    arrows = [
        '<line x1="160" y1="109" x2="182" y2="109" stroke="#0369a1" stroke-width="1.8" marker-end="url(#arrowBlue)"/>',
        '<line x1="334" y1="109" x2="356" y2="109" stroke="#0369a1" stroke-width="1.8" marker-end="url(#arrowBlue)"/>',
        '<line x1="534" y1="109" x2="556" y2="109" stroke="#0369a1" stroke-width="1.8" marker-end="url(#arrowBlue)"/>',
        '<line x1="702" y1="109" x2="724" y2="109" stroke="#0369a1" stroke-width="1.8" marker-end="url(#arrowBlue)"/>',
    ]
    notes = (
        '<rect x="20" y="176" width="836" height="72" rx="8" fill="#f8fafc" stroke="#e2e8f0" stroke-width="1.2"/>'
        '<text x="36" y="198" font-size="11.5" font-weight="600" fill="#0f172a">Multi-Head Attention &amp; KV-Cache Acceleration</text>'
        '<text x="36" y="218" font-size="11.5" fill="#475569">Parallel attention heads capture syntax, long-range dependencies, and semantic context simultaneously.</text>'
        '<text x="36" y="236" font-size="11.5" fill="#0369a1">Autoregressive decoding caches past K/V tensors for O(1) per-token step projection on CPU/GPU/NPU.</text>'
    )
    svg = _svg_wrap(
        "Transformer Self-Attention Architecture",
        "Encoder/Decoder attention block from Vaswani et al. (Attention Is All You Need)",
        876,
        268,
        "".join(nodes + arrows) + notes,
    )
    sources = [
        {"title": "Attention Is All You Need (arXiv:1706.03762)", "url": "https://arxiv.org/abs/1706.03762", "kind": "Research Paper"},
        {"title": "The Illustrated Transformer (Jay Alammar)", "url": "https://jalammar.github.io/illustrated-transformer/", "kind": "Visual Guide"},
        {"title": "Hugging Face Transformers Documentation", "url": "https://huggingface.co/docs/transformers/index", "kind": "Documentation"},
    ]
    explanation = (
        "Transformer Self-Attention Architecture:\n"
        "1. Token embeddings are summed with positional encodings so sequence order is preserved.\n"
        "2. Learned projections map tokens into Query (Q), Key (K), and Value (V) vectors across multiple heads.\n"
        "3. Attention weights softmax(QK^T / sqrt(d_k)) aggregate contextual features from V.\n"
        "4. Residual skip connections, LayerNorm, and a two-layer MLP produce final next-token logits."
    )
    return "Transformer Self-Attention Architecture", svg, explanation, sources


def _diagram_cnn():
    nodes = [
        _svg_node(20, 74, 134, 70, "01 INPUT", "Image Tensor", "(H x W x 3 RGB)", False),
        _svg_node(180, 74, 150, 70, "02 CONV + RELU", "3x3 Feature Filters", "Edges & Textures", True),
        _svg_node(356, 74, 146, 70, "03 POOLING", "MaxPool 2x2", "Spatial Downsample", True),
        _svg_node(528, 74, 152, 70, "04 DEEP BLOCKS", "Conv + BatchNorm", "Object Parts", False),
        _svg_node(706, 74, 142, 70, "05 CLASSIFIER", "GAP + Dense", "Softmax Classes", False),
    ]
    arrows = [
        '<line x1="154" y1="109" x2="176" y2="109" stroke="#0369a1" stroke-width="1.8" marker-end="url(#arrowBlue)"/>',
        '<line x1="330" y1="109" x2="352" y2="109" stroke="#0369a1" stroke-width="1.8" marker-end="url(#arrowBlue)"/>',
        '<line x1="502" y1="109" x2="524" y2="109" stroke="#0369a1" stroke-width="1.8" marker-end="url(#arrowBlue)"/>',
        '<line x1="680" y1="109" x2="702" y2="109" stroke="#0369a1" stroke-width="1.8" marker-end="url(#arrowBlue)"/>',
    ]
    footer = (
        '<rect x="20" y="174" width="828" height="58" rx="8" fill="#f8fafc" stroke="#e2e8f0" stroke-width="1.2"/>'
        '<text x="36" y="197" font-size="11.5" font-weight="600" fill="#0f172a">Hierarchical Spatial Representation</text>'
        '<text x="36" y="216" font-size="11.5" fill="#475569">Early kernels detect edges/corners; deeper blocks compose semantic parts before Global Average Pooling &amp; classification.</text>'
    )
    svg = _svg_wrap(
        "Convolutional Neural Network (CNN) Pipeline",
        "Spatial convolution, non-linear activation, pooling, and dense classification",
        868,
        252,
        "".join(nodes + arrows) + footer,
    )
    sources = [
        {"title": "Stanford CS231n: Convolutional Neural Networks", "url": "https://cs231n.github.io/convolutional-networks/", "kind": "Course Notes"},
        {"title": "PyTorch Vision Models & Tutorials", "url": "https://pytorch.org/vision/stable/models.html", "kind": "Documentation"},
    ]
    explanation = (
        "Convolutional Neural Network (CNN) Architecture:\n"
        "1. Sliding 2D convolution filters preserve spatial locality and translation equivariance.\n"
        "2. ReLU activations introduce non-linearity while MaxPool reduces spatial resolution and compute.\n"
        "3. Global Average Pooling and a fully connected softmax head output class probabilities."
    )
    return "Convolutional Neural Network (CNN) Architecture", svg, explanation, sources


def _diagram_rag():
    nodes = [
        _svg_node(20, 74, 136, 70, "01 QUERY", "User Question", "Natural Language", False),
        _svg_node(182, 74, 148, 70, "02 EMBEDDING", "Dense Encoder", "Vector e_q in R^d", True),
        _svg_node(356, 74, 160, 70, "03 VECTOR DB", "ANN Cosine Search", "Top-K Doc Chunks", True),
        _svg_node(542, 74, 152, 70, "04 AUGMENT", "Prompt Builder", "Query + Context", False),
        _svg_node(720, 74, 136, 70, "05 SYNTHESIS", "LLM Generation", "Cited Grounded Reply", False),
    ]
    arrows = [
        '<line x1="156" y1="109" x2="178" y2="109" stroke="#0369a1" stroke-width="1.8" marker-end="url(#arrowBlue)"/>',
        '<line x1="330" y1="109" x2="352" y2="109" stroke="#0369a1" stroke-width="1.8" marker-end="url(#arrowBlue)"/>',
        '<line x1="516" y1="109" x2="538" y2="109" stroke="#0369a1" stroke-width="1.8" marker-end="url(#arrowBlue)"/>',
        '<line x1="694" y1="109" x2="716" y2="109" stroke="#0369a1" stroke-width="1.8" marker-end="url(#arrowBlue)"/>',
    ]
    footer = (
        '<rect x="20" y="174" width="836" height="58" rx="8" fill="#f8fafc" stroke="#e2e8f0" stroke-width="1.2"/>'
        '<text x="36" y="197" font-size="11.5" font-weight="600" fill="#0f172a">Offline Ingestion Pipeline</text>'
        '<text x="36" y="216" font-size="11.5" fill="#475569">Documents -&gt; Chunking (512 tokens) -&gt; Embedding Model -&gt; Vector Index (FAISS / pgvector) synced for live retrieval.</text>'
    )
    svg = _svg_wrap(
        "Retrieval-Augmented Generation (RAG) Pipeline",
        "Semantic vector retrieval combined with grounded LLM response synthesis",
        876,
        252,
        "".join(nodes + arrows) + footer,
    )
    sources = [
        {"title": "Retrieval-Augmented Generation Paper (arXiv:2005.11401)", "url": "https://arxiv.org/abs/2005.11401", "kind": "Research Paper"},
        {"title": "FAISS Vector Similarity Library", "url": "https://faiss.ai/", "kind": "Documentation"},
    ]
    explanation = (
        "RAG Pipeline Overview:\n"
        "1. The query is encoded into a dense semantic vector.\n"
        "2. Vector similarity search retrieves the top-K relevant document chunks.\n"
        "3. Retrieved passages are injected into the prompt so the LLM generates grounded, verifiable answers."
    )
    return "Retrieval-Augmented Generation (RAG) Pipeline", svg, explanation, sources


def _diagram_adaptive(query):
    clean_title = re.sub(
        r"^(?:generate|create|draw|show|provide|make)\s+(?:an?\s+)?(?:image|diagram|flowchart|workflow|architecture|pipeline)\s+(?:of|for)\s+",
        "",
        query.strip(),
        flags=re.IGNORECASE,
    ).strip()
    short_label = (clean_title[:48] + "...") if len(clean_title) > 50 else clean_title
    low = query.lower()

    if any(k in low for k in ["flask", "web", "http", "rest", "api", "fastapi"]):
        stages = [
            ("01 CLIENT", "HTTP Request", "JSON / Form Payload", False),
            ("02 ROUTER", "WSGI / Flask Route", "URL & Auth Validation", True),
            ("03 LOGIC", "Service Handler", "Model / Data Lookup", True),
            ("04 STORE", "Session / DB", "State Persistence", False),
            ("05 RESPONSE", "JSON / HTML View", "200 OK Payload", False),
        ]
        sources = [
            {"title": "Flask Official Documentation", "url": "https://flask.palletsprojects.com/", "kind": "Documentation"},
            {"title": "MDN HTTP Request Lifecycle", "url": "https://developer.mozilla.org/en-US/docs/Web/HTTP/Overview", "kind": "Reference"},
        ]
    elif any(k in low for k in ["intel", "npu", "openvino", "cpu", "gpu"]):
        stages = [
            ("01 MODEL", "ONNX / PyTorch", "FP16 / INT8 Graph", False),
            ("02 COMPILER", "OpenVINO IR", "Graph Optimization", True),
            ("03 SCHEDULER", "Device Plugin", "CPU / Arc GPU / NPU", True),
            ("04 EXECUTION", "Matrix Engines", "Low-Power Offload", False),
            ("05 OUTPUT", "Inference Tensor", "Real-Time Latency", False),
        ]
        sources = [
            {"title": "OpenVINO AI Toolkit Documentation", "url": "https://docs.openvino.ai/", "kind": "Documentation"},
            {"title": "Intel Core Ultra Architecture Overview", "url": "https://www.intel.com/content/www/us/en/products/details/processors/core-ultra.html", "kind": "Hardware Docs"},
        ]
    else:
        tokens = [w.capitalize() for w in re.findall(r"[a-zA-Z0-9]+", clean_title) if w.lower() not in STOP_WORDS][:3]
        domain_tag = " ".join(tokens) if tokens else "System"
        stages = [
            ("01 INPUT", "Ingestion Layer", f"{domain_tag} Inputs", False),
            ("02 PREPROCESS", "Validation & Parse", "Feature Normalization", True),
            ("03 CORE ENGINE", "Processing Stage", "Model / Logic Execution", True),
            ("04 VERIFY", "Evaluation & Check", "Quality & Constraints", False),
            ("05 OUTPUT", "Structured Result", "Actionable Delivery", False),
        ]
        sources = [
            {"title": "Google Machine Learning Crash Course", "url": "https://developers.google.com/machine-learning/crash-course", "kind": "Study Material"},
            {"title": "Scikit-Learn User Guide", "url": "https://scikit-learn.org/stable/user_guide.html", "kind": "Documentation"},
        ]

    nodes = []
    arrows = []
    x = 20
    w = 148
    gap = 22
    for idx, (tag, title, detail, accent) in enumerate(stages):
        nodes.append(_svg_node(x, 76, w, 72, tag, title, detail, accent))
        if idx < len(stages) - 1:
            ax1 = x + w
            ax2 = x + w + gap - 4
            arrows.append(f'<line x1="{ax1}" y1="112" x2="{ax2}" y2="112" stroke="#0369a1" stroke-width="1.8" marker-end="url(#arrowBlue)"/>')
        x += w + gap

    total_w = x - gap + 20
    svg = _svg_wrap(
        f"Architecture Workflow: {short_label or 'System Pipeline'}",
        "Adaptive end-to-end conceptual flowchart and study breakdown",
        total_w,
        180,
        "".join(nodes + arrows),
    )
    explanation = (
        f"Workflow Summary for '{clean_title or query}':\n"
        + "\n".join(f"{idx + 1}. {s[1]}: {s[2]}" for idx, s in enumerate(stages))
    )
    return f"Workflow: {short_label or 'System Pipeline'}", svg, explanation, sources


def build_study_diagram(user_message):
    low = user_message.lower()
    if any(k in low for k in ["transformer", "self-attention", "attention", "gpt", "llm"]):
        title, svg, text, sources = _diagram_transformer()
    elif any(k in low for k in ["cnn", "convolutional", "resnet", "image classification"]):
        title, svg, text, sources = _diagram_cnn()
    elif any(k in low for k in ["rag", "retrieval", "vector db", "vector database"]):
        title, svg, text, sources = _diagram_rag()
    elif any(k in low for k in ["neural", "deep learning", "backpropagation", "perceptron", "mlp"]):
        title, svg, text, sources = _diagram_neural_network()
    else:
        title, svg, text, sources = _diagram_adaptive(user_message)

    return {
        "reply": text,
        "diagram_title": title,
        "diagram_svg": svg,
        "sources": sources,
    }


# ---------------------------------------------------------------------------
# Live News Visuals & Headlines Lookup
# ---------------------------------------------------------------------------

def _extract_news_topic(user_message):
    cleaned = re.sub(
        r"^(?:please\s+)?(?:provide|give|show|find|get|fetch)\s+(?:me\s+)?(?:the\s+)?(?:latest\s+|today'?s\s+)?(?:images?\s+(?:of|for)\s+)?",
        "",
        user_message.strip(),
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(r"\b(news|headlines|breaking|updates?|images?|photos?|pictures?)\b", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" ?!.,")
    return cleaned


def _fetch_bing_news_rss(topic):
    q = topic if topic else "world technology india"
    items = []
    try:
        resp = requests.get(
            "https://www.bing.com/news/search",
            params={"q": q, "format": "rss"},
            headers=BROWSER_HEADERS,
            timeout=5,
        )
        if not resp.ok:
            return []
        root = ET.fromstring(resp.text)
        for it in root.findall(".//item")[:6]:
            title = html.unescape((it.findtext("title") or "").strip())
            link = (it.findtext("link") or "").strip()
            pub = (it.findtext("pubDate") or "").strip()
            desc = html.unescape(re.sub(r"<[^>]+>", "", (it.findtext("description") or "").strip()))
            img_url = ""
            src_name = "Bing News"
            for child in it:
                tag_low = child.tag.lower()
                if tag_low.endswith("image") and child.text:
                    img_url = child.text.strip().replace("http://", "https://")
                elif tag_low.endswith("source") and child.text:
                    src_name = child.text.strip()
            if title and link:
                items.append({
                    "title": title,
                    "url": link,
                    "source": src_name,
                    "published": pub[:22],
                    "summary": desc[:160],
                    "image_url": _proxy_image_url(img_url) if img_url else "",
                })
    except Exception:
        pass
    return items


def _fetch_bbc_rss(topic):
    low = (topic or "").lower()
    feed_url = (
        "https://feeds.bbci.co.uk/news/technology/rss.xml"
        if any(k in low for k in ["tech", "ai", "intel", "chip", "science", "software"])
        else "https://feeds.bbci.co.uk/news/rss.xml"
    )
    items = []
    try:
        resp = requests.get(feed_url, headers=BROWSER_HEADERS, timeout=5)
        if not resp.ok:
            return []
        root = ET.fromstring(resp.text)
        for it in root.findall(".//item")[:5]:
            title = html.unescape((it.findtext("title") or "").strip())
            link = (it.findtext("link") or "").strip()
            pub = (it.findtext("pubDate") or "").strip()
            desc = html.unescape(re.sub(r"<[^>]+>", "", (it.findtext("description") or "").strip()))
            thumb = ""
            for el in it.iter():
                if el.tag.endswith("thumbnail") or el.tag.endswith("content") or el.tag.endswith("enclosure"):
                    if el.attrib.get("url"):
                        thumb = el.attrib["url"]
                        break
            if title and link:
                items.append({
                    "title": title,
                    "url": link,
                    "source": "BBC News",
                    "published": pub[:22],
                    "summary": desc[:160],
                    "image_url": _proxy_image_url(thumb) if thumb else "",
                })
    except Exception:
        pass
    return items


def _fetch_google_news_rss(topic):
    url = (
        f"https://news.google.com/rss/search?q={urllib.parse.quote_plus(topic)}&hl=en-IN&gl=IN&ceid=IN:en"
        if topic
        else "https://news.google.com/rss?hl=en-IN&gl=IN&ceid=IN:en"
    )
    items = []
    try:
        resp = requests.get(url, headers=BROWSER_HEADERS, timeout=5)
        if not resp.ok:
            return []
        root = ET.fromstring(resp.text)
        for it in root.findall(".//item")[:5]:
            title = html.unescape((it.findtext("title") or "").strip())
            link = (it.findtext("link") or "").strip()
            pub = (it.findtext("pubDate") or "").strip()
            src_name = (it.findtext("source") or "Google News").strip()
            if title and link:
                items.append({
                    "title": title,
                    "url": link,
                    "source": src_name,
                    "published": pub[:22],
                    "summary": "",
                    "image_url": "",
                })
    except Exception:
        pass
    return items


def lookup_live_news(user_message):
    topic = _extract_news_topic(user_message)
    with ThreadPoolExecutor(max_workers=3) as pool:
        f_bbc = pool.submit(_fetch_bbc_rss, topic)
        f_bing = pool.submit(_fetch_bing_news_rss, topic)
        f_gn = pool.submit(_fetch_google_news_rss, topic)
        bbc_items = f_bbc.result()
        bing_items = f_bing.result()
        gn_items = f_gn.result()

    combined = []
    seen_titles = set()
    # Prioritize items with verified thumbnails first (BBC + Bing News), then Google News
    for item in bbc_items + bing_items + gn_items:
        norm = re.sub(r"[^a-z0-9]", "", item["title"].lower())[:45]
        if norm and norm not in seen_titles:
            seen_titles.add(norm)
            combined.append(item)

    combined.sort(key=lambda x: 0 if x.get("image_url") else 1)
    top_items = combined[:6]

    sources = [
        {"title": f"{it['source']}: {it['title'][:75]}", "url": it["url"], "kind": "News Article"}
        for it in top_items
    ]
    sources.append({
        "title": "Google News Live Feed",
        "url": "https://news.google.com/",
        "kind": "Feed",
    })
    sources.append({
        "title": "BBC News",
        "url": "https://www.bbc.com/news",
        "kind": "Feed",
    })

    if top_items:
        headline_list = "\n".join(f"- {it['title']} ({it['source']})" for it in top_items[:4])
        heading = f"Latest verified headlines{f' for {topic}' if topic else ''}:"
        reply = f"{heading}\n{headline_list}"
    else:
        reply = "Unable to retrieve live RSS news feeds at this moment. Use the BBC or Google News links below."

    return {
        "reply": reply,
        "news_items": top_items,
        "sources": sources,
        "topic_override": f"Live News: {topic.title()}" if topic else "Live News Headlines",
    }


# ---------------------------------------------------------------------------
# AI Image Prompt Extraction & Synthesis
# ---------------------------------------------------------------------------

def _extract_image_prompt(user_message):
    cleaned = re.sub(
        r"^(?:please\s+)?(?:generate|create|draw|paint|make|render|synthesize|provide|show)\s+"
        r"(?:me\s+)?(?:an?\s+)?(?:ai\s+)?(?:image|art|artwork|illustration|picture|scene|photo)\s+"
        r"(?:of|showing|depicting|with)?\s*",
        "",
        user_message.strip(),
        flags=re.IGNORECASE,
    ).strip()
    return cleaned or user_message.strip()


def _fallback_svg_artwork(prompt):
    safe = html.escape(prompt[:70])
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 768 432" width="768" height="432">'
        '<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0%" stop-color="#f0f9ff"/><stop offset="100%" stop-color="#e0f2fe"/>'
        '</linearGradient></defs>'
        '<rect width="768" height="432" fill="url(#bg)"/>'
        '<circle cx="580" cy="140" r="85" fill="#bae6fd" opacity="0.7"/>'
        '<rect x="64" y="250" width="640" height="120" rx="12" fill="#ffffff" stroke="#cbd5e1"/>'
        '<text x="88" y="292" font-family="sans-serif" font-size="14" font-weight="600" fill="#0369a1">AI IMAGE SYNTHESIS FALLBACK PREVIEW</text>'
        f'<text x="88" y="324" font-family="sans-serif" font-size="18" font-weight="600" fill="#0f172a">{safe}</text>'
        '<text x="88" y="350" font-family="sans-serif" font-size="13" fill="#475569">Remote diffusion endpoint timed out; retry or refine prompt.</text>'
        '</svg>'
    )
    return svg.encode("utf-8")


# ---------------------------------------------------------------------------
# LLM Text Generation
# ---------------------------------------------------------------------------

def _call_hf_gradio_llm(user_message, history, target_lang="en"):
    lang_instruction = ""
    if target_lang in ("ta", "hi", "ml", "kn"):
        lang_instruction = f" Respond strictly in {LANGUAGE_NAME_ENGLISH[target_lang]}."
    context_lines = [
        "System: You are Intel AI Assistant, a helpful, concise, accurate AI assistant for coding, AI/ML, science, Intel architecture, and general questions."
        + lang_instruction
    ]
    for turn in history[-3:]:
        context_lines.append(f"User: {turn.get('user', '')[:250]}")
        context_lines.append(f"Assistant: {turn.get('bot', '')[:350]}")
    context_lines.append(f"User: {user_message}")
    context_lines.append("Assistant:")
    prompt = "\n".join(context_lines)

    for base in HF_LLM_ENDPOINTS:
        try:
            init_resp = requests.post(
                f"{base}/gradio_api/call/generate",
                json={"data": [prompt, 380, 0.6, 0.9, 50, 1.15]},
                timeout=5,
            )
            if not init_resp.ok:
                continue
            event_id = init_resp.json().get("event_id")
            if not event_id:
                continue

            stream_resp = requests.get(
                f"{base}/gradio_api/call/generate/{event_id}",
                timeout=12,
            )
            if not stream_resp.ok:
                continue

            last_event = None
            last_data = None
            for line in stream_resp.text.splitlines():
                if line.startswith("event:"):
                    last_event = line[6:].strip()
                elif line.startswith("data:"):
                    last_data = line[5:].strip()

            if last_event == "complete" and last_data:
                parsed = json.loads(last_data)
                if isinstance(parsed, list) and parsed and isinstance(parsed[0], str):
                    reply = parsed[0].strip()
                    if reply:
                        return reply
        except Exception:
            continue
    return ""


def get_intelligent_fallback(user_text, target_lang="en"):
    text = user_text.lower()
    native = NATIVE_FALLBACKS.get(target_lang)
    if any(k in text for k in ["hello", "hi", "hey", "வணக்கம்", "नमस्ते", "നമസ്കാരം", "ನಮಸ್ಕಾರ"]):
        if native:
            return native["hello"]
        return "Hello. I am your Intel AI Assistant. How can I help you today with computing, artificial intelligence, places, news, or visual architecture diagrams?"
    if any(k in text for k in ["intel", "processor", "core", "xeon", "arc", "npu"]):
        if native:
            return native["intel"]
        return "Intel develops high-performance computing hardware including Intel Core Ultra processors, Xeon Scalable server CPUs, and Intel Arc graphics with integrated neural processing units (NPUs) for local AI acceleration."
    if any(k in text for k in ["ai", "machine learning", "deep learning", "neural", "transformer"]):
        if native:
            return native["ai"]
        return "Modern AI systems leverage neural network architectures, transformers, and deep learning algorithms to learn complex patterns from data across computer vision, NLP, and predictive analytics."
    if any(k in text for k in ["python", "flask", "code", "programming", "debug"]):
        if native:
            return native["python"]
        return "Python underpins most AI and backend services, combining PyTorch, TensorFlow, and Scikit-Learn with web frameworks such as Flask and FastAPI for clean REST inference APIs."
    base = f"Received your question on '{user_text}'. Intel AI Assistant can walk through architecture trade-offs, implementation patterns, or debugging steps."
    if target_lang in ("ta", "hi", "ml", "kn"):
        translated = translate_text(base, target_lang)
        if detect_script_language(translated) == target_lang:
            return translated
        return native["generic"]
    return base


def _get_curated_sources_for_chat(user_message):
    low = user_message.lower()
    sources = []
    if any(k in low for k in ["intel", "npu", "core ultra", "xeon", "arc", "openvino"]):
        sources.append({"title": "Intel Developer Zone", "url": "https://www.intel.com/content/www/us/en/developer/overview.html", "kind": "Documentation"})
        sources.append({"title": "OpenVINO Toolkit Docs", "url": "https://docs.openvino.ai/", "kind": "Documentation"})
    if any(k in low for k in ["flask", "python", "debug", "session"]):
        sources.append({"title": "Flask Documentation", "url": "https://flask.palletsprojects.com/", "kind": "Documentation"})
    if any(k in low for k in ["transformer", "neural", "deep learning", "pytorch", "attention"]):
        sources.append({"title": "PyTorch Documentation", "url": "https://pytorch.org/docs/stable/index.html", "kind": "Documentation"})
        sources.append({"title": "Hugging Face Learn", "url": "https://huggingface.co/learn", "kind": "Study Material"})
    return sources


def generate_bot_reply(user_message, history, target_lang="en"):
    lang_note = ""
    if target_lang in ("ta", "hi", "ml", "kn"):
        lang_note = f" Always reply in {LANGUAGE_NAME_ENGLISH[target_lang]} using native script."

    if API_KEY and not API_KEY.startswith("your_"):
        try:
            messages = [
                {
                    "role": "system",
                    "content": (
                        "You are Intel AI Assistant, a smart, fast, and helpful AI chatbot. "
                        "Provide concise, accurate, and insightful answers to questions." + lang_note
                    ),
                }
            ]
            for turn in history[-3:]:
                messages.append({"role": "user", "content": turn.get("user", "")})
                messages.append({"role": "assistant", "content": turn.get("bot", "")})
            messages.append({"role": "user", "content": user_message})

            response = requests.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": "openai/gpt-4o-mini",
                    "messages": messages,
                },
                timeout=9,
            )
            data = response.json()
            if "choices" in data and len(data["choices"]) > 0:
                out = data["choices"][0]["message"]["content"]
                return translate_text(out, target_lang) if target_lang != "en" else out
        except Exception:
            pass

    live_reply = _call_hf_gradio_llm(user_message, history, target_lang=target_lang)
    if live_reply:
        return translate_text(live_reply, target_lang) if target_lang != "en" else live_reply

    return get_intelligent_fallback(user_message, target_lang=target_lang)


def process_multimodal_request(user_message, history, requested_lang="auto", explicit_mode="auto"):
    """Dispatch request through place, diagram, news, AI image, or chat pipelines."""
    target_lang = resolve_target_language(requested_lang, user_message)
    intent = classify_intent(user_message, explicit_mode=explicit_mode)

    result = {
        "intent": intent,
        "language": target_lang,
        "reply": "",
        "media": [],
        "sources": [],
        "map_data": None,
        "diagram_svg": "",
        "diagram_title": "",
        "news_items": [],
        "topic_override": "",
        "engine": "Intel Multimodal Pipeline",
    }

    if intent == "diagram":
        diag = build_study_diagram(user_message)
        reply = translate_text(diag["reply"], target_lang) if target_lang != "en" else diag["reply"]
        result["reply"] = reply
        result["diagram_svg"] = diag["diagram_svg"]
        result["diagram_title"] = diag["diagram_title"]
        result["sources"] = diag["sources"]
        result["engine"] = "Study Architecture Diagram Engine"
        return result

    if intent == "place":
        place = lookup_real_place(user_message)
        reply = translate_text(place["reply"], target_lang) if target_lang != "en" else place["reply"]
        result["reply"] = reply
        result["media"] = place["media"]
        result["map_data"] = place["map_data"]
        result["sources"] = place["sources"]
        result["topic_override"] = place.get("topic_override", "")
        result["engine"] = "OpenStreetMap + Wikimedia Place Lookup"
        return result

    if intent == "news":
        news = lookup_live_news(user_message)
        reply = translate_text(news["reply"], target_lang) if target_lang != "en" else news["reply"]
        result["reply"] = reply
        result["news_items"] = news["news_items"]
        result["sources"] = news["sources"]
        result["topic_override"] = news.get("topic_override", "")
        result["engine"] = "Live News RSS Visual Aggregator"
        return result

    if intent == "ai_image":
        img_prompt = _extract_image_prompt(user_message)
        gen_url = "/api/generate-image?prompt=" + urllib.parse.quote_plus(img_prompt)
        summary = f"Synthesizing AI visual for: '{img_prompt}'."
        reply = translate_text(summary, target_lang) if target_lang != "en" else summary
        result["reply"] = reply
        result["media"] = [{
            "type": "generated_image",
            "url": gen_url,
            "raw_url": gen_url,
            "title": img_prompt,
            "caption": "AI Image Synthesis (FLUX.1-schnell / SD 3.5)",
            "source_name": "AI Image Synthesis",
            "source_url": gen_url,
        }]
        result["topic_override"] = f"AI Image: {img_prompt[:28]}"
        result["engine"] = "AI Image Synthesis"
        return result

    # Standard Q&A
    reply = generate_bot_reply(user_message, history, target_lang=target_lang)
    result["reply"] = reply
    result["sources"] = _get_curated_sources_for_chat(user_message)
    result["engine"] = "OpenRouter" if (API_KEY and not API_KEY.startswith("your_")) else "Intel Inference Pipeline"
    return result


# ---------------------------------------------------------------------------
# Flask Routes
# ---------------------------------------------------------------------------

@app.route("/health")
def health():
    return jsonify({"status": "ok", "service": "Intel AI Assistant"})


@app.route("/")
def home():
    history = _get_history()
    return render_template(
        "index.html",
        chat_history=history,
        chat_topic=_get_topic(history),
    )


@app.route("/chat", methods=["POST"])
def chat():
    history = _get_history()
    user_message = request.form.get("message", "").strip()

    if not user_message:
        return render_template(
            "index.html",
            chat_history=history,
            chat_topic=_get_topic(history),
        )

    outcome = process_multimodal_request(user_message, history)
    history.append({"user": user_message, "bot": outcome["reply"]})
    topic = _save_history(history, topic=outcome.get("topic_override") or None)

    return render_template(
        "index.html",
        chat_history=_get_history(),
        chat_topic=topic,
    )


@app.route("/api/topic", methods=["POST"])
def api_topic():
    payload = request.get_json(silent=True) or {}
    messages = _normalize_messages(payload.get("messages"))
    if not messages:
        messages = _get_history()
    message = str(payload.get("message", "")).strip()
    topic = predict_conversation_topic(messages, fallback_text=message)
    return jsonify({"topic": topic})


@app.route("/api/session/restore", methods=["POST"])
def api_session_restore():
    payload = request.get_json(silent=True) or {}
    messages = _normalize_messages(payload.get("messages"))
    requested_topic = str(payload.get("topic", "")).strip()
    if not messages:
        session.pop("chat_history", None)
        session.pop("chat_topic", None)
        session.modified = True
        return jsonify({"ok": True, "history": [], "topic": "New conversation"})

    topic = requested_topic or predict_conversation_topic(messages)
    resolved = _save_history(messages, topic=topic)
    return jsonify({"ok": True, "history": _get_history(), "topic": resolved})


@app.route("/api/chat", methods=["POST"])
def api_chat():
    payload = request.get_json(silent=True) or {}
    user_message = str(payload.get("message", "")).strip()
    if not user_message:
        return jsonify({"error": "Message cannot be empty"}), 400
    history = _resolve_context_history(payload)
    requested_lang = payload.get("language", "auto")
    explicit_mode = payload.get("mode", "auto")

    outcome = process_multimodal_request(
        user_message,
        history,
        requested_lang=requested_lang,
        explicit_mode=explicit_mode,
    )
    full_history = history + [{"user": user_message, "bot": outcome["reply"]}]
    topic = _save_history(full_history, topic=outcome.get("topic_override") or None)
    return jsonify({
        "reply": outcome["reply"],
        "history": _get_history(),
        "topic": topic,
        "intent": outcome["intent"],
        "language": outcome["language"],
        "media": outcome["media"],
        "sources": outcome["sources"],
        "map_data": outcome["map_data"],
        "diagram_svg": outcome["diagram_svg"],
        "diagram_title": outcome["diagram_title"],
        "news_items": outcome["news_items"],
        "engine": outcome["engine"],
    })


@app.route("/api/chat/start", methods=["POST"])
def api_chat_start():
    payload = request.get_json(silent=True) or {}
    user_message = str(payload.get("message", "")).strip()
    if not user_message:
        return jsonify({"error": "Message cannot be empty"}), 400
    history = _resolve_context_history(payload)
    requested_lang = payload.get("language", "auto")
    explicit_mode = payload.get("mode", "auto")
    target_lang = resolve_target_language(requested_lang, user_message)
    intent = classify_intent(user_message, explicit_mode=explicit_mode)
    predicted_topic = predict_conversation_topic(history, fallback_text=user_message)

    # Multimodal pipelines or OpenRouter or explicit native-script requests complete immediately
    if intent in ("place", "diagram", "news", "ai_image") or (API_KEY and not API_KEY.startswith("your_")):
        outcome = process_multimodal_request(
            user_message,
            history,
            requested_lang=requested_lang,
            explicit_mode=explicit_mode,
        )
        full_history = history + [{"user": user_message, "bot": outcome["reply"]}]
        topic = _save_history(full_history, topic=outcome.get("topic_override") or None)
        return jsonify({
            "done": True,
            "reply": outcome["reply"],
            "engine": outcome["engine"],
            "topic": topic,
            "intent": outcome["intent"],
            "language": outcome["language"],
            "media": outcome["media"],
            "sources": outcome["sources"],
            "map_data": outcome["map_data"],
            "diagram_svg": outcome["diagram_svg"],
            "diagram_title": outcome["diagram_title"],
            "news_items": outcome["news_items"],
        })

    # Standard text chat: try fast HF Gradio first, then AI Horde async, then fallback
    hf_reply = _call_hf_gradio_llm(user_message, history, target_lang=target_lang)
    if hf_reply:
        final_reply = translate_text(hf_reply, target_lang) if target_lang != "en" else hf_reply
        full_history = history + [{"user": user_message, "bot": final_reply}]
        topic = _save_history(full_history)
        return jsonify({
            "done": True,
            "reply": final_reply,
            "engine": "Hugging Face Space",
            "topic": topic,
            "intent": "chat",
            "language": target_lang,
            "sources": _get_curated_sources_for_chat(user_message),
        })

    if target_lang == "en":
        context_lines = [
            "### System:\nYou are Intel AI Assistant, a knowledgeable, concise, and helpful assistant for AI, ML, software engineering, Intel hardware, science, and general topics.\n"
        ]
        for turn in history[-3:]:
            context_lines.append(f"### User:\n{turn.get('user', '')[:250]}")
            context_lines.append(f"### Assistant:\n{turn.get('bot', '')[:350]}")
        context_lines.append(f"### User:\n{user_message}\n### Assistant:")
        prompt = "\n".join(context_lines)

        try:
            r = requests.post(
                "https://aihorde.net/api/v2/generate/text/async",
                headers={
                    "apikey": "0000000000",
                    "Content-Type": "application/json",
                    "Client-Agent": "IntelAIAssistant:2.0:portfolio",
                },
                json={
                    "prompt": prompt,
                    "params": {
                        "max_length": 220,
                        "max_context_length": 1024,
                        "temperature": 0.55,
                        "top_p": 0.9,
                        "stop_sequence": ["### User:", "### System:"],
                    },
                },
                timeout=5,
            )
            data = r.json()
            if r.ok and data.get("id"):
                return jsonify({
                    "done": False,
                    "job_id": data["id"],
                    "topic": predicted_topic,
                    "intent": "chat",
                    "language": target_lang,
                    "sources": _get_curated_sources_for_chat(user_message),
                })
        except Exception:
            pass

    fallback = get_intelligent_fallback(user_message, target_lang=target_lang)
    full_history = history + [{"user": user_message, "bot": fallback}]
    topic = _save_history(full_history)
    return jsonify({
        "done": True,
        "reply": fallback,
        "engine": "Intel Local Fallback",
        "topic": topic,
        "intent": "chat",
        "language": target_lang,
        "sources": _get_curated_sources_for_chat(user_message),
    })


@app.route("/api/chat/status/<job_id>")
def api_chat_status(job_id):
    try:
        r = requests.get(
            f"https://aihorde.net/api/v2/generate/text/status/{job_id}",
            timeout=6,
        )
        data = r.json()
        if data.get("done") and data.get("generations"):
            raw = str(data["generations"][0].get("text", "")).strip()
            for marker in ("### User:", "### System:", "User:"):
                if marker in raw:
                    raw = raw.split(marker, 1)[0].strip()
            if raw:
                return jsonify({
                    "done": True,
                    "reply": raw,
                    "model": data["generations"][0].get("model", "Distributed LLM"),
                })
        return jsonify({
            "done": False,
            "wait_time": data.get("wait_time", 0),
            "queue_position": data.get("queue_position", 0),
        })
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502


@app.route("/api/chat/save", methods=["POST"])
def api_chat_save():
    payload = request.get_json(silent=True) or {}
    user_message = str(payload.get("user", "")).strip()
    bot_reply = str(payload.get("bot", "")).strip()
    requested_topic = str(payload.get("topic", "")).strip() or None
    history = _resolve_context_history(payload)
    if user_message and bot_reply:
        history = history + [{"user": user_message, "bot": bot_reply}]
        topic = _save_history(history, topic=requested_topic)
    else:
        topic = _get_topic(history)
    return jsonify({"ok": True, "history": _get_history(), "topic": topic})


@app.route("/api/image-proxy")
def api_image_proxy():
    raw_url = request.args.get("url", "").strip()
    if not raw_url or not _is_safe_public_url(raw_url):
        return jsonify({"error": "Invalid or disallowed image URL"}), 400

    headers = dict(BROWSER_HEADERS)
    if "openstreetmap.org" in raw_url or "wikimedia.org" in raw_url or "wikipedia.org" in raw_url:
        headers = dict(OSM_HEADERS)

    try:
        resp = requests.get(raw_url, headers=headers, timeout=8, stream=True)
        if not resp.ok:
            return jsonify({"error": f"Upstream status {resp.status_code}"}), 502
        ctype = resp.headers.get("Content-Type", "").split(";")[0].strip().lower()
        content = resp.content[:5 * 1024 * 1024]
        if not ctype.startswith("image/"):
            # Allow octet-stream only if magic bytes match common raster formats
            if content.startswith(b"\xff\xd8\xff"):
                ctype = "image/jpeg"
            elif content.startswith(b"\x89PNG"):
                ctype = "image/png"
            elif content[:4] == b"RIFF" and content[8:12] == b"WEBP":
                ctype = "image/webp"
            elif content.startswith(b"GIF8"):
                ctype = "image/gif"
            else:
                return jsonify({"error": "Upstream response is not an image"}), 415
        out = Response(content, mimetype=ctype)
        out.headers["Cache-Control"] = "public, max-age=3600"
        return out
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502


def _parse_gradio_image_event(stream_text):
    last_event = None
    last_data = None
    for line in stream_text.splitlines():
        if line.startswith("event:"):
            last_event = line[6:].strip()
        elif line.startswith("data:"):
            last_data = line[5:].strip()
    if last_event == "complete" and last_data:
        try:
            parsed = json.loads(last_data)
            if isinstance(parsed, list) and parsed:
                first = parsed[0]
                if isinstance(first, dict) and first.get("url"):
                    return str(first["url"])
        except Exception:
            pass
    return ""


def _call_hf_image_space(label, endpoint, payload_data):
    try:
        init_resp = requests.post(
            endpoint,
            json={"data": payload_data},
            timeout=5,
        )
        if not init_resp.ok:
            return None, "", ""
        event_id = init_resp.json().get("event_id")
        if not event_id:
            return None, "", ""
        stream_resp = requests.get(f"{endpoint}/{event_id}", timeout=8)
        if not stream_resp.ok:
            return None, "", ""
        file_url = _parse_gradio_image_event(stream_resp.text)
        if file_url:
            img_resp = requests.get(file_url, headers=BROWSER_HEADERS, timeout=6)
            ctype = img_resp.headers.get("Content-Type", "").split(";")[0].strip().lower()
            if not ctype.startswith("image/") and file_url.endswith(".webp"):
                ctype = "image/webp"
            if img_resp.ok and ctype.startswith("image/") and len(img_resp.content) > 1500:
                return img_resp.content, ctype, label
    except Exception:
        pass
    return None, "", ""


def _call_pollinations_image(prompt, width, height):
    encoded_prompt = urllib.parse.quote(prompt, safe="")
    pollinations_url = (
        f"https://image.pollinations.ai/prompt/{encoded_prompt}"
        f"?width={width}&height={height}&nologo=true"
    )
    try:
        resp = requests.get(pollinations_url, headers=BROWSER_HEADERS, timeout=9)
        ctype = resp.headers.get("Content-Type", "").split(";")[0].strip().lower()
        if resp.ok and ctype.startswith("image/") and len(resp.content) > 1500:
            return resp.content, ctype, "pollinations"
    except Exception:
        pass
    return None, "", ""


def _race_image_providers(prompt, width, height):
    pool = ThreadPoolExecutor(max_workers=3)
    futures = [
        pool.submit(
            _call_hf_image_space,
            "hf-flux-schnell",
            "https://black-forest-labs-flux-1-schnell.hf.space/gradio_api/call/infer",
            [prompt, 0, True, width, height, 4],
        ),
        pool.submit(
            _call_hf_image_space,
            "hf-sd35-turbo",
            "https://stabilityai-stable-diffusion-3-5-large-turbo.hf.space/gradio_api/call/infer",
            [prompt, "", 0, True, width, height, 0.0, 4],
        ),
        pool.submit(_call_pollinations_image, prompt, width, height),
    ]
    try:
        for fut in as_completed(futures, timeout=10):
            try:
                img_bytes, ctype, label = fut.result()
                if img_bytes:
                    return img_bytes, ctype, label
            except Exception:
                continue
    except Exception:
        pass
    finally:
        pool.shutdown(wait=False, cancel_futures=True)
    return None, "", ""


@app.route("/api/generate-image", methods=["GET", "POST"])
def api_generate_image():
    if request.method == "POST":
        payload = request.get_json(silent=True) or {}
        prompt = str(payload.get("prompt", "")).strip()
        width = int(payload.get("width", 768))
        height = int(payload.get("height", 512))
    else:
        prompt = request.args.get("prompt", "").strip()
        width = int(request.args.get("width", 768))
        height = int(request.args.get("height", 512))

    if not prompt:
        return jsonify({"error": "Prompt cannot be empty"}), 400

    width = max(256, min(width, 1024))
    height = max(256, min(height, 1024))

    img_bytes, img_ctype, img_label = _race_image_providers(prompt, width, height)
    if img_bytes:
        out = Response(img_bytes, mimetype=img_ctype)
        out.headers["Cache-Control"] = "public, max-age=3600"
        out.headers["X-Image-Source"] = img_label
        return out

    svg_bytes = _fallback_svg_artwork(prompt)
    out = Response(svg_bytes, mimetype="image/svg+xml")
    out.headers["Cache-Control"] = "no-store"
    out.headers["X-Image-Source"] = "svg-fallback"
    return out


@app.route("/api/tts", methods=["GET", "POST"])
def api_tts():
    if request.method == "POST":
        payload = request.get_json(silent=True) or {}
        text = str(payload.get("text", "")).strip()
        lang = str(payload.get("lang", "auto")).strip().lower()
    else:
        text = request.args.get("text", "").strip()
        lang = request.args.get("lang", "auto").strip().lower()

    if not text:
        return jsonify({"error": "Text cannot be empty"}), 400

    resolved_lang = resolve_target_language(lang, text)
    audio_bytes = synthesize_tts_mp3(text, resolved_lang)
    if not audio_bytes:
        return jsonify({"error": "TTS synthesis unavailable"}), 502

    out = Response(audio_bytes, mimetype="audio/mpeg")
    out.headers["Content-Disposition"] = 'inline; filename="reply.mp3"'
    out.headers["X-TTS-Lang"] = resolved_lang
    out.headers["Cache-Control"] = "no-store"
    return out


@app.route("/clear", methods=["GET", "POST"])
def clear():
    session.pop("chat_history", None)
    session.pop("chat_topic", None)
    session.modified = True
    accept = request.headers.get("Accept", "")
    if request.args.get("format") == "json" or (
        "application/json" in accept and "text/html" not in accept
    ):
        return jsonify({"ok": True, "chat_history": [], "topic": "New conversation"})
    return render_template(
        "index.html",
        chat_history=[],
        chat_topic="New conversation",
    )


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
