# Intel AI Assistant

Multimodal engineering and AI assistant powered by **Flask**, **OpenRouter / Hugging Face Spaces**, **OpenStreetMap**, **Wikimedia Commons / Openverse**, **Live RSS News Feeds**, and **Multilingual Speech Synthesis** with single-thread auto-topic Session History.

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

## Key Capabilities

- **Real Place, Hotel & Landmark Lookup**: Queries OpenStreetMap Nominatim coordinates/tiles, Wikipedia, Wikimedia Commons, and Openverse with a secure `/api/image-proxy` helper. Renders verified public photos when found, plus a verified OpenStreetMap street map card and clickable Google Maps / web image lookup links.
- **Study Material & Architecture Diagrams**: Generates inline publication-style SVG diagrams directly inside chat bubbles (`Neural Network & Backpropagation Workflow`, `Transformer Self-Attention`, `CNN Pipeline`, `RAG Pipeline`, and adaptive topic-to-flowchart generation) alongside curated documentation and study links, with 1-click SVG download.
- **AI Image Generation (`/api/generate-image`)**: Synthesizes AI illustrations and visual concepts via Hugging Face FLUX.1-schnell / Stable Diffusion 3.5 Turbo (with Pollinations and SVG fallback).
- **Live News Visuals & Headlines**: Aggregates real headlines, summaries, thumbnails, and publisher links from BBC News, Bing News RSS, and Google News RSS.
- **Multilingual Voice Reply System (`/api/tts`)**: Supports **Auto-Detect**, **English**, **Tamil (`தமிழ்`)**, **Hindi (`हिन्दी`)**, **Malayalam (`മലയാളம்`)**, and **Kannada (`ಕನ್ನಡ`)** with native-script responses, server-side chunked `audio/mpeg` synthesis, **Speak / Pause / Replay** buttons on every assistant reply, **Auto-speak** toggle, and automatic browser `speechSynthesis` fallback.
- **Single-Thread Multi-Turn Session History**: Groups multi-turn conversations under one automatically predicted topic (`POST /api/topic`) persisted in browser `localStorage` and synchronized with Flask sessions (`/api/session/restore`, `/api/chat/start`, `/api/chat/save`, `/clear`).
- **Crisp Daylight Workbench UI**: Pure `#ffffff` canvas with `#f5f7fa` history rail and `IBM Plex Sans` + `IBM Plex Mono` typography.

---

## API Routes

| Route | Method | Purpose |
|---|---|---|
| `/` | `GET` | Render the multimodal chat workbench |
| `/api/chat/start` | `POST` | Intent classification, multimodal dispatch, or async LLM job start |
| `/api/chat` | `POST` | Synchronous multimodal and text Q&A endpoint |
| `/api/chat/status/<job_id>` | `GET` | Poll async AI Horde text generation status |
| `/api/chat/save` | `POST` | Persist completed turns in the Flask session |
| `/api/topic` | `POST` | Predict a concise topic title for multi-turn conversation history |
| `/api/session/restore` | `POST` | Synchronize a `localStorage` thread into Flask session state |
| `/api/image-proxy` | `GET` | SSRF-safe proxy for OSM tiles, news thumbnails, and place photos |
| `/api/generate-image` | `GET`, `POST` | Synthesize AI images with SVG fallback |
| `/api/tts` | `GET`, `POST` | Synthesize fluent multilingual `audio/mpeg` speech (`en`, `ta`, `hi`, `ml`, `kn`) |
| `/clear` | `GET`, `POST` | Clear the active server session |
| `/health` | `GET` | Health check endpoint |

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

# 3. Install lightweight dependencies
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
