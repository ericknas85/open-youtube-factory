"""
Shorts Cinematográficos Premium v2.0 (1080x1920 @ 30fps) — Estilo bang-motion + Documentário Cinema!
Aposenta os desenhos geométricos amadores e usa:
- Fotos espaciais reais curadas (NASA / James Webb / Wikimedia aprovadas pelo Portão de Visão IA!)
- Câmera cinematográfica contínua (zoom fluido, drift orgânico, whip/push-through nas trocas de cena)
- Camada de partículas espaciais em paralaxe + brilho dourado champanhe + film grain vivo
- Micro-emblema oficial do canal + badge minimalista de dado + barra de progresso fina
- Tipografia cinética de cinema (branco puro + ouro champanhe #F5D58E, margem lateral >= 110px)
- Renderização determinística quadro a quadro via Chrome/Edge CDP + FFmpeg + SFX + Trilha (-14 LUFS)
"""

import asyncio
import base64
import io
import json
import shutil
import socket
import subprocess
import time
from pathlib import Path
from typing import List, Optional
import requests
import websockets
from PIL import Image

from src.config import BASE_DIR
from src.media_fetcher import fetch_visual_asset
from src.sfx import ensure_sfx_pack
from src.tts import synthesize_scene
from src.video_builder import ensure_ambient_music


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8" />
<title>Short Cinema Premium — Horizonte Cósmico</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: 100%; height: 100%; background: #000;
    display: flex; align-items: center; justify-content: center;
    overflow: hidden; font-family: "Bahnschrift", "Segoe UI", Arial, sans-serif;
  }
  #stage {
    width: 1080px; height: 1920px; position: relative; overflow: hidden;
    background: #050814; transform-origin: center center;
  }
  .bg-img {
    position: absolute; inset: -8%; width: 116%; height: 116%;
    object-fit: cover; will-change: transform, opacity;
    filter: contrast(1.14) saturate(1.12) brightness(0.76);
  }
  #vignette {
    position: absolute; inset: 0; pointer-events: none;
    background:
      radial-gradient(circle at 50% 42%, rgba(5,8,20,0.08) 0%, rgba(5,8,20,0.68) 72%, rgba(5,8,20,0.94) 100%),
      linear-gradient(180deg, rgba(5,8,20,0.75) 0%, rgba(5,8,20,0.0) 24%, rgba(5,8,20,0.0) 54%, rgba(5,8,20,0.92) 86%, rgba(5,8,20,0.98) 100%);
  }
  #light-sweep {
    position: absolute; inset: 0; pointer-events: none;
    mix-blend-mode: screen; opacity: 0.28;
  }
  canvas#particles {
    position: absolute; inset: 0; width: 1080px; height: 1920px; pointer-events: none;
  }
  #brand-bar {
    position: absolute; top: 72px; left: 72px; right: 72px;
    display: flex; align-items: center; justify-content: space-between; z-index: 5;
  }
  #brand-pill {
    display: flex; align-items: center; gap: 16px;
    background: rgba(5, 8, 20, 0.58); border: 1px solid rgba(245, 213, 142, 0.35);
    padding: 10px 22px 10px 12px; border-radius: 999px;
  }
  #brand-pill img {
    width: 48px; height: 48px; border-radius: 50%; object-fit: cover;
    border: 2px solid rgba(245, 213, 142, 0.8);
  }
  #brand-pill span {
    color: #E2E8F0; font-size: 22px; font-weight: 700; letter-spacing: 3.5px; text-transform: uppercase;
  }
  #data-badge {
    position: absolute; top: 230px; left: 50%; transform: translateX(-50%);
    z-index: 6; padding: 14px 34px; border-radius: 8px;
    background: rgba(5, 8, 20, 0.72);
    border-left: 5px solid #F5D58E; border-right: 1px solid rgba(56, 189, 248, 0.35);
    border-top: 1px solid rgba(255,255,255,0.12); border-bottom: 1px solid rgba(255,255,255,0.12);
    color: #F5D58E; font-size: 38px; font-weight: 800; letter-spacing: 3px;
    text-transform: uppercase; white-space: nowrap;
    box-shadow: 0 12px 36px rgba(0,0,0,0.55);
  }
  #caption-zone {
    position: absolute; left: 95px; right: 95px; top: 1120px; height: 300px;
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    text-align: center; z-index: 8;
  }
  #caption-text {
    font-size: 62px; font-weight: 900; line-height: 1.18; letter-spacing: 1px;
    color: #FFFFFF; text-transform: uppercase;
    text-shadow: 0 6px 24px rgba(0,0,0,0.95), 0 2px 6px rgba(0,0,0,0.95);
    word-wrap: break-word; max-width: 890px;
  }
  #caption-text .hi { color: #F5D58E; }
  #progress-track {
    position: absolute; left: 0; right: 0; bottom: 0; height: 8px;
    background: rgba(255,255,255,0.12); z-index: 10;
  }
  #progress-fill {
    height: 100%; width: 0%;
    background: linear-gradient(90deg, #38BDF8 0%, #F5D58E 100%);
  }
  #cover-overlay {
    position: absolute; inset: 0; z-index: 20; display: none;
    flex-direction: column; align-items: center; justify-content: center;
    padding: 120px 90px; text-align: center;
    background: radial-gradient(circle at 50% 50%, rgba(5,8,20,0.28) 0%, rgba(5,8,20,0.85) 100%);
  }
  #cover-kicker {
    color: #BAE6FD; font-size: 30px; font-weight: 700; letter-spacing: 6px;
    margin-bottom: 26px; text-transform: uppercase;
  }
  #cover-title {
    font-size: 98px; font-weight: 900; line-height: 1.08; color: #FFFFFF;
    text-transform: uppercase; text-shadow: 0 10px 35px rgba(0,0,0,0.95);
    max-width: 880px;
  }
  #cover-title .gold { color: #F5D58E; display: block; }
  #cover-line {
    width: 140px; height: 5px; background: #F5D58E; margin: 28px auto 0;
  }
</style>
</head>
<body>
<div id="stage">
  <img id="bg-a" class="bg-img" src="" alt="" />
  <div id="vignette"></div>
  <div id="light-sweep"></div>
  <canvas id="particles" width="1080" height="1920"></canvas>
  <div id="brand-bar">
    <div id="brand-pill">
      <img id="brand-logo" src="" alt="" />
      <span id="brand-name"></span>
    </div>
  </div>
  <div id="data-badge"></div>
  <div id="caption-zone"><div id="caption-text"></div></div>
  <div id="progress-track"><div id="progress-fill"></div></div>
  <div id="cover-overlay">
    <div id="cover-kicker"></div>
    <div id="cover-title"></div>
    <div id="cover-line"></div>
  </div>
</div>
<script>
const DATA = __PAYLOAD_JSON__;
const stage = document.getElementById("stage");
const bgA = document.getElementById("bg-a");
const lightSweep = document.getElementById("light-sweep");
const dataBadge = document.getElementById("data-badge");
const capText = document.getElementById("caption-text");
const progFill = document.getElementById("progress-fill");
const coverOverlay = document.getElementById("cover-overlay");
const canvas = document.getElementById("particles");
const ctx = canvas.getContext("2d");

document.getElementById("brand-name").textContent = DATA.brand_name;
if (DATA.avatar_b64) {
  document.getElementById("brand-logo").src = "data:image/png;base64," + DATA.avatar_b64;
} else {
  document.getElementById("brand-logo").style.display = "none";
}

function fitStage() {
  if (window.innerWidth !== 1080 || window.innerHeight !== 1920) {
    const s = Math.min(window.innerWidth / 1080, window.innerHeight / 1920);
    stage.style.transform = `scale(${s})`;
  } else {
    stage.style.transform = "none";
  }
}
window.addEventListener("resize", fitStage);
fitStage();

function mulberry32(a) {
  return function() {
    let t = a += 0x6D2B79F5;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const rng = mulberry32(99123);
const DUST = Array.from({length: 75}, () => ({
  x: rng() * 1080, y: rng() * 1920,
  r: 1.2 + rng() * 3.0, vy: 18 + rng() * 44, vx: (rng() - 0.5) * 14,
  gold: rng() > 0.68, ph: rng() * 6.28
}));

function drawParticles(t) {
  ctx.clearRect(0, 0, 1080, 1920);
  for (const p of DUST) {
    const x = (p.x + t * p.vx + 1080) % 1080;
    const y = (p.y - t * p.vy + 19200) % 1920;
    const a = 0.25 + 0.55 * (0.5 + 0.5 * Math.sin(t * 2.5 + p.ph));
    ctx.beginPath();
    ctx.arc(x, y, p.r, 0, Math.PI * 2);
    ctx.fillStyle = p.gold ? `rgba(245,213,142,${a.toFixed(2)})` : `rgba(186,230,253,${a.toFixed(2)})`;
    ctx.fill();
  }
}

let lastSceneIdx = -1;
function getCaptionAt(t) {
  for (const c of DATA.captions) {
    if (t >= c.start && t <= c.end) return c;
  }
  return null;
}

window.renderCover = function() {
  bgA.src = DATA.scenes[0]?.img_data_uri || "";
  bgA.style.transform = "scale(1.08)";
  dataBadge.style.display = "none";
  capText.innerHTML = "";
  drawParticles(2.0);
  coverOverlay.style.display = "flex";
  document.getElementById("cover-kicker").textContent = DATA.brand_name;
  const words = (DATA.hook_text || "COSMIC MYSTERY").trim().toUpperCase().split(/\s+/);
  const mid = Math.ceil(words.length / 2);
  const l1 = words.slice(0, mid).join(" ");
  const l2 = words.slice(mid).join(" ");
  document.getElementById("cover-title").innerHTML = `${l1}${l2 ? `<span class="gold">${l2}</span>` : ""}`;
};

window.render = function(t) {
  coverOverlay.style.display = "none";
  const clamped = Math.max(0, Math.min(t, DATA.duration));
  let sIdx = 0;
  for (let i = 0; i < DATA.scenes.length; i++) {
    if (clamped >= DATA.scenes[i].start) sIdx = i;
  }
  const sc = DATA.scenes[sIdx];
  const localT = Math.max(0, clamped - sc.start);
  const scDur = Math.max(0.5, sc.end - sc.start);
  const prog = Math.min(1, localT / scDur);

  if (sIdx !== lastSceneIdx) {
    bgA.src = sc.img_data_uri || "";
    lastSceneIdx = sIdx;
  }

  // Câmera cinematográfica estilo bang-motion: push-through na entrada (primeiros 0.35s) + drift contínuo
  const whip = localT < 0.35 ? (1 - localT / 0.35) : 0;
  const whipScale = whip * whip * 0.14;
  const baseScale = (sIdx % 2 === 0) ? (1.03 + prog * 0.11) : (1.14 - prog * 0.10);
  const driftX = Math.sin(clamped * 0.55) * 24 + (sIdx % 2 === 0 ? -1 : 1) * whip * 45;
  const driftY = Math.cos(clamped * 0.42) * 16;
  bgA.style.transform = `translate3d(${driftX.toFixed(1)}px, ${driftY.toFixed(1)}px, 0) scale(${(baseScale + whipScale).toFixed(4)})`;

  // Varredura suave de luz dourada/ciano a cada troca de cena
  const sweepX = (prog * 140 - 20).toFixed(1);
  lightSweep.style.background = `radial-gradient(circle at ${sweepX}% 30%, rgba(245,213,142,0.55) 0%, rgba(56,189,248,0.22) 32%, transparent 65%)`;

  drawParticles(clamped);

  // Badge de dado com entrada suave
  if (sc.label) {
    dataBadge.style.display = "block";
    dataBadge.textContent = sc.label.toUpperCase();
    const bAlpha = Math.min(1, localT / 0.35);
    const bY = (1 - bAlpha) * 20;
    dataBadge.style.opacity = bAlpha.toFixed(3);
    dataBadge.style.transform = `translate(-50%, ${bY.toFixed(1)}px)`;
  } else {
    dataBadge.style.display = "none";
  }

  // Legenda cinética limpa na zona segura
  const cap = getCaptionAt(clamped);
  if (cap) {
    const capAge = Math.max(0, clamped - cap.start);
    const pop = capAge < 0.14 ? (0.94 + 0.06 * (capAge / 0.14)) : 1.0;
    const words = cap.text.split(/\s+/);
    const hiIdx = words.reduce((best, w, i) => w.length > words[best].length ? i : best, 0);
    capText.innerHTML = words.map((w, i) => i === hiIdx ? `<span class="hi">${w}</span>` : w).join(" ");
    capText.style.transform = `scale(${pop.toFixed(4)})`;
    capText.style.opacity = "1";
  } else {
    capText.style.opacity = "0";
  }

  progFill.style.width = `${((clamped / Math.max(DATA.duration, 0.1)) * 100).toFixed(2)}%`;
};

window.render(0);
</script>
</body>
</html>
"""


def _img_to_data_uri(img_path: Path, max_dim: int = 1280) -> str:
    img = Image.open(img_path).convert("RGB")
    img.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=86)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def _group_captions(words: List[dict], chunk_size: int = 3) -> List[dict]:
    captions = []
    buf: List[dict] = []
    for w in words:
        buf.append(w)
        ends_sentence = w["text"].endswith((".", "!", "?", ";", ":"))
        char_len = sum(len(x["text"]) + 1 for x in buf)
        if len(buf) >= chunk_size or ends_sentence or char_len >= 22:
            captions.append(
                {
                    "start": round(buf[0]["start"], 3),
                    "end": round(max(buf[-1]["end"], buf[0]["start"] + 0.25), 3),
                    "text": " ".join(x["text"] for x in buf).upper(),
                }
            )
            buf = []
    if buf:
        captions.append(
            {
                "start": round(buf[0]["start"], 3),
                "end": round(max(buf[-1]["end"], buf[0]["start"] + 0.25), 3),
                "text": " ".join(x["text"] for x in buf).upper(),
            }
        )
    return captions


def _find_chromium_browser() -> Optional[str]:
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ]
    for c in candidates:
        if Path(c).exists():
            return c
    return shutil.which("msedge") or shutil.which("chrome")


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


async def _render_via_cdp(
    ws_url: str,
    html_uri: str,
    total_frames: int,
    fps: int,
    cover_jpg: Path,
    ffmpeg_stdin,
) -> None:
    msg_id = 0

    async def send(ws, method: str, params: Optional[dict] = None) -> dict:
        nonlocal msg_id
        msg_id += 1
        req = {"id": msg_id, "method": method, "params": params or {}}
        await ws.send(json.dumps(req))
        while True:
            raw = await ws.recv()
            data = json.loads(raw)
            if data.get("id") == msg_id:
                return data.get("result", {})

    async with websockets.connect(ws_url, max_size=25 * 1024 * 1024) as ws:
        await send(ws, "Page.enable")
        await send(
            ws,
            "Emulation.setDeviceMetricsOverride",
            {"width": 1080, "height": 1920, "deviceScaleFactor": 1, "mobile": False},
        )
        await send(ws, "Page.navigate", {"url": html_uri})
        await asyncio.sleep(0.9)

        # 1. Capa 9:16 cinematográfica
        await send(ws, "Runtime.evaluate", {"expression": "window.renderCover();"})
        await asyncio.sleep(0.15)
        cov = await send(ws, "Page.captureScreenshot", {"format": "jpeg", "quality": 93})
        if cov.get("data"):
            cover_jpg.write_bytes(base64.b64decode(cov["data"]))

        # 2. Quadro a quadro determinístico
        for f_idx in range(total_frames):
            t = f_idx / fps
            await send(ws, "Runtime.evaluate", {"expression": f"window.render({t:.4f});"})
            shot = await send(ws, "Page.captureScreenshot", {"format": "jpeg", "quality": 86})
            if shot.get("data"):
                ffmpeg_stdin.write(base64.b64decode(shot["data"]))


def _render_html_to_mp4_native(
    html_path: Path,
    duration: float,
    fps: int,
    cover_jpg: Path,
    raw_video: Path,
    work_dir: Path,
) -> bool:
    browser_exe = _find_chromium_browser()
    if not browser_exe:
        return False

    port = _free_port()
    user_data = (work_dir / "cdp_profile").resolve()
    user_data.mkdir(parents=True, exist_ok=True)
    proc = subprocess.Popen(
        [
            browser_exe,
            "--headless=new",
            "--disable-gpu",
            "--no-first-run",
            "--no-default-browser-check",
            f"--remote-debugging-port={port}",
            f"--user-data-dir={user_data}",
            "--window-size=1080,1920",
            "about:blank",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    ws_url = None
    try:
        for _ in range(30):
            try:
                tabs = requests.get(f"http://127.0.0.1:{port}/json", timeout=1).json()
                page_tab = next((t for t in tabs if t.get("type") == "page" and t.get("webSocketDebuggerUrl")), None)
                if page_tab:
                    ws_url = page_tab["webSocketDebuggerUrl"]
                    break
            except Exception:
                time.sleep(0.25)

        if not ws_url:
            return False

        total_frames = max(int(round(duration * fps)), fps)
        ffmpeg_proc = subprocess.Popen(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-f", "image2pipe", "-vcodec", "mjpeg", "-framerate", str(fps),
                "-i", "-",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
                "-pix_fmt", "yuv420p", str(raw_video),
            ],
            stdin=subprocess.PIPE,
        )
        asyncio.run(
            _render_via_cdp(
                ws_url=ws_url,
                html_uri=html_path.resolve().as_uri(),
                total_frames=total_frames,
                fps=fps,
                cover_jpg=cover_jpg,
                ffmpeg_stdin=ffmpeg_proc.stdin,
            )
        )
        ffmpeg_proc.stdin.close()
        ffmpeg_proc.wait(timeout=180)
        return raw_video.exists() and raw_video.stat().st_size > 10_000
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


def build_svg_animated_short(
    short_data: dict,
    work_dir: Path,
    output_mp4: Path,
    lang: str = "pt-BR",
    fps: int = 30,
) -> dict:
    """
    Gera Short Cinematográfico Premium v2.0 (1080x1920 @ 30fps) com fotos espaciais reais curadas,
    câmera bang-motion, partículas em paralaxe, SFX de transição, voz + trilha (-14 LUFS) e Capa 9:16.
    """
    work_dir = work_dir.resolve()
    output_mp4 = output_mp4.resolve()
    work_dir.mkdir(parents=True, exist_ok=True)
    output_mp4.parent.mkdir(parents=True, exist_ok=True)

    scenes_in = short_data.get("scenes", [])
    scenes_payload = []
    all_words: List[dict] = []
    audio_files: List[Path] = []
    used_urls = set()
    elapsed = 0.0

    for idx, sc in enumerate(scenes_in):
        mp3_path = work_dir / f"short_scene_{idx:02d}.mp3"
        dur, words = synthesize_scene(sc["narration"], mp3_path, lang=lang)
        audio_files.append(mp3_path)
        for w in words:
            all_words.append(
                {"text": w["text"], "start": elapsed + w["start"], "end": elapsed + w["end"]}
            )

        # Busca foto espacial real curada pelo Portão de Visão IA (nunca mais desenho amador!)
        img_path, _ = fetch_visual_asset(
            query=sc.get("visual_query", "james webb deep space nebula galaxy"),
            dest_dir=work_dir / "assets",
            base_name=f"short_bg_{idx:02d}",
            orientation="portrait",
            used_urls=used_urls,
            prefer_image=True,
        )
        scenes_payload.append(
            {
                "start": round(elapsed, 3),
                "end": round(elapsed + dur, 3),
                "label": sc.get("label", ""),
                "img_data_uri": _img_to_data_uri(img_path, max_dim=1440),
            }
        )
        elapsed += dur

    concat_audio_txt = work_dir / "audio_concat.txt"
    concat_audio_txt.write_text(
        "".join(f"file '{p.resolve().as_posix()}'\n" for p in audio_files),
        encoding="utf-8",
    )
    voice_mp3 = work_dir / "voice_full.mp3"
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "concat", "-safe", "0", "-i", str(concat_audio_txt),
            "-c:a", "libmp3lame", "-b:a", "192k", str(voice_mp3),
        ],
        check=True,
    )

    avatar_b64 = ""
    av_path = BASE_DIR / "branding" / "avatar_800x800.png"
    if av_path.exists():
        av_img = Image.open(av_path).convert("RGBA").resize((96, 96), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        av_img.save(buf, format="PNG")
        avatar_b64 = base64.b64encode(buf.getvalue()).decode("ascii")

    payload = {
        "duration": round(elapsed + 0.4, 3),
        "brand_name": "HORIZONTE CÓSMICO" if lang.startswith("pt") else "COSMIC HORIZON",
        "avatar_b64": avatar_b64,
        "hook_text": short_data.get("hook_text", "IMPOSSIBLE"),
        "scenes": scenes_payload,
        "captions": _group_captions(all_words, chunk_size=3),
    }

    html_path = output_mp4.with_suffix(".html")
    html_content = HTML_TEMPLATE.replace("__PAYLOAD_JSON__", json.dumps(payload, ensure_ascii=False))
    html_path.write_text(html_content, encoding="utf-8")

    cover_jpg = output_mp4.with_name(output_mp4.stem + "_cover_9x16.jpg")
    raw_video = work_dir / "short_silent.mp4"

    rendered_mp4 = ""
    try:
        ok = _render_html_to_mp4_native(
            html_path=html_path,
            duration=payload["duration"],
            fps=fps,
            cover_jpg=cover_jpg,
            raw_video=raw_video,
            work_dir=work_dir,
        )
        if ok:
            bg_music = ensure_ambient_music()
            sfx = ensure_sfx_pack()
            subprocess.run(
                [
                    "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-i", str(raw_video),
                    "-i", str(voice_mp3),
                    "-stream_loop", "-1", "-i", str(bg_music),
                    "-i", str(sfx["boom"]),
                    "-filter_complex",
                    "[1:a]volume=1.0[v];[2:a]volume=0.14[m];[3:a]volume=0.25[b];"
                    "[v][m][b]amix=inputs=3:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[aout]",
                    "-map", "0:v:0", "-map", "[aout]",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", "-shortest",
                    str(output_mp4),
                ],
                check=True,
            )
            rendered_mp4 = str(output_mp4)
    except Exception as exc:
        print(f"[short_v2] Aviso: renderização CDP falhou ({exc}). HTML salvo em {html_path}", flush=True)

    return {
        "html_path": str(html_path),
        "mp4_path": rendered_mp4,
        "cover_path": str(cover_jpg) if cover_jpg.exists() else "",
    }
