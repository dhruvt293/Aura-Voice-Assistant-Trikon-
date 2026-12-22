<div align="center">
  <img src="https://img.shields.io/badge/Aura-Voice_AI_Orchestrator-6A0DAD?style=for-the-badge&logo=openai&logoColor=white" alt="Aura Logo"/>
  <h1>🎙️ Aura: Voice AI Orchestration & Evaluation Platform</h1>
  <p><strong>A modular, real-time conversational Voice AI testbench & live-call assistant supporting open-weight Indian-language models (Maya 2 Native, Faster-Whisper, Qwen 2.5, Piper TTS) and managed-API benchmarks (Sarvam Bulbul V4 Flash, Groq Whisper/LLM). Deployable on Vercel or 100% locally.</strong></p>

  <p>
    <img src="https://img.shields.io/badge/Deploy-Vercel_Ready-000000?style=flat-square&logo=vercel" alt="Vercel Ready" />
    <img src="https://img.shields.io/badge/Primary_TTS-Maya_2_Native_(Colab_GPU)-blue?style=flat-square" alt="Maya 2 Native" />
    <img src="https://img.shields.io/badge/Benchmark-Sarvam_Bulbul_V4_Flash-orange?style=flat-square" alt="Sarvam Benchmark" />
    <img src="https://img.shields.io/badge/Languages-English_%2B_11_Indian_Languages-green?style=flat-square" alt="Indian Languages" />
    <img src="https://img.shields.io/badge/License-MIT-purple?style=flat-square" alt="License" />
  </p>
</div>

---

## 🌟 Key Capabilities

Built for the **Trikon Tech Indian-Language Voice AI Evaluation & Orchestration** workflow, Aura provides a unified interface to switch models, test live calls, and benchmark Indian-language TTS side-by-side:

- 🎛️ **Modular Orchestration Sidebar:** Swap **Pipeline Modes** (`Cascaded Live Call` vs `Low-Latency Short Turn`), **ASR** (`Faster-Whisper Base/Tiny` local or `Whisper API` via Groq/OpenAI), **LLM** (`Qwen 2.5 0.5B` local or `External OpenAI-Compatible API`), and **TTS** (`Maya 2 Native`, `Piper Local`, `Sarvam Bulbul V4 Flash`) in real time.
- ☁️ **Vercel Cloud + Local Hybrid Architecture:**
  - **On Vercel (`api/index.py`):** Lightweight FastAPI serverless deployment that connects to **Maya 2 Native on Google Colab**, **Sarvam Bulbul V4 Flash**, and **Groq/OpenAI Whisper & LLM**.
  - **Locally (`orchestrator.py`):** Full offline CPU inference using `Faster-Whisper`, `Qwen 2.5 0.5B`, and `Piper TTS`, alongside remote GPU/API endpoints.
- 🧪 **Section 6 Script A/B Benchmark:** Preloaded Hindi, Hinglish code-mixed, Kannada, Tamil, and Marathi scripts (with Indian names, phone numbers, dates, and `₹` currency amounts) to compare **TTFA (Time To First Audio)** and **Total Synthesis Time** across any two TTS models side-by-side.
- 📞 **8 kHz Telephony Simulation:** Pure-Python 8 kHz mono downsampling toggle to evaluate phone-line audio quality from 24 kHz / 22.05 kHz models.
- 🎙️ **Continuous Hands-Free Live Call:** Adaptive noise-floor VAD loop with per-turn **STT**, **LLM**, **TTS / TTFA**, and **Total Turnaround** telemetry.

---

## 🏗️ Architecture Pipeline

```mermaid
graph TD
    A[Browser Mic / Text Script] -->|Adaptive VAD / Benchmark| B(Aura Orchestrator UI\nFastAPI + Vercel Serverless or Local)
    B -->|ASR Switch| C{ASR Provider}
    C -->|Local CPU| C1[Faster-Whisper Base / Tiny]
    C -->|Cloud / Vercel| C2[Whisper API: Groq / OpenAI]

    C1 & C2 -->|Transcript + Language| D{LLM Provider}
    D -->|Local CPU| D1[Qwen-2.5 0.5B Instruct]
    D -->|Cloud / Vercel| D2[OpenAI-Compatible: Groq / vLLM]

    D1 & D2 -->|Spoken Reply| E{TTS Provider}
    E -->|Colab T4 GPU| E1[Maya 2 Native /v1/audio/speech]
    E -->|Benchmark API| E2[Sarvam Bulbul V4 Flash]
    E -->|Local CPU| E3[Piper TTS Lessac / Swara]

    E1 & E2 & E3 -->|Optional 8 kHz Downsample| F[Live Audio Playback + TTFA Telemetry]
```

---

## ☁️ Option A: Deploy to Vercel (Recommended for Live Web Access)

This repository is pre-configured for **Vercel** (`vercel.json`, `api/index.py`, and a lightweight `requirements.txt`):

1. Push/import this GitHub repo (`dhruvt293/Aura-Voice-Assistant-Trikon-`) in the [Vercel Dashboard](https://vercel.com/new).
2. Leave **Framework Preset** as **Other** (Vercel automatically detects `vercel.json` + `api/index.py`).
3. Click **Deploy**.
4. Once live on `https://<your-app>.vercel.app`:
   - For **Maya 2 Native TTS**, run [maya2_colab_server.ipynb](maya2_colab_server.ipynb) on Google Colab (T4 GPU) and paste the `https://....trycloudflare.com` URL into the sidebar.
   - For **Live Voice Calls on Vercel**, select **Whisper API (Groq / OpenAI)** for ASR and **External OpenAI-Compatible Endpoint** for LLM (e.g., Groq API key).
   - For **Sarvam Benchmark**, paste your Sarvam API key in the sidebar.

---

## 💻 Option B: Run Locally (Full CPU + Remote Endpoints)

### 1. Clone & Create Virtual Environment
```bash
git clone https://github.com/dhruvt293/Aura-Voice-Assistant-Trikon-.git
cd Aura-Voice-Assistant-Trikon-
python -m venv venv
venv\Scripts\activate   # Windows
```

### 2. Install Full Local Dependencies
```bash
pip install -r requirements-local.txt
```

### 3. Launch the Orchestrator
Double-click **`start_orchestrator.bat`** on Windows, or run:
```bash
python orchestrator.py
```
Open **`http://127.0.0.1:8000`** in your browser.

---

## 📁 Repository Structure

```
Aura-Voice-Assistant/
├── api/
│   └── index.py               # Vercel Serverless FastAPI entrypoint
├── vercel.json                # Vercel routing configuration
├── orchestrator.py            # Main Orchestration & A/B Benchmark Web App
├── providers.py               # Modular ASR, LLM, TTS adapters + 8 kHz downsampler
├── maya2_colab_server.ipynb   # Google Colab T4 GPU server for Maya 2 Native
├── web_call.py                # Original continuous Live Call assignment app
├── stt.py / llm.py / tts.py   # Local CPU inference wrappers
├── requirements.txt           # Lightweight Vercel dependencies
├── requirements-local.txt     # Full local ML dependencies
├── start_orchestrator.bat     # Windows one-click launcher
└── README.md                  # Documentation
```

---

## 📝 License
MIT License. Developed by **Dhruv Tuli** for **Trikon Software Labs**.
