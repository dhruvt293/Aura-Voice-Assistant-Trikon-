import os
import time
import uuid
import tempfile
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
import uvicorn

from providers import OrchestrationRegistry

app = FastAPI(title="Aura Voice AI — Orchestration & Evaluation Platform")

AUDIO_DIR = os.path.join(tempfile.gettempdir(), "aura_static_audio")
os.makedirs(AUDIO_DIR, exist_ok=True)

registry = OrchestrationRegistry()

HTML_CONTENT = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Aura — Voice AI Orchestration & Evaluation</title>
    <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
    <style>
        :root {
            --bg: #090d16;
            --surface: rgba(255, 255, 255, 0.04);
            --surface-strong: rgba(255, 255, 255, 0.07);
            --border: rgba(255, 255, 255, 0.1);
            --text: #f8fafc;
            --muted: #94a3b8;
            --cyan: #38bdf8;
            --purple: #a855f7;
            --green: #22c55e;
            --amber: #f59e0b;
            --red: #ef4444;
        }
        * { margin: 0; padding: 0; box-sizing: border-box; font-family: 'Plus Jakarta Sans', sans-serif; }
        body {
            background: var(--bg);
            color: var(--text);
            min-height: 100vh;
            display: flex;
            flex-direction: column;
            background-image:
                radial-gradient(circle at 15% 0%, rgba(56, 189, 248, 0.12) 0%, transparent 45%),
                radial-gradient(circle at 85% 90%, rgba(168, 85, 247, 0.10) 0%, transparent 45%);
        }
        header {
            padding: 16px 28px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-bottom: 1px solid var(--border);
            background: rgba(9, 13, 22, 0.8);
            backdrop-filter: blur(12px);
            position: sticky;
            top: 0;
            z-index: 50;
        }
        .brand { display: flex; align-items: center; gap: 12px; }
        .brand-icon {
            width: 36px; height: 36px; border-radius: 10px;
            background: linear-gradient(135deg, var(--cyan), var(--purple));
            display: flex; align-items: center; justify-content: center; font-size: 18px;
        }
        .brand-title { font-size: 18px; font-weight: 700; }
        .brand-badge {
            font-size: 11px; font-weight: 600; padding: 3px 9px; border-radius: 20px;
            background: rgba(56, 189, 248, 0.15); color: var(--cyan); border: 1px solid rgba(56, 189, 248, 0.3);
            margin-left: 8px;
        }
        .header-tabs { display: flex; gap: 8px; }
        .tab-btn {
            padding: 8px 16px; border-radius: 10px; border: 1px solid var(--border);
            background: var(--surface); color: var(--muted); font-size: 13px; font-weight: 600; cursor: pointer;
            transition: all 0.2s;
        }
        .tab-btn.active {
            background: rgba(56, 189, 248, 0.18); color: var(--cyan); border-color: rgba(56, 189, 248, 0.45);
        }
        .layout {
            flex: 1;
            display: grid;
            grid-template-columns: 330px 1fr;
            gap: 20px;
            max-width: 1440px;
            width: 100%;
            margin: 0 auto;
            padding: 20px;
        }
        @media (max-width: 1000px) { .layout { grid-template-columns: 1fr; } }
        .panel {
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: 20px;
            padding: 20px;
            backdrop-filter: blur(14px);
        }
        .sidebar { display: flex; flex-direction: column; gap: 14px; height: fit-content; }
        .section-label { font-size: 11px; text-transform: uppercase; letter-spacing: 0.08em; color: var(--cyan); font-weight: 700; margin-bottom: 4px; }
        .field { display: flex; flex-direction: column; gap: 5px; }
        .field label { font-size: 12px; color: var(--muted); font-weight: 500; }
        .field select, .field input, .field textarea {
            background: rgba(15, 23, 42, 0.85);
            border: 1px solid var(--border);
            color: var(--text);
            padding: 9px 11px;
            border-radius: 10px;
            font-size: 13px;
            outline: none;
        }
        .field select:focus, .field input:focus, .field textarea:focus {
            border-color: var(--cyan);
        }
        .toggle-row {
            display: flex; align-items: center; justify-content: space-between;
            padding: 10px 12px; border-radius: 10px; background: var(--surface-strong); border: 1px solid var(--border);
            font-size: 12.5px;
        }
        .btn-sm {
            padding: 7px 12px; border-radius: 8px; border: 1px solid rgba(56, 189, 248, 0.4);
            background: rgba(56, 189, 248, 0.15); color: var(--cyan); font-size: 12px; font-weight: 600; cursor: pointer;
        }
        .btn-sm:hover { background: rgba(56, 189, 248, 0.25); }
        .status-chip { font-size: 11.5px; padding: 6px 10px; border-radius: 8px; background: rgba(255,255,255,0.04); color: var(--muted); }
        .status-chip.ok { color: #4ade80; background: rgba(34, 197, 94, 0.12); border: 1px solid rgba(34, 197, 94, 0.25); }
        .status-chip.err { color: #f87171; background: rgba(239, 68, 68, 0.12); border: 1px solid rgba(239, 68, 68, 0.25); }

        /* Live Call Tab */
        .call-grid { display: grid; grid-template-columns: 1fr 1.15fr; gap: 20px; }
        @media (max-width: 900px) { .call-grid { grid-template-columns: 1fr; } }
        .call-stage {
            display: flex; flex-direction: column; align-items: center; justify-content: center;
            min-height: 540px; text-align: center;
        }
        .orb-wrapper { position: relative; width: 200px; height: 200px; display: flex; align-items: center; justify-content: center; margin: 20px 0; }
        .orb {
            width: 130px; height: 130px; border-radius: 50%;
            background: radial-gradient(circle at 35% 35%, #475569, #1e293b);
            transition: all 0.3s ease;
        }
        .orb.listening {
            background: radial-gradient(circle at 35% 35%, #38bdf8, #0284c7 60%, #0369a1);
            box-shadow: 0 0 60px rgba(56, 189, 248, 0.6);
        }
        .orb.thinking {
            background: radial-gradient(circle at 35% 35%, #fbbf24, #d97706 60%, #78350f);
            box-shadow: 0 0 55px rgba(245, 158, 11, 0.6);
            animation: pulse 0.8s infinite alternate;
        }
        .orb.speaking {
            background: radial-gradient(circle at 35% 35%, #c084fc, #9333ea 55%, #4c1d95);
            box-shadow: 0 0 65px rgba(168, 85, 247, 0.65);
            animation: pulse 1s infinite alternate;
        }
        @keyframes pulse { from { transform: scale(0.95); } to { transform: scale(1.08); } }
        .btn-call {
            margin-top: 22px; padding: 13px 30px; border-radius: 40px; border: none;
            font-size: 14px; font-weight: 600; cursor: pointer; color: white;
            background: linear-gradient(135deg, #10b981, #059669);
            box-shadow: 0 6px 20px rgba(16, 185, 129, 0.35);
        }
        .btn-call.end { background: linear-gradient(135deg, #ef4444, #dc2626); box-shadow: 0 6px 20px rgba(239, 68, 68, 0.35); }
        .transcript-stage { display: flex; flex-direction: column; height: 540px; padding: 0; overflow: hidden; }
        .stage-header {
            padding: 16px 20px; border-bottom: 1px solid var(--border);
            display: flex; justify-content: space-between; align-items: center; font-size: 14px; font-weight: 600;
        }
        .messages { flex: 1; padding: 18px; overflow-y: auto; display: flex; flex-direction: column; gap: 12px; }
        .bubble {
            max-width: 86%; padding: 12px 16px; border-radius: 16px; font-size: 13.5px; line-height: 1.5;
        }
        .bubble.user { align-self: flex-end; background: rgba(56, 189, 248, 0.16); border: 1px solid rgba(56, 189, 248, 0.3); }
        .bubble.ai { align-self: flex-start; background: rgba(255, 255, 255, 0.06); border: 1px solid var(--border); }
        .bubble-meta { font-size: 11px; color: var(--muted); margin-bottom: 4px; font-weight: 600; }
        .metrics-bar {
            padding: 12px 16px; background: rgba(0,0,0,0.28); border-top: 1px solid var(--border);
            display: grid; grid-template-columns: repeat(4, 1fr); text-align: center; font-size: 11.5px; color: var(--muted);
        }
        .metric-val { display: block; color: var(--text); font-weight: 700; font-size: 13px; margin-top: 2px; }

        /* Benchmark Tab */
        .bench-box { display: flex; flex-direction: column; gap: 16px; }
        .preset-row { display: flex; flex-wrap: wrap; gap: 8px; }
        .preset-btn {
            padding: 6px 11px; border-radius: 8px; border: 1px solid var(--border);
            background: var(--surface-strong); color: var(--text); font-size: 12px; cursor: pointer;
        }
        .preset-btn:hover { border-color: var(--cyan); }
        .ab-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
        @media (max-width: 800px) { .ab-grid { grid-template-columns: 1fr; } }
        .ab-card {
            background: rgba(0, 0, 0, 0.25); border: 1px solid var(--border); border-radius: 14px; padding: 16px;
            display: flex; flex-direction: column; gap: 10px;
        }
        audio { width: 100%; height: 38px; }
        .hidden { display: none !important; }
    </style>
</head>
<body>
    <header>
        <div class="brand">
            <div class="brand-icon">🎛️</div>
            <div>
                <span class="brand-title">Aura Orchestrator</span>
                <span class="brand-badge">MODEL & PIPELINE TESTBENCH</span>
            </div>
        </div>
        <div class="header-tabs">
            <button class="tab-btn active" id="tabLiveBtn" onclick="switchTab('live')">📞 Live Voice Call</button>
            <button class="tab-btn" id="tabBenchBtn" onclick="switchTab('bench')">🧪 Script A/B Benchmark</button>
        </div>
    </header>

    <div class="layout">
        <!-- Left Config Sidebar -->
        <aside class="panel sidebar">
            <div class="section-label">1. Orchestration Setup</div>
            <div class="field">
                <label>Pipeline Mode</label>
                <select id="orchMode">
                    <option value="cascaded">Cascaded Live Call (VAD → ASR → LLM → TTS)</option>
                    <option value="short_turn">Low-Latency Short Turn (Fast Pause)</option>
                </select>
            </div>

            <div class="field">
                <label>ASR (Speech-to-Text)</label>
                <select id="asrSelect" onchange="toggleConfigFields()">
                    <option value="faster_whisper_base">Faster-Whisper Base (Local CPU)</option>
                    <option value="faster_whisper_tiny">Faster-Whisper Tiny (Ultra-Fast CPU)</option>
                    <option value="whisper_api">Whisper API (Groq / OpenAI Cloud)</option>
                </select>
            </div>

            <div id="externalAsrFields" class="hidden" style="display:flex; flex-direction:column; gap:8px;">
                <div class="field"><label>ASR Base URL</label><input id="asrEndpoint" value="https://api.groq.com/openai/v1/audio/transcriptions"></div>
                <div class="field"><label>ASR Model</label><input id="asrModelName" value="whisper-large-v3-turbo"></div>
                <div class="field"><label>ASR API Key</label><input id="asrApiKey" type="password" placeholder="gsk_... or sk-..."></div>
            </div>

            <div class="field">
                <label>LLM (Reasoning)</label>
                <select id="llmSelect" onchange="toggleConfigFields()">
                    <option value="qwen2.5_0.5b_local">Qwen 2.5 0.5B Instruct (Local CPU)</option>
                    <option value="openai_compatible">External OpenAI-Compatible Endpoint (Groq/vLLM)</option>
                </select>
            </div>

            <div id="externalLlmFields" class="hidden" style="display:flex; flex-direction:column; gap:8px;">
                <div class="field"><label>LLM Base URL</label><input id="llmEndpoint" placeholder="https://api.groq.com/openai"></div>
                <div class="field"><label>LLM Model Name</label><input id="llmModelName" placeholder="llama-3.1-8b-instant"></div>
                <div class="field"><label>LLM API Key</label><input id="llmApiKey" type="password" placeholder="gsk_..."></div>
            </div>

            <div class="section-label" style="margin-top:6px;">2. TTS Provider (Evaluation)</div>
            <div class="field">
                <label>Active TTS Model</label>
                <select id="ttsSelect" onchange="toggleConfigFields()">
                    <option value="piper_local">Piper TTS (Local CPU Baseline)</option>
                    <option value="maya2_native">Maya 2 Native (Colab / GPU Server)</option>
                    <option value="sarvam_bulbul_v4">Sarvam Bulbul V4 Flash (Benchmark API)</option>
                </select>
            </div>

            <div id="maya2Fields" class="hidden" style="display:flex; flex-direction:column; gap:8px;">
                <div class="field">
                    <label>Maya 2 Colab / GPU URL</label>
                    <input id="maya2Url" placeholder="https://xxxx.trycloudflare.com">
                </div>
                <div class="field">
                    <label>Maya 2 Voice</label>
                    <select id="maya2Voice">
                        <option value="Ahana">Ahana (Female)</option>
                        <option value="Siddhant">Siddhant (Male)</option>
                        <option value="Meera">Meera</option>
                        <option value="Rohan">Rohan</option>
                    </select>
                </div>
                <button class="btn-sm" onclick="testMaya2()">🔌 Test Maya 2 Connection</button>
                <div id="maya2Status" class="status-chip">Not tested yet</div>
            </div>

            <div id="sarvamFields" class="hidden" style="display:flex; flex-direction:column; gap:8px;">
                <div class="field">
                    <label>Sarvam API Key (Optional Benchmark)</label>
                    <input id="sarvamKey" type="password" placeholder="Enter Sarvam subscription key">
                </div>
            </div>

            <div class="section-label" style="margin-top:6px;">3. Language & Telephony</div>
            <div class="field">
                <label>Target Language</label>
                <select id="langSelect">
                    <option value="auto">Auto (English + Hindi)</option>
                    <option value="en">English (en)</option>
                    <option value="hi">Hindi (hi)</option>
                    <option value="bn">Bengali (bn) — Maya 2</option>
                    <option value="gu">Gujarati (gu) — Maya 2</option>
                    <option value="kn">Kannada (kn) — Maya 2</option>
                    <option value="ml">Malayalam (ml) — Maya 2</option>
                    <option value="mr">Marathi (mr) — Maya 2</option>
                    <option value="pa">Punjabi (pa) — Maya 2</option>
                    <option value="ta">Tamil (ta) — Maya 2</option>
                    <option value="te">Telugu (te) — Maya 2</option>
                </select>
            </div>

            <div class="toggle-row">
                <span>📞 8 kHz Telephony Simulation</span>
                <input type="checkbox" id="telephony8k">
            </div>
        </aside>

        <!-- Main Workspace -->
        <main>
            <!-- TAB 1: LIVE CALL -->
            <div id="liveTab" class="call-grid">
                <div class="panel call-stage">
                    <div class="orb-wrapper"><div class="orb" id="voiceOrb"></div></div>
                    <h2 id="orbHeading">Ready for Live Test</h2>
                    <p id="orbSub" style="color: var(--muted); font-size: 13.5px; margin-top: 6px; max-width: 300px;">
                        Select your ASR, LLM, and TTS setup on the left, then click Start Live Call.
                    </p>
                    <div style="display:flex; gap:10px; align-items:center;">
                        <button class="btn-call" id="callBtn" onclick="toggleCall()">📞 Start Live Call</button>
                        <button class="btn-sm hidden" id="doneBtn" style="margin-top:22px; padding:12px 16px; border-radius:30px;" onclick="triggerTurnSubmission()">Done ➔</button>
                    </div>
                </div>

                <div class="panel transcript-stage">
                    <div class="stage-header">
                        <span>💬 Live Call Transcript & Provider Telemetry</span>
                        <button class="btn-sm" onclick="document.getElementById('messages').innerHTML=''">Clear</button>
                    </div>
                    <div class="messages" id="messages">
                        <div class="bubble ai">
                            <div class="bubble-meta">🤖 Aura Orchestrator</div>
                            Switch between <strong>Piper Local</strong>, <strong>Maya 2 Native (Colab)</strong>, or <strong>Sarvam Bulbul</strong> on the left and test live calls or benchmark scripts!
                        </div>
                    </div>
                    <div class="metrics-bar">
                        <div>STT<span class="metric-val" id="mSTT">-- ms</span></div>
                        <div>LLM<span class="metric-val" id="mLLM">-- ms</span></div>
                        <div>TTS / TTFA<span class="metric-val" id="mTTS">-- ms</span></div>
                        <div>Total Turn<span class="metric-val" id="mTotal" style="color:var(--green);">-- ms</span></div>
                    </div>
                </div>
            </div>

            <!-- TAB 2: SECTION 6 A/B SCRIPT BENCHMARK -->
            <div id="benchTab" class="panel bench-box hidden">
                <div style="display:flex; justify-content:space-between; align-items:center;">
                    <div>
                        <h3 style="font-size:17px;">🧪 Section 6 Script Benchmark & A/B Comparison</h3>
                        <p style="font-size:12.5px; color:var(--muted); margin-top:3px;">
                            Run identical Indian-language, Hinglish, phone-number, currency, and name scripts across two TTS engines side-by-side.
                        </p>
                    </div>
                </div>

                <div class="preset-row">
                    <button class="preset-btn" onclick="setPreset('hi', 'नमस्ते, मेरा नाम ध्रुव तुली है। आपका ऑर्डर नंबर 9845123456 आज शाम 5 बजे तक ₹1,450 में डिलीवर हो जाएगा।')">Hindi + Number + Currency</button>
                    <button class="preset-btn" onclick="setPreset('hi', 'Hello sir, aapka loan EMI 15 November ko ₹12,500 due hai. Kya main payment link WhatsApp par bhej doon?')">Hinglish Code-Mix</button>
                    <button class="preset-btn" onclick="setPreset('kn', 'ನಮಸ್ಕಾರ, ನಿಮ್ಮ ಬ್ಯಾಂಕ್ ಖಾತೆಗೆ ₹2,500 ಜಮಾ ಆಗಿದೆ.')">Kannada Script</button>
                    <button class="preset-btn" onclick="setPreset('ta', 'வணக்கம், உங்கள் ஆர்டர் இன்று மாலை 4 மணிக்குள் வந்து சேரும்.')">Tamil Script</button>
                    <button class="preset-btn" onclick="setPreset('mr', 'नमस्कार, तुमची अपॉइंटमेंट उद्या सकाळी १० वाजता निश्चित झाली आहे.')">Marathi Script</button>
                </div>

                <div class="field">
                    <label>Test Script Text</label>
                    <textarea id="benchText" rows="3">Namaste, mera naam Dhruv Tuli hai. Aapka order number 9845123456 aaj shaam 5 baje tak ₹1,450 mein deliver ho jayega.</textarea>
                </div>

                <div class="ab-grid">
                    <div class="ab-card">
                        <div class="section-label">Model A</div>
                        <select id="benchModelA" class="field" style="background:rgba(15,23,42,0.85); color:var(--text); border:1px solid var(--border); padding:8px; border-radius:8px;">
                            <option value="maya2_native">Maya 2 Native (Colab GPU)</option>
                            <option value="piper_local">Piper TTS (Local CPU)</option>
                            <option value="sarvam_bulbul_v4">Sarvam Bulbul V4 Flash (API)</option>
                        </select>
                        <div id="benchStatsA" class="status-chip">Waiting to run...</div>
                        <audio id="benchAudioA" controls></audio>
                    </div>

                    <div class="ab-card">
                        <div class="section-label">Model B (Comparison)</div>
                        <select id="benchModelB" class="field" style="background:rgba(15,23,42,0.85); color:var(--text); border:1px solid var(--border); padding:8px; border-radius:8px;">
                            <option value="piper_local">Piper TTS (Local CPU)</option>
                            <option value="maya2_native">Maya 2 Native (Colab GPU)</option>
                            <option value="sarvam_bulbul_v4">Sarvam Bulbul V4 Flash (API)</option>
                        </select>
                        <div id="benchStatsB" class="status-chip">Waiting to run...</div>
                        <audio id="benchAudioB" controls></audio>
                    </div>
                </div>

                <div>
                    <button class="btn-call" style="margin-top:4px;" onclick="runABBenchmark()">⚡ Run A/B Comparison</button>
                </div>
            </div>
        </main>
    </div>

    <script>
        let isCallActive = false;
        let audioContext = null, mediaStream = null, analyser = null, mediaRecorder = null;
        let audioChunks = [], isUserSpeaking = false, silenceTimer = null, speechStartTimestamp = 0, checkAudioInterval = null, currentAudioPlayer = null;

        function switchTab(tab) {
            document.getElementById('liveTab').classList.toggle('hidden', tab !== 'live');
            document.getElementById('benchTab').classList.toggle('hidden', tab !== 'bench');
            document.getElementById('tabLiveBtn').classList.toggle('active', tab === 'live');
            document.getElementById('tabBenchBtn').classList.toggle('active', tab === 'bench');
        }

        function toggleConfigFields() {
            const asr = document.getElementById('asrSelect').value;
            const tts = document.getElementById('ttsSelect').value;
            const llm = document.getElementById('llmSelect').value;
            document.getElementById('externalAsrFields').classList.toggle('hidden', asr !== 'whisper_api');
            document.getElementById('maya2Fields').classList.toggle('hidden', tts !== 'maya2_native');
            document.getElementById('sarvamFields').classList.toggle('hidden', tts !== 'sarvam_bulbul_v4');
            document.getElementById('externalLlmFields').classList.toggle('hidden', llm !== 'openai_compatible');
        }

        // Auto-configure cloud providers when hosted on Vercel serverless
        window.addEventListener('DOMContentLoaded', () => {
            const isVercelHost = !['127.0.0.1', 'localhost'].includes(window.location.hostname);
            if (isVercelHost) {
                document.getElementById('asrSelect').value = 'whisper_api';
                document.getElementById('llmSelect').value = 'openai_compatible';
                document.getElementById('ttsSelect').value = 'maya2_native';
                document.getElementById('benchModelB').value = 'sarvam_bulbul_v4';
                toggleConfigFields();
            }
        });

        function setPreset(lang, text) {
            document.getElementById('langSelect').value = lang;
            document.getElementById('benchText').value = text;
        }

        async function testMaya2() {
            const url = document.getElementById('maya2Url').value.trim();
            const statusEl = document.getElementById('maya2Status');
            if (!url) { statusEl.className = 'status-chip err'; statusEl.innerText = 'Paste your Colab URL first'; return; }
            statusEl.className = 'status-chip'; statusEl.innerText = 'Checking Maya 2 endpoint...';
            try {
                const res = await fetch('/api/test_maya2', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({ url })
                });
                const data = await res.json();
                if (data.ok) {
                    statusEl.className = 'status-chip ok';
                    statusEl.innerText = 'Connected! TTFA: ' + data.ttfa_ms + ' ms';
                } else {
                    statusEl.className = 'status-chip err';
                    statusEl.innerText = 'Failed: ' + data.error;
                }
            } catch (e) {
                statusEl.className = 'status-chip err'; statusEl.innerText = 'Error: ' + e.message;
            }
        }

        async function runABBenchmark() {
            const text = document.getElementById('benchText').value.trim();
            const lang = document.getElementById('langSelect').value === 'auto' ? 'hi' : document.getElementById('langSelect').value;
            const modelA = document.getElementById('benchModelA').value;
            const modelB = document.getElementById('benchModelB').value;
            await Promise.all([
                runSingleBench('A', modelA, text, lang),
                runSingleBench('B', modelB, text, lang)
            ]);
        }

        async function runSingleBench(slot, ttsId, text, lang) {
            const statsEl = document.getElementById('benchStats' + slot);
            const audioEl = document.getElementById('benchAudio' + slot);
            statsEl.className = 'status-chip';
            statsEl.innerText = 'Synthesizing...';
            try {
                const fd = new FormData();
                fd.append('text', text);
                fd.append('tts_id', ttsId);
                fd.append('language', lang);
                fd.append('voice', document.getElementById('maya2Voice').value);
                fd.append('maya2_url', document.getElementById('maya2Url').value);
                fd.append('sarvam_api_key', document.getElementById('sarvamKey').value);
                fd.append('telephony_8khz', document.getElementById('telephony8k').checked ? 'true' : 'false');

                const res = await fetch('/api/benchmark_tts', { method: 'POST', body: fd });
                const data = await res.json();
                if (!res.ok) throw new Error(data.detail || 'Error');
                statsEl.className = 'status-chip ok';
                statsEl.innerText = `${data.provider} | TTFA: ${Math.round(data.ttfa*1000)} ms | Total: ${Math.round(data.total*1000)} ms`;
                audioEl.src = data.audio_url + '?t=' + Date.now();
            } catch (e) {
                statsEl.className = 'status-chip err';
                statsEl.innerText = e.message;
            }
        }

        function setOrb(state, heading, sub) {
            const orb = document.getElementById('voiceOrb');
            orb.className = 'orb ' + state;
            document.getElementById('orbHeading').innerText = heading;
            document.getElementById('orbSub').innerText = sub;
        }

        async function toggleCall() {
            if (!isCallActive) await startLiveCall();
            else stopLiveCall();
        }

        async function startLiveCall() {
            try {
                mediaStream = await navigator.mediaDevices.getUserMedia({ audio: true });
                audioContext = new (window.AudioContext || window.webkitAudioContext)();
                const source = audioContext.createMediaStreamSource(mediaStream);
                analyser = audioContext.createAnalyser();
                analyser.fftSize = 512;
                source.connect(analyser);
                isCallActive = true;
                const btn = document.getElementById('callBtn');
                btn.classList.add('end');
                btn.innerText = '🛑 End Call';
                startListeningLoop();
            } catch (e) {
                alert('Microphone access denied: ' + e.message);
            }
        }

        function stopLiveCall() {
            isCallActive = false;
            if (silenceTimer) clearTimeout(silenceTimer);
            if (checkAudioInterval) clearInterval(checkAudioInterval);
            if (mediaRecorder && mediaRecorder.state !== 'inactive') mediaRecorder.stop();
            if (mediaStream) mediaStream.getTracks().forEach(t => t.stop());
            if (audioContext) audioContext.close();
            if (currentAudioPlayer) currentAudioPlayer.pause();
            const btn = document.getElementById('callBtn');
            btn.classList.remove('end');
            btn.innerText = '📞 Start Live Call';
            document.getElementById('doneBtn').classList.add('hidden');
            setOrb('', 'Call Ended', 'Click Start Live Call to reconnect.');
        }

        async function startListeningLoop() {
            if (!isCallActive) return;
            if (audioContext && audioContext.state === 'suspended') await audioContext.resume();
            audioChunks = [];
            isUserSpeaking = false;
            if (silenceTimer) clearTimeout(silenceTimer);
            silenceTimer = null;

            const mimeType = MediaRecorder.isTypeSupported('audio/webm') ? 'audio/webm' : 'audio/wav';
            mediaRecorder = new MediaRecorder(mediaStream, { mimeType });
            mediaRecorder.ondataavailable = e => { if (e.data.size > 0) audioChunks.push(e.data); };
            mediaRecorder.onstop = async () => {
                if (audioChunks.length > 0 && isCallActive) await processUserSpeech(new Blob(audioChunks, { type: mimeType }));
                else if (isCallActive) startListeningLoop();
            };
            mediaRecorder.start(100);
            setOrb('listening', 'Listening...', 'Speak naturally — active pipeline will respond automatically.');

            const dataArray = new Uint8Array(analyser.frequencyBinCount);
            let baseline = 0.015;
            const pauseMs = document.getElementById('orchMode').value === 'short_turn' ? 400 : 550;
            if (checkAudioInterval) clearInterval(checkAudioInterval);

            checkAudioInterval = setInterval(() => {
                if (!isCallActive) return;
                analyser.getByteTimeDomainData(dataArray);
                let sum = 0;
                for (let i = 0; i < dataArray.length; i++) {
                    let n = (dataArray[i] - 128) / 128; sum += n * n;
                }
                const rms = Math.sqrt(sum / dataArray.length);
                document.getElementById('voiceOrb').style.transform = `scale(${(1 + Math.min(rms * 4, 0.4)).toFixed(3)})`;
                if (!isUserSpeaking) baseline = baseline * 0.95 + rms * 0.05;
                const thresh = Math.max(baseline * 1.8 + 0.015, 0.028);

                if (rms > thresh) {
                    if (!isUserSpeaking) {
                        isUserSpeaking = true;
                        speechStartTimestamp = Date.now();
                        setOrb('listening', 'Hearing You...', 'Listening...');
                        document.getElementById('doneBtn').classList.remove('hidden');
                    }
                    if (silenceTimer) { clearTimeout(silenceTimer); silenceTimer = null; }
                } else if (isUserSpeaking && !silenceTimer) {
                    silenceTimer = setTimeout(triggerTurnSubmission, pauseMs);
                }
                if (isUserSpeaking && (Date.now() - speechStartTimestamp > 6000)) triggerTurnSubmission();
            }, 35);
        }

        function triggerTurnSubmission() {
            if (!isCallActive || !isUserSpeaking) return;
            isUserSpeaking = false;
            if (silenceTimer) clearTimeout(silenceTimer);
            if (checkAudioInterval) clearInterval(checkAudioInterval);
            document.getElementById('doneBtn').classList.add('hidden');
            document.getElementById('voiceOrb').style.transform = 'scale(1)';
            setOrb('thinking', 'Thinking...', 'Running ASR → LLM → TTS...');
            if (mediaRecorder && mediaRecorder.state === 'recording') mediaRecorder.stop();
        }

        async function processUserSpeech(blob) {
            try {
                const fd = new FormData();
                fd.append('audio_file', blob, 'recording.webm');
                fd.append('asr_id', document.getElementById('asrSelect').value);
                fd.append('asr_endpoint', document.getElementById('asrEndpoint').value);
                fd.append('asr_model_name', document.getElementById('asrModelName').value);
                fd.append('asr_api_key', document.getElementById('asrApiKey').value);
                fd.append('llm_id', document.getElementById('llmSelect').value);
                fd.append('llm_endpoint', document.getElementById('llmEndpoint').value);
                fd.append('llm_model_name', document.getElementById('llmModelName').value);
                fd.append('llm_api_key', document.getElementById('llmApiKey').value);
                fd.append('tts_id', document.getElementById('ttsSelect').value);
                fd.append('voice', document.getElementById('maya2Voice').value);
                fd.append('maya2_url', document.getElementById('maya2Url').value);
                fd.append('sarvam_api_key', document.getElementById('sarvamKey').value);
                fd.append('language_hint', document.getElementById('langSelect').value);
                fd.append('telephony_8khz', document.getElementById('telephony8k').checked ? 'true' : 'false');

                const res = await fetch('/api/orchestrate', { method: 'POST', body: fd });
                const data = await res.json();
                if (!res.ok) throw new Error(data.detail || 'Pipeline error');

                if (data.status === 'success') {
                    appendMsg('user', data.user_text, data.language);
                    document.getElementById('mSTT').innerText = Math.round(data.metrics.stt * 1000) + ' ms';
                    document.getElementById('mLLM').innerText = Math.round(data.metrics.llm * 1000) + ' ms';
                    document.getElementById('mTTS').innerText = `${Math.round(data.metrics.tts * 1000)} / ${Math.round(data.metrics.ttfa * 1000)} ms`;
                    document.getElementById('mTotal').innerText = Math.round(data.metrics.total * 1000) + ' ms';
                    appendMsg('ai', data.ai_reply, data.provider_note + ' • ' + data.metrics.total.toFixed(2) + 's');
                    playAudio(data.audio_url);
                } else {
                    startListeningLoop();
                }
            } catch (e) {
                appendMsg('ai', '⚠️ ' + e.message, 'Error');
                if (isCallActive) startListeningLoop();
            }
        }

        function playAudio(url) {
            if (!isCallActive) return;
            setOrb('speaking', 'Speaking...', 'Playing synthesized audio...');
            if (currentAudioPlayer) currentAudioPlayer.pause();
            currentAudioPlayer = new Audio(url + '?t=' + Date.now());
            currentAudioPlayer.play().catch(() => startListeningLoop());
            currentAudioPlayer.onended = () => { if (isCallActive) setTimeout(startListeningLoop, 150); };
            currentAudioPlayer.onerror = () => { if (isCallActive) startListeningLoop(); };
        }

        function appendMsg(role, text, meta) {
            const box = document.getElementById('messages');
            const div = document.createElement('div');
            div.className = 'bubble ' + (role === 'user' ? 'user' : 'ai');
            div.innerHTML = `<div class="bubble-meta">${role === 'user' ? '👤 You' : '🤖 Aura'} (${meta})</div><div>${text}</div>`;
            box.appendChild(div);
            box.scrollTop = box.scrollHeight;
        }
    </script>
</body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
@app.get("/api/index", response_class=HTMLResponse)
async def home():
    return HTMLResponse(content=HTML_CONTENT)


@app.get("/audio/{filename}")
async def serve_audio(filename: str):
    safe_name = os.path.basename(filename)
    file_path = os.path.join(AUDIO_DIR, safe_name)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Audio file not found")
    return FileResponse(file_path, media_type="audio/wav")


@app.post("/api/test_maya2")
async def test_maya2(payload: dict):
    base_url = (payload.get("url") or "").strip().rstrip("/")
    if not base_url:
        return JSONResponse({"ok": False, "error": "Empty URL"})
    try:
        test_file = os.path.join(AUDIO_DIR, f"probe_{uuid.uuid4().hex[:6]}.wav")
        _, total, ttfa, _ = await registry.synthesize(
            text="Namaste, Maya 2 connection is working.",
            output_file=test_file,
            tts_id="maya2_native",
            language="en",
            voice="Ahana",
            maya2_url=base_url
        )
        if os.path.exists(test_file):
            os.remove(test_file)
        return JSONResponse({"ok": True, "ttfa_ms": round(ttfa * 1000), "total_ms": round(total * 1000)})
    except Exception as e:
        return JSONResponse({"ok": False, "error": str(e)})


@app.post("/api/benchmark_tts")
async def benchmark_tts(
    text: str = Form(...),
    tts_id: str = Form("piper_local"),
    language: str = Form("en"),
    voice: str = Form("Ahana"),
    maya2_url: str = Form(""),
    sarvam_api_key: str = Form(""),
    telephony_8khz: str = Form("false")
):
    try:
        out_name = f"bench_{uuid.uuid4().hex[:8]}.wav"
        out_path = os.path.join(AUDIO_DIR, out_name)
        _, total_lat, ttfa, provider_note = await registry.synthesize(
            text=text,
            output_file=out_path,
            tts_id=tts_id,
            language=language,
            voice=voice,
            maya2_url=maya2_url,
            sarvam_api_key=sarvam_api_key,
            telephony_8khz=(telephony_8khz.lower() == "true")
        )
        return JSONResponse({
            "audio_url": f"/audio/{out_name}",
            "ttfa": ttfa,
            "total": total_lat,
            "provider": provider_note
        })
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/orchestrate")
async def orchestrate(
    audio_file: UploadFile = File(...),
    asr_id: str = Form("faster_whisper_base"),
    asr_endpoint: str = Form(""),
    asr_model_name: str = Form(""),
    asr_api_key: str = Form(""),
    llm_id: str = Form("qwen2.5_0.5b_local"),
    llm_endpoint: str = Form(""),
    llm_model_name: str = Form(""),
    llm_api_key: str = Form(""),
    tts_id: str = Form("piper_local"),
    voice: str = Form("Ahana"),
    maya2_url: str = Form(""),
    sarvam_api_key: str = Form(""),
    language_hint: str = Form("auto"),
    telephony_8khz: str = Form("false")
):
    t_start = time.time()
    temp_in = os.path.join(AUDIO_DIR, f"in_{uuid.uuid4().hex[:8]}.webm")
    try:
        with open(temp_in, "wb") as f:
            f.write(await audio_file.read())

        user_text, detected_lang, stt_lat = await registry.transcribe(
            temp_in,
            asr_id=asr_id,
            language_hint=language_hint,
            asr_endpoint=asr_endpoint,
            asr_api_key=asr_api_key,
            asr_model_name=asr_model_name
        )
        if not user_text.strip():
            return JSONResponse({"status": "no_speech"})

        target_lang = detected_lang if language_hint == "auto" else language_hint
        ai_reply, llm_lat = await registry.generate_reply(
            user_text=user_text,
            language=target_lang,
            llm_id=llm_id,
            llm_endpoint=llm_endpoint,
            llm_api_key=llm_api_key,
            llm_model_name=llm_model_name
        )

        out_name = f"orch_{uuid.uuid4().hex[:8]}.wav"
        out_path = os.path.join(AUDIO_DIR, out_name)
        _, tts_lat, ttfa, provider_note = await registry.synthesize(
            text=ai_reply,
            output_file=out_path,
            tts_id=tts_id,
            language=target_lang,
            voice=voice,
            maya2_url=maya2_url,
            sarvam_api_key=sarvam_api_key,
            telephony_8khz=(telephony_8khz.lower() == "true")
        )

        return JSONResponse({
            "status": "success",
            "user_text": user_text,
            "ai_reply": ai_reply,
            "language": target_lang,
            "provider_note": provider_note,
            "audio_url": f"/audio/{out_name}",
            "metrics": {
                "stt": stt_lat,
                "llm": llm_lat,
                "tts": tts_lat,
                "ttfa": ttfa,
                "total": round(time.time() - t_start, 3)
            }
        })
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if os.path.exists(temp_in):
            try:
                os.remove(temp_in)
            except Exception:
                pass


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
