import os
import requests
from flask import Flask, render_template, request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, "templates"),
    static_folder=os.path.join(BASE_DIR, "static"),
)

API_KEY = os.environ.get("OPENROUTER_API_KEY", "")

chat_history = []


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


@app.route("/")
def home():
    return render_template("index.html", chat_history=chat_history)


@app.route("/chat", methods=["POST"])
def chat():
    global chat_history

    user_message = request.form.get("message", "").strip()

    if not user_message:
        return render_template("index.html", chat_history=chat_history)

    bot_reply = ""

    if API_KEY and not API_KEY.startswith("your_"):
        try:
            response = requests.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": "openai/gpt-4o-mini",
                    "messages": [
                        {
                            "role": "system",
                            "content": "You are Intel AI Assistant, a smart, fast, and helpful AI chatbot. Provide concise, accurate, and insightful answers to questions.",
                        },
                        {"role": "user", "content": user_message},
                    ],
                },
                timeout=10,
            )

            data = response.json()

            if "choices" in data and len(data["choices"]) > 0:
                bot_reply = data["choices"][0]["message"]["content"]
            elif "error" in data:
                bot_reply = get_intelligent_fallback(user_message)
        except Exception:
            bot_reply = get_intelligent_fallback(user_message)

    if not bot_reply:
        bot_reply = get_intelligent_fallback(user_message)

    chat_history.append({"user": user_message, "bot": bot_reply})

    return render_template("index.html", chat_history=chat_history)


@app.route("/clear")
def clear():
    global chat_history
    chat_history.clear()
    return render_template("index.html", chat_history=chat_history)


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
