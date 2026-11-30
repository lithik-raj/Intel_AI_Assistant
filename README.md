# Intel AI Assistant

Conversational engineering and AI workbench powered by **Flask** and **OpenRouter / Hugging Face Spaces** with multi-turn thread history, automatic topic title prediction, and local plus server session persistence.

- **Live Application:** [https://intel-ai-assistant.vercel.app](https://intel-ai-assistant.vercel.app)
- **Source Repository:** [https://github.com/lithik-raj/Intel_AI_Assistant](https://github.com/lithik-raj/Intel_AI_Assistant)

[![Deploy with Vercel](https://vercel.com/button)](https://vercel.com/new/clone?repository-url=https://github.com/lithik-raj/Intel_AI_Assistant)

---

## Live Deployments & Links

| Resource | Direct Link | Description |
|---|---|---|
| GitHub Repository | [github.com/lithik-raj/Intel_AI_Assistant](https://github.com/lithik-raj/Intel_AI_Assistant) | Source repository and Flask web interface |
| Vercel Live Demo | [intel-ai-assistant.vercel.app](https://intel-ai-assistant.vercel.app) | Production serverless deployment |
| Vercel 1-Click Deploy | [Deploy to Vercel](https://vercel.com/new/clone?repository-url=https://github.com/lithik-raj/Intel_AI_Assistant) | Serverless Python deployment |

---

## Features & Architecture

- **Single-Entry Multi-Turn Thread History**: Groups all turns of an active conversation under a single sidebar thread rather than duplicating individual prompts.
- **Automatic Topic Prediction (`POST /api/topic`)**: Generates and refines concise thread titles (for example, `Intel Core & NPU Architecture` or `Python Flask Debugging`) across turns in both Flask and the browser fallback predictor.
- **Thread Persistence & Restoration**: Persists multiple conversation threads in browser `localStorage` and synchronizes the active thread with the Flask session (`/api/session/restore`, `/api/chat/start`, `/api/chat/save`, `/clear`).
- **Daylight Workbench UI**: Crisp white main canvas (`#ffffff`) with a subtle slate rail (`#f5f7fa`) and `IBM Plex Sans` + `IBM Plex Mono` typography.
- **Resilient Inference Routing**: Supports OpenRouter (`OPENROUTER_API_KEY`), Hugging Face Gradio Spaces, AI Horde async polling, and local technical fallbacks.

---

## Local Installation & Setup

```bash
# 1. Clone repository
git clone https://github.com/lithik-raj/Intel_AI_Assistant.git
cd Intel_AI_Assistant

# 2. Create virtual environment
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run application
python app.py
# Open: http://localhost:5000
```

---

## Deploy to Vercel

1. Push updates to `https://github.com/lithik-raj/Intel_AI_Assistant`.
2. Open **[vercel.com/new](https://vercel.com/new)** and select `Intel_AI_Assistant`.
3. Optionally configure `OPENROUTER_API_KEY` and `FLASK_SECRET_KEY` in Vercel environment variables.
4. Deploy using `vercel.json` and `api/index.py`.

---

## License & Author

- **Author**: [Lithik Raj](https://github.com/lithik-raj)
- **License**: [MIT](LICENSE)
