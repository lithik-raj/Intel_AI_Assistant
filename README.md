# 🤖 Intel AI Assistant — Intelligent Conversational Bot

<p align="center">
  <strong>Fast, Responsive AI Chatbot powered by OpenRouter GPT-4o-mini and Flask Serverless Architecture.</strong>
</p>

<p align="center">
  <a href="https://github.com/lithik-raj/Intel_AI_Assistant"><img src="https://img.shields.io/badge/GitHub-Repository-181717?style=for-the-badge&logo=github" alt="GitHub Repo" /></a>
  <a href="https://vercel.com/new/clone?repository-url=https://github.com/lithik-raj/Intel_AI_Assistant"><img src="https://img.shields.io/badge/Deploy%20with-Vercel-black?style=for-the-badge&logo=vercel" alt="Deploy on Vercel" /></a>
  <a href="https://intel-ai-assistant-lithik-raj.vercel.app"><img src="https://img.shields.io/badge/Live%20Demo-Vercel%20Production-00ffc8?style=for-the-badge&logo=vercel" alt="Live Demo" /></a>
  <img src="https://img.shields.io/badge/License-MIT-blue.svg?style=for-the-badge" alt="License: MIT" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11-3776AB?style=flat-square&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/Flask-3.x-000000?style=flat-square&logo=flask&logoColor=white" />
  <img src="https://img.shields.io/badge/OpenRouter-GPT--4o--mini-10A37F?style=flat-square&logo=openai&logoColor=white" />
  <img src="https://img.shields.io/badge/Vercel-Serverless-000000?style=flat-square&logo=vercel&logoColor=white" />
</p>

---

## 📌 Live Deployments & Quick Links

| Resource | Direct Link | Description |
|---|---|---|
| 🐙 **GitHub Repository** | [github.com/lithik-raj/Intel_AI_Assistant](https://github.com/lithik-raj/Intel_AI_Assistant) | Source repository and conversational interface |
| ⚡ **Vercel 1-Click Deploy** | [Deploy to Vercel](https://vercel.com/new/clone?repository-url=https://github.com/lithik-raj/Intel_AI_Assistant) | Zero-config serverless cloud deployment |
| 🌐 **Vercel Live Application** | [intel-ai-assistant-lithik-raj.vercel.app](https://intel-ai-assistant-lithik-raj.vercel.app) | Live interactive AI conversational agent |

---

## 📖 Project Overview

**Intel AI Assistant** is an intelligent conversational agent engineered to deliver rapid, context-aware answers to user queries across technical inquiries, machine learning concepts, hardware architecture, and software development. 

The application utilizes an asynchronous conversational backend connected to **GPT-4o-mini** via the **OpenRouter API**, wrapped in a clean, modern **Flask** web interface and deployed to **Vercel Serverless**.

---

## ✨ Features & Architecture

- **Stateful Conversational History**: Preserves message exchanges throughout the interactive session.
- **Resilient Fallback Handling**: Built-in timeout guards and API error recovery.
- **Glassmorphism Chat UI**: Fluid message bubbling with clear-history functionality.
- **Vercel Serverless Optimized**: Powered by `@vercel/python` WSGI gateway for sub-second cold starts.

---

## 🚀 Local Installation & Setup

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

## ☁️ Deploy to Vercel

1. Push this repository to GitHub: `https://github.com/lithik-raj/Intel_AI_Assistant`
2. Open **[vercel.com/new](https://vercel.com/new)**
3. Select `Intel_AI_Assistant` and click **Deploy**.
4. The deployment automatically provisions Python serverless lambdas via `vercel.json`.

---

## 📄 License & Author

- **Author**: [Lithik Raj](https://github.com/lithik-raj)
- **License**: [MIT](LICENSE)
