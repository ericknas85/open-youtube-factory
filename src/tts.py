import asyncio
import base64
import subprocess
from pathlib import Path
from typing import List, Tuple
import edge_tts
from google import genai

from src.config import get_env, load_config
from src.qa_tools import sanitize_for_tts


def get_audio_duration(audio_path: Path) -> float:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(audio_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return float(res.stdout.strip())


async def _synthesize_edge_async(
    text: str,
    output_mp3: Path,
    voice: str,
    rate: str,
    pitch: str,
) -> List[dict]:
    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch)
    word_timings: List[dict] = []
    with open(output_mp3, "wb") as audio_file:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_file.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start_sec = chunk["offset"] / 10_000_000.0
                dur_sec = chunk["duration"] / 10_000_000.0
                word_timings.append(
                    {
                        "text": chunk["text"],
                        "start": start_sec,
                        "end": start_sec + dur_sec,
                    }
                )
    return word_timings


def _synthesize_kokoro_local(
    text: str,
    output_mp3: Path,
    voice_name: str,
    base_url: str = "http://127.0.0.1:8880",
) -> bool:
    """
    Suporte ao Kokoro-82M local via Kokoro-FastAPI (remsky/Kokoro-FastAPI — OpenAI-compatible, grátis, zero rate-limit).
    """
    try:
        import requests
        resp = requests.post(
            f"{base_url.rstrip('/')}/v1/audio/speech",
            json={
                "model": "kokoro",
                "input": text,
                "voice": voice_name,
                "response_format": "mp3",
                "speed": 1.0,
            },
            timeout=30,
        )
        resp.raise_for_status()
        output_mp3.write_bytes(resp.content)
        return output_mp3.exists() and output_mp3.stat().st_size > 2000
    except Exception as exc:
        print(f"[tts] Kokoro local indisponível ({exc}) — usando fallback Edge-TTS.")
        return False


def _synthesize_gemini_tts(
    text: str,
    output_mp3: Path,
    voice_name: str,
    model_name: str,
    style: str,
) -> bool:
    """
    Gera narração de altíssima naturalidade com Gemini 3.8 Flash TTS (v1beta Interactions API)
    e converte o WAV retornado para MP3 via FFmpeg.
    """
    api_key = get_env("GEMINI_API_KEY")
    if not api_key:
        return False

    try:
        client = genai.Client(api_key=api_key, http_options={"api_version": "v1beta", "timeout": 45000})
        interaction = client.interactions.create(
            model=model_name,
            input=[
                {
                    "type": "user_input",
                    "content": [
                        {
                            "type": "text",
                            "text": text,
                            "annotations": [
                                {
                                    "type": "speech_metadata",
                                    "style": style,
                                }
                            ],
                        }
                    ],
                }
            ],
            response_format={"type": "audio"},
            generation_config={
                "speech_config": [
                    {"voice": voice_name},
                ]
            },
        )
        if not interaction.output_audio or not interaction.output_audio.data:
            return False

        wav_path = output_mp3.with_suffix(".wav")
        wav_path.write_bytes(base64.b64decode(interaction.output_audio.data))
        subprocess.run(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-i", str(wav_path),
                "-c:a", "libmp3lame", "-b:a", "192k",
                str(output_mp3),
            ],
            check=True,
        )
        wav_path.unlink(missing_ok=True)
        return output_mp3.exists() and output_mp3.stat().st_size > 2000
    except Exception as exc:
        print(f"[tts] Gemini TTS falhou ({exc}) — usando fallback Edge-TTS gratuito.")
        return False


def _estimate_word_timings(text: str, duration: float) -> List[dict]:
    words = text.split()
    if not words:
        return []
    total_chars = sum(max(len(w), 1) for w in words)
    timings = []
    cursor = 0.0
    for w in words:
        share = duration * (max(len(w), 1) / total_chars)
        timings.append({"text": w, "start": cursor, "end": cursor + share})
        cursor += share
    return timings


def synthesize_scene(
    text: str,
    output_mp3: Path,
    lang: str = "pt-BR",
    provider_override: str = "",
) -> Tuple[float, List[dict]]:
    """
    Gera narração MP3 (Gemini 3.8 Flash TTS ou Edge-TTS grátis) e retorna
    (duração_segundos, lista_de_palavras_com_timestamps).
    """
    cfg = load_config()
    tts_cfg = cfg.get("tts", {})
    voice_cfg = cfg.get("voices", {}).get(lang, cfg["voices"]["pt-BR"])
    provider = (provider_override or tts_cfg.get("provider", "auto")).lower()
    clean_text = sanitize_for_tts(text)

    output_mp3.parent.mkdir(parents=True, exist_ok=True)
    word_timings: List[dict] = []

    use_kokoro = provider == "kokoro"
    use_gemini = provider == "gemini" or (provider == "auto" and bool(get_env("GEMINI_API_KEY")))
    audio_ready = False

    if use_kokoro:
        audio_ready = _synthesize_kokoro_local(
            text=clean_text,
            output_mp3=output_mp3,
            voice_name=voice_cfg.get("kokoro_voice", "pm_alex" if lang.startswith("pt") else "am_michael"),
            base_url=tts_cfg.get("kokoro_url", "http://127.0.0.1:8880"),
        )

    if not audio_ready and use_gemini:
        audio_ready = _synthesize_gemini_tts(
            text=clean_text,
            output_mp3=output_mp3,
            voice_name=voice_cfg.get("gemini_voice", "Charon"),
            model_name=tts_cfg.get("gemini_model", "gemini-3.8-flash-tts"),
            style=tts_cfg.get("gemini_style", "calm, intriguing science documentary narrator"),
        )

    if not audio_ready:
        import time
        last_err = None
        alt_voices = (
            [voice_cfg["voice"], voice_cfg["voice"], "pt-BR-AntonioNeural", "pt-BR-ThalitaMultilingualNeural"]
            if lang.startswith("pt")
            else [voice_cfg["voice"], voice_cfg["voice"], "en-US-ChristopherNeural", "en-US-GuyNeural"]
        )
        # Tenta a voz principal 2x antes de trocar de locutor para manter 100% consistência de timbre
        voices_to_try = alt_voices
        for attempt in range(4):
            v_use = voices_to_try[attempt % len(voices_to_try)]
            try:
                word_timings = asyncio.run(
                    asyncio.wait_for(
                        _synthesize_edge_async(
                            text=clean_text,
                            output_mp3=output_mp3,
                            voice=v_use,
                            rate=voice_cfg.get("rate", "+0%"),
                            pitch=voice_cfg.get("pitch", "+0Hz"),
                        ),
                        timeout=45.0,
                    )
                )
                last_err = None
                audio_ready = True
                break
            except Exception as exc:
                last_err = exc
                wait_s = 3.0 * (attempt + 1)
                print(f"[tts] Edge-TTS tentativa {attempt + 1}/4 ({v_use}) falhou ({exc}). Retentando em {wait_s:.0f}s...", flush=True)
                time.sleep(wait_s)

        # Fallback blindado: se o Edge-TTS bloquear o IP (1006), usa openai/tts-1 via Pollinations só nessa cena!
        if not audio_ready and get_env("POLLINATIONS_API_KEY"):
            try:
                r = requests.post(
                    "https://gen.pollinations.ai/v1/audio/speech",
                    headers={
                        "Authorization": f"Bearer {get_env('POLLINATIONS_API_KEY')}",
                        "Content-Type": "application/json",
                    },
                    json={"model": "openai/tts-1", "input": clean_text, "voice": "onyx"},
                    timeout=60,
                )
                if r.status_code == 200 and len(r.content) > 2000:
                    output_mp3.write_bytes(r.content)
                    audio_ready = True
                    last_err = None
                    print("[tts] Fallback Pollinations (openai/tts-1 onyx) salvou a cena!", flush=True)
            except Exception as p_exc:
                print(f"[tts] Fallback Pollinations falhou: {p_exc}", flush=True)

        if not audio_ready and last_err is not None:
            raise last_err

    # Masterização vocal de estúdio (Spotify Pedalboard: corpo grave + presença + compressão)
    from src.audio_master import master_voice_file
    master_voice_file(output_mp3)

    duration = get_audio_duration(output_mp3)
    if not word_timings:
        word_timings = _estimate_word_timings(clean_text, duration)

    return duration, word_timings


def _fmt_ass_time(seconds: float) -> str:
    cs = int(round(max(seconds, 0.0) * 100))
    h = cs // 360000
    cs %= 360000
    m = cs // 6000
    cs %= 6000
    s = cs // 100
    cs %= 100
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _hex_to_ass_bgr(hex_color: str, fallback: str = "{accent_ass}") -> str:
    try:
        h = hex_color.strip().lstrip("#")
        if len(h) == 6:
            return f"&H00{h[4:6].upper()}{h[2:4].upper()}{h[0:2].upper()}"
    except Exception:
        pass
    return fallback


def build_dynamic_ass_subtitles(
    all_word_timings: List[dict],
    output_ass: Path,
    width: int = 1080,
    height: int = 1920,
    words_per_chunk: int = 3,
) -> Path:
    """
    Cria arquivo .ASS com legendas dinâmicas de alto impacto.
    Para Shorts (9:16), posiciona a legenda na zona segura (entre 55% e 72% da altura, longe dos botões).
    """
    font_size = 82 if height > width else 52
    # Zona segura do YouTube Shorts: ~34% acima da borda inferior (evita botões/descrição)
    margin_v = int(height * 0.32) if height > width else 90
    accent_ass = _hex_to_ass_bgr(str(load_config().get("video", {}).get("primary_accent", "#C5FF35")))

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Bahnschrift,{font_size},&H00FFFFFF,{accent_ass},&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,6,2,2,110,110,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [header]
    for i in range(0, len(all_word_timings), words_per_chunk):
        chunk = all_word_timings[i : i + words_per_chunk]
        if not chunk:
            continue
        start = chunk[0]["start"]
        end = max(chunk[-1]["end"], start + 0.25)
        words_up = [w["text"].upper().replace("{", "").replace("}", "") for w in chunk]
        # Destaca a palavra mais longa do bloco em ouro champanhe (#F5D58E -> BGR {accent_ass}&)
        if len(words_up) >= 2:
            longest_idx = max(range(len(words_up)), key=lambda idx: len(words_up[idx]))
            words_up[longest_idx] = f"{{\\c{accent_ass}&}}{words_up[longest_idx]}{{\\c&HFFFFFF&}}"
        safe_text = " ".join(words_up)
        lines.append(
            f"Dialogue: 0,{_fmt_ass_time(start)},{_fmt_ass_time(end)},Default,,0,0,0,,{safe_text}\n"
        )

    output_ass.parent.mkdir(parents=True, exist_ok=True)
    output_ass.write_text("".join(lines), encoding="utf-8")
    return output_ass
