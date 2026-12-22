import os
import time
import wave
import struct
import base64
import httpx

# Detect if local heavy ML libraries are available (skipped on Vercel serverless)
LOCAL_MODELS_AVAILABLE = False
if not os.environ.get("VERCEL"):
    try:
        from stt import SpeechToText
        from llm import LanguageModel
        from tts import TextToSpeech
        LOCAL_MODELS_AVAILABLE = True
    except ImportError:
        LOCAL_MODELS_AVAILABLE = False


def downsample_wav_to_8khz(input_wav: str, output_wav: str) -> str:
    """
    Pure-Python 8 kHz mono 16-bit PCM downsampler (works on Vercel without numpy).
    Simulates telephony audio quality (Section 4 & 6 of the Trikon evaluation report).
    """
    with wave.open(input_wav, "rb") as wf:
        n_channels = wf.getnchannels()
        sampwidth = wf.getsampwidth()
        orig_rate = wf.getframerate()
        raw_frames = wf.readframes(wf.getnframes())

    if orig_rate == 8000 and n_channels == 1 and sampwidth == 2:
        return input_wav

    if sampwidth == 2:
        total_samples = len(raw_frames) // 2
        samples = struct.unpack(f"<{total_samples}h", raw_frames)
    elif sampwidth == 1:
        samples = [(b - 128) * 256 for b in raw_frames]
    else:
        return input_wav

    if n_channels > 1:
        mono = [
            sum(samples[i : i + n_channels]) // n_channels
            for i in range(0, len(samples), n_channels)
        ]
    else:
        mono = list(samples)

    if not mono:
        return input_wav

    target_rate = 8000
    ratio = orig_rate / float(target_rate)
    target_len = max(1, int(len(mono) / ratio))
    resampled = []
    max_idx = len(mono) - 1
    for i in range(target_len):
        pos = i * ratio
        idx = int(pos)
        frac = pos - idx
        if idx >= max_idx:
            val = mono[max_idx]
        else:
            val = int(mono[idx] * (1.0 - frac) + mono[idx + 1] * frac)
        resampled.append(max(-32768, min(32767, val)))

    with wave.open(output_wav, "wb") as out_wf:
        out_wf.setnchannels(1)
        out_wf.setsampwidth(2)
        out_wf.setframerate(target_rate)
        out_wf.writeframes(struct.pack(f"<{len(resampled)}h", *resampled))

    return output_wav


class OrchestrationRegistry:
    """
    Manages switchable ASR, LLM, and TTS providers for both Local CPU and Vercel Serverless.
    """

    def __init__(self):
        self.is_vercel = bool(os.environ.get("VERCEL"))
        self.stt_models = {}
        self.llm_local = None
        self.tts_piper = None

        if LOCAL_MODELS_AVAILABLE and not self.is_vercel:
            print("Initializing Orchestration Registry (Local CPU + Remote Endpoints)...")
            self.stt_models["faster_whisper_base"] = SpeechToText(
                model_size="base", device="cpu", compute_type="int8"
            )
            self.llm_local = LanguageModel()
            self.tts_piper = TextToSpeech()
            print("Orchestration Registry ready.")
        else:
            print("Initializing Orchestration Registry (Cloud / Serverless Mode)...")

    def get_stt(self, asr_id: str):
        if not LOCAL_MODELS_AVAILABLE or self.is_vercel:
            raise RuntimeError(
                "Local Faster-Whisper is not available in serverless mode. Select 'Whisper API (Groq / OpenAI)'."
            )
        if asr_id == "faster_whisper_tiny":
            if "faster_whisper_tiny" not in self.stt_models:
                self.stt_models["faster_whisper_tiny"] = SpeechToText(
                    model_size="tiny", device="cpu", compute_type="int8"
                )
            return self.stt_models["faster_whisper_tiny"]
        if "faster_whisper_base" not in self.stt_models:
            self.stt_models["faster_whisper_base"] = SpeechToText(
                model_size="base", device="cpu", compute_type="int8"
            )
        return self.stt_models["faster_whisper_base"]

    async def transcribe(
        self,
        audio_path: str,
        asr_id: str = "faster_whisper_base",
        language_hint: str = "auto",
        asr_endpoint: str = "",
        asr_api_key: str = "",
        asr_model_name: str = ""
    ):
        if asr_id == "whisper_api":
            return await self._call_whisper_api(
                audio_path=audio_path,
                language_hint=language_hint,
                endpoint=asr_endpoint.strip() or "https://api.groq.com/openai/v1/audio/transcriptions",
                api_key=asr_api_key.strip(),
                model_name=asr_model_name.strip() or "whisper-large-v3-turbo"
            )
        model = self.get_stt(asr_id)
        return model.transcribe(audio_path, language_hint=language_hint)

    async def _call_whisper_api(
        self, audio_path: str, language_hint: str, endpoint: str, api_key: str, model_name: str
    ):
        if not api_key:
            raise ValueError("API Key is required for Whisper API (Groq / OpenAI).")
        url = endpoint.rstrip("/")
        if not url.endswith("/audio/transcriptions"):
            url = f"{url}/v1/audio/transcriptions" if not url.endswith("/v1") else f"{url}/audio/transcriptions"

        t0 = time.time()
        data = {"model": model_name, "response_format": "verbose_json"}
        if language_hint in ["en", "hi"]:
            data["language"] = language_hint

        headers = {"Authorization": f"Bearer {api_key}"}
        async with httpx.AsyncClient(timeout=30.0) as client:
            with open(audio_path, "rb") as f:
                files = {"file": ("recording.webm", f, "audio/webm")}
                resp = await client.post(url, data=data, files=files, headers=headers)
            if resp.status_code != 200:
                raise RuntimeError(f"Whisper API HTTP {resp.status_code}: {resp.text[:200]}")
            res = resp.json()

        text = (res.get("text") or "").strip()
        lang = (res.get("language") or "en")[:2].lower()
        if lang not in ["en", "hi"]:
            lang = "hi" if any("\u0900" <= c <= "\u097F" for c in text) else "en"
        return text, lang, round(time.time() - t0, 3)

    async def generate_reply(
        self,
        user_text: str,
        language: str = "en",
        llm_id: str = "qwen2.5_0.5b_local",
        llm_endpoint: str = "",
        llm_api_key: str = "",
        llm_model_name: str = ""
    ):
        if llm_id == "openai_compatible":
            if not llm_endpoint.strip():
                raise ValueError("LLM Base URL is required for OpenAI-Compatible API.")
            return await self._call_openai_compatible_llm(
                user_text=user_text,
                language=language,
                endpoint=llm_endpoint.strip(),
                api_key=llm_api_key.strip(),
                model_name=llm_model_name.strip() or "llama-3.1-8b-instant"
            )
        if not self.llm_local:
            raise RuntimeError(
                "Local Qwen 2.5 is not available in serverless mode. Select 'External OpenAI-Compatible Endpoint (Groq/OpenAI)'."
            )
        return self.llm_local.chat(user_text, language=language)

    async def _call_openai_compatible_llm(
        self, user_text: str, language: str, endpoint: str, api_key: str, model_name: str
    ):
        t0 = time.time()
        url = endpoint.rstrip("/")
        if not url.endswith("/chat/completions"):
            url = f"{url}/v1/chat/completions" if not url.endswith("/v1") else f"{url}/chat/completions"

        is_hindi = language in ["hi", "hindi"] or any("\u0900" <= c <= "\u097F" for c in user_text)
        sys_msg = (
            "You are Aura, a voice AI assistant on a live call. Reply in 1 concise spoken sentence in Hindi."
            if is_hindi
            else "You are Aura, a voice AI assistant on a live call. Reply in 1 concise spoken sentence in English."
        )

        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        payload = {
            "model": model_name,
            "messages": [
                {"role": "system", "content": sys_msg},
                {"role": "user", "content": user_text}
            ],
            "max_tokens": 60,
            "temperature": 0.5
        }

        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()
            reply = data["choices"][0]["message"]["content"].strip()
            reply = reply.replace("*", "").replace("#", "").strip()
            return reply, round(time.time() - t0, 3)

    async def synthesize(
        self,
        text: str,
        output_file: str,
        tts_id: str = "maya2_native",
        language: str = "en",
        voice: str = "Ahana",
        maya2_url: str = "",
        sarvam_api_key: str = "",
        telephony_8khz: bool = False
    ):
        ttfa = 0.0
        note = ""

        if tts_id == "maya2_native":
            if not maya2_url.strip():
                raise ValueError("Maya 2 Colab/GPU Server URL is required. Paste your trycloudflare URL in the config panel.")
            ttfa, total_lat = await self._call_maya2(text, output_file, maya2_url.strip(), voice or "Ahana", language)
            note = f"Maya 2 Native ({voice or 'Ahana'}, {language})"

        elif tts_id == "sarvam_bulbul_v4":
            if not sarvam_api_key.strip():
                raise ValueError("Sarvam API Key is required to run the Bulbul V4 Flash benchmark.")
            ttfa, total_lat = await self._call_sarvam(text, output_file, sarvam_api_key.strip(), language)
            note = f"Sarvam Bulbul V4 Flash ({language})"

        else:
            if not self.tts_piper:
                raise RuntimeError(
                    "Piper Local CPU is only available when running locally. On Vercel, select Maya 2 Native (Colab) or Sarvam Bulbul V4 Flash."
                )
            _, total_lat = self.tts_piper.speak(text, language=language, output_file=output_file)
            ttfa = total_lat
            note = "Piper TTS (Local CPU)"

        if telephony_8khz and os.path.exists(output_file):
            telephony_file = output_file.replace(".wav", "_8k.wav")
            downsample_wav_to_8khz(output_file, telephony_file)
            os.replace(telephony_file, output_file)
            note += " [8kHz Telephony]"

        return output_file, round(total_lat, 3), round(ttfa, 3), note

    async def _call_maya2(self, text: str, output_file: str, base_url: str, voice: str, language: str):
        url = base_url.rstrip("/")
        if not url.endswith("/v1/audio/speech"):
            url = f"{url}/v1/audio/speech"

        supported_langs = {"as", "bn", "en", "gu", "hi", "kn", "ml", "mr", "or", "pa", "ta", "te"}
        lang_code = language.lower() if language.lower() in supported_langs else "en"

        payload = {
            "model": "maya-research/maya2-native",
            "input": text,
            "voice": voice,
            "language": lang_code
        }

        t_start = time.time()
        ttfa = None
        chunks = []

        async with httpx.AsyncClient(timeout=45.0) as client:
            async with client.stream("POST", url, json=payload) as resp:
                if resp.status_code != 200:
                    err_body = await resp.aread()
                    raise RuntimeError(f"Maya 2 server returned HTTP {resp.status_code}: {err_body.decode('utf-8', errors='ignore')[:200]}")
                async for chunk in resp.aiter_bytes():
                    if chunk:
                        if ttfa is None:
                            ttfa = time.time() - t_start
                        chunks.append(chunk)

        audio_bytes = b"".join(chunks)
        with open(output_file, "wb") as f:
            f.write(audio_bytes)

        total_lat = time.time() - t_start
        return (ttfa if ttfa is not None else total_lat), total_lat

    async def _call_sarvam(self, text: str, output_file: str, api_key: str, language: str):
        sarvam_lang_map = {
            "en": "en-IN", "hi": "hi-IN", "bn": "bn-IN", "gu": "gu-IN",
            "kn": "kn-IN", "ml": "ml-IN", "mr": "mr-IN", "od": "od-IN",
            "or": "od-IN", "pa": "pa-IN", "ta": "ta-IN", "te": "te-IN"
        }
        target_lang = sarvam_lang_map.get(language.lower(), "hi-IN" if language.lower() == "hi" else "en-IN")

        payload = {
            "inputs": [text[:2500]],
            "target_language_code": target_lang,
            "speaker": "anushka",
            "model": "bulbul:v2",
            "speech_sample_rate": 8000,
            "enable_preprocessing": True
        }
        headers = {
            "api-subscription-key": api_key,
            "Content-Type": "application/json"
        }

        t_start = time.time()
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post("https://api.sarvam.ai/text-to-speech", json=payload, headers=headers)
            if resp.status_code != 200:
                raise RuntimeError(f"Sarvam API error HTTP {resp.status_code}: {resp.text[:200]}")
            data = resp.json()

        total_lat = time.time() - t_start
        audio_b64 = data["audios"][0]
        with open(output_file, "wb") as f:
            f.write(base64.b64decode(audio_b64))

        return total_lat, total_lat
