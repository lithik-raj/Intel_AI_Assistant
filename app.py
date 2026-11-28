import json
import os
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


def _get_history():
    history = session.get("chat_history", [])
    return history if isinstance(history, list) else []


def _save_history(history):
    trimmed = [
        {
            "user": str(item.get("user", ""))[:350],
            "bot": str(item.get("bot", ""))[:900],
        }
        for item in history[-6:]
    ]
    while len(json.dumps(trimmed)) > 2800 and len(trimmed) > 1:
        trimmed.pop(0)
    session["chat_history"] = trimmed
    session.modified = True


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
        return "Hello! I am your Intel AI Assistant. How can I help you today with computing, artificial intelligence, or data science?"
    if any(k in text for k in ["intel", "processor", "core", "xeon", "arc"]):
        return "Intel develops high-performance computing hardware including Intel Core Ultra processors, Xeon Scalable server CPUs, and Intel Arc graphics with built-in neural processing units (NPUs) for local AI acceleration."
    if any(k in text for k in ["ai", "machine learning", "deep learning", "neural"]):
        return "Artificial Intelligence leverages neural network architectures, transformers, and deep learning algorithms to learn complex patterns from data, enabling applications like computer vision, NLP, and predictive modeling."
    if any(k in text for k in ["python", "flask", "code", "programming"]):
        return "Python is the primary language for AI and machine learning, supported by frameworks like PyTorch, TensorFlow, and Hugging Face, alongside lightweight web frameworks like Flask and FastAPI."
    return f"Thank you for your question: '{user_text}'. Intel AI Assistant is ready to help explore machine learning, high-performance computing, and AI architectures!"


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
    return render_template("index.html", chat_history=_get_history())


@app.route("/chat", methods=["POST"])
def chat():
    history = _get_history()
    user_message = request.form.get("message", "").strip()

    if not user_message:
        return render_template("index.html", chat_history=history)

    bot_reply = generate_bot_reply(user_message, history)
    history.append({"user": user_message, "bot": bot_reply})
    _save_history(history)

    return render_template("index.html", chat_history=history)


@app.route("/api/chat", methods=["POST"])
def api_chat():
    payload = request.get_json(silent=True) or {}
    user_message = str(payload.get("message", "")).strip()
    if not user_message:
        return jsonify({"error": "Message cannot be empty"}), 400
    history = _get_history()
    bot_reply = generate_bot_reply(user_message, history)
    history.append({"user": user_message, "bot": bot_reply})
    _save_history(history)
    return jsonify({"reply": bot_reply, "history": _get_history()})


@app.route("/api/chat/start", methods=["POST"])
def api_chat_start():
    payload = request.get_json(silent=True) or {}
    user_message = str(payload.get("message", "")).strip()
    if not user_message:
        return jsonify({"error": "Message cannot be empty"}), 400
    history = _get_history()

    if API_KEY and not API_KEY.startswith("your_"):
        reply = generate_bot_reply(user_message, history)
        history.append({"user": user_message, "bot": reply})
        _save_history(history)
        return jsonify({"done": True, "reply": reply, "engine": "OpenRouter"})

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
            return jsonify({"done": False, "job_id": data["id"]})
    except Exception:
        pass

    fallback = get_intelligent_fallback(user_message)
    history.append({"user": user_message, "bot": fallback})
    _save_history(history)
    return jsonify({"done": True, "reply": fallback, "engine": "Intel Local Fallback"})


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
    if user_message and bot_reply:
        history = _get_history()
        history.append({"user": user_message, "bot": bot_reply})
        _save_history(history)
    return jsonify({"ok": True, "history": _get_history()})


@app.route("/clear")
def clear():
    session.pop("chat_history", None)
    return render_template("index.html", chat_history=[])


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
