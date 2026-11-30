import json
import os
import re
from collections import Counter
import requests
from flask import Flask, jsonify, render_template, request, session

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

GREETING_WORDS = {
    "hi", "hello", "hey", "greetings", "good morning", "good afternoon",
    "good evening", "thanks", "thank you", "ok", "okay", "cool", "sure",
}

STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "but", "by", "can", "could",
    "did", "do", "does", "explain", "for", "from", "get", "give", "had",
    "has", "have", "help", "how", "i", "if", "in", "into", "is", "it",
    "its", "just", "know", "like", "make", "me", "more", "my", "need",
    "of", "on", "or", "our", "please", "show", "so", "some", "tell",
    "that", "the", "their", "them", "then", "there", "these", "they",
    "this", "to", "us", "use", "using", "want", "was", "we", "what",
    "when", "where", "which", "who", "why", "will", "with", "would", "you", "your",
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
    ("Deep Learning & Neural Nets", [], ["pytorch", "tensorflow", "neural network", "backpropagation", "gradient descent", "deep learning"], 1, 5),
    ("Machine Learning Modeling", [], ["machine learning", "scikit-learn", "random forest", "isolation forest", "classification", "regression", "tf-idf"], 1, 4),
    ("Frontend Web Development", [], ["javascript", "typescript", "react", "next.js", "html", "css", "localstorage"], 1, 4),
    ("Database Design & Queries", [], ["sql", "postgresql", "mysql", "sqlite", "mongodb", "redis", "database", "schema"], 1, 4),
    ("Cloud & Serverless Deployment", [], ["vercel", "serverless", "docker", "kubernetes", "aws"], 1, 4),
    ("Security & Authentication", [], ["jwt", "oauth", "authentication", "encryption", "tls", "vulnerability"], 1, 4),
    ("Algorithms & Systems Design", [], ["algorithm", "data structure", "big o", "concurrency", "binary tree"], 1, 4),
]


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

    # Deterministic keyword extraction from substantive user messages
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

    # Prefer recurring keywords across turns, preserving natural order among top picks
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


def _call_hf_gradio_llm(user_message, history):
    context_lines = [
        "System: You are Intel AI Assistant, a helpful, concise, accurate AI assistant for coding, AI/ML, science, Intel architecture, and general questions."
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
                timeout=6,
            )
            if not init_resp.ok:
                continue
            event_id = init_resp.json().get("event_id")
            if not event_id:
                continue

            stream_resp = requests.get(
                f"{base}/gradio_api/call/generate/{event_id}",
                timeout=14,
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


def get_intelligent_fallback(user_text):
    text = user_text.lower()
    if any(k in text for k in ["hello", "hi", "hey"]):
        return "Hello. I am your Intel AI Assistant. How can I help you today with computing, artificial intelligence, or software engineering?"
    if any(k in text for k in ["intel", "processor", "core", "xeon", "arc", "npu"]):
        return "Intel develops high-performance computing hardware including Intel Core Ultra processors, Xeon Scalable server CPUs, and Intel Arc graphics with integrated neural processing units (NPUs) for local AI acceleration."
    if any(k in text for k in ["ai", "machine learning", "deep learning", "neural", "transformer"]):
        return "Modern AI systems leverage neural network architectures, transformers, and deep learning algorithms to learn complex patterns from data across computer vision, NLP, and predictive analytics."
    if any(k in text for k in ["python", "flask", "code", "programming", "debug"]):
        return "Python underpins most AI and backend services, combining PyTorch, TensorFlow, and Scikit-Learn with web frameworks such as Flask and FastAPI for clean REST inference APIs."
    return f"Received your question on '{user_text}'. Intel AI Assistant can walk through architecture trade-offs, implementation patterns, or debugging steps."


def generate_bot_reply(user_message, history):
    if API_KEY and not API_KEY.startswith("your_"):
        try:
            messages = [
                {
                    "role": "system",
                    "content": "You are Intel AI Assistant, a smart, fast, and helpful AI chatbot. Provide concise, accurate, and insightful answers to questions.",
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
                return data["choices"][0]["message"]["content"]
        except Exception:
            pass

    live_reply = _call_hf_gradio_llm(user_message, history)
    if live_reply:
        return live_reply

    return get_intelligent_fallback(user_message)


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

    bot_reply = generate_bot_reply(user_message, history)
    history.append({"user": user_message, "bot": bot_reply})
    topic = _save_history(history)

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
    bot_reply = generate_bot_reply(user_message, history)
    full_history = history + [{"user": user_message, "bot": bot_reply}]
    topic = _save_history(full_history)
    return jsonify({
        "reply": bot_reply,
        "history": _get_history(),
        "topic": topic,
    })


@app.route("/api/chat/start", methods=["POST"])
def api_chat_start():
    payload = request.get_json(silent=True) or {}
    user_message = str(payload.get("message", "")).strip()
    if not user_message:
        return jsonify({"error": "Message cannot be empty"}), 400
    history = _resolve_context_history(payload)
    predicted_topic = predict_conversation_topic(history, fallback_text=user_message)

    if API_KEY and not API_KEY.startswith("your_"):
        reply = generate_bot_reply(user_message, history)
        full_history = history + [{"user": user_message, "bot": reply}]
        topic = _save_history(full_history)
        return jsonify({
            "done": True,
            "reply": reply,
            "engine": "OpenRouter",
            "topic": topic,
        })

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
                "Client-Agent": "IntelAIAssistant:1.0:portfolio",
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
            timeout=6,
        )
        data = r.json()
        if r.ok and data.get("id"):
            return jsonify({
                "done": False,
                "job_id": data["id"],
                "topic": predicted_topic,
            })
    except Exception:
        pass

    fallback = get_intelligent_fallback(user_message)
    full_history = history + [{"user": user_message, "bot": fallback}]
    topic = _save_history(full_history)
    return jsonify({
        "done": True,
        "reply": fallback,
        "engine": "Intel Local Fallback",
        "topic": topic,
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
    history = _resolve_context_history(payload)
    if user_message and bot_reply:
        history = history + [{"user": user_message, "bot": bot_reply}]
        topic = _save_history(history)
    else:
        topic = _get_topic(history)
    return jsonify({"ok": True, "history": _get_history(), "topic": topic})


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
