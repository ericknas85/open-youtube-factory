"""
Vinheta Cinematográfica Premium v2.0 (3,4s — 1920x1080 @ 30fps)
Inspirada em bang-motion / Netflix / Interstellar:
- Warp estelar 3D + horizonte planetário luminoso surgindo na base
- Emblema eclipse oficial com halo dourado pulsante
- Feixe de luz anamórfico horizontal (lens flare) que varre a tela revelando a tipografia
  metálica (tracking cinematográfico fechando suavemente + subtítulo)
- Stinger musical orquestral/synth em Dsus2 (acorde épico limpo com reverb — ZERO ruído de sopro!)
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
from typing import Optional
import requests
import websockets
from PIL import Image

from src.config import BASE_DIR, get_channel_name, load_config


INTRO_HTML = r"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8" />
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: 1920px; height: 1080px; overflow: hidden; background: #03050D;
    font-family: "Bahnschrift", "Segoe UI", Arial, sans-serif;
  }
  #stage {
    width: 1920px; height: 1080px; position: relative; overflow: hidden;
    background: radial-gradient(ellipse at 50% 115%, #162447 0%, #070B1E 48%, #02040A 100%);
  }
  #bg-horizon {
    position: absolute; inset: -6%; width: 112%; height: 112%;
    object-fit: cover; opacity: 0; will-change: transform, opacity;
    filter: contrast(1.15) saturate(1.1);
  }
  canvas#stars {
    position: absolute; inset: 0; width: 1920px; height: 1080px;
  }
  #vignette {
    position: absolute; inset: 0; pointer-events: none;
    background: radial-gradient(circle at 50% 50%, rgba(2,4,10,0.05) 0%, rgba(2,4,10,0.78) 82%, rgba(2,4,10,0.96) 100%);
  }
  #center-lockup {
    position: absolute; inset: 0; display: flex; flex-direction: column;
    align-items: center; justify-content: center; z-index: 6;
    transform: translateY(-28px);
  }
  #emblem-wrap {
    width: 156px; height: 156px; border-radius: 50%; margin-bottom: 34px;
    position: relative; opacity: 0;
    box-shadow: 0 0 60px rgba(245, 213, 142, 0.32), 0 0 110px rgba(56, 189, 248, 0.25);
  }
  #emblem-wrap img {
    width: 100%; height: 100%; border-radius: 50%; object-fit: cover;
    border: 2px solid rgba(245, 213, 142, 0.65);
  }
  #title {
    font-size: 92px; font-weight: 800; text-transform: uppercase;
    background: linear-gradient(90deg, #E2E8F0 0%, #FFFFFF 38%, #F5D58E 78%, #E5B964 100%);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    filter: drop-shadow(0 8px 28px rgba(0, 0, 0, 0.85));
    opacity: 0; white-space: nowrap;
  }
  #divider {
    height: 2px; width: 0px; margin: 22px 0 20px;
    background: linear-gradient(90deg, transparent 0%, #38BDF8 25%, #F5D58E 75%, transparent 100%);
    opacity: 0;
  }
  #subtitle {
    font-size: 26px; font-weight: 600; letter-spacing: 11px;
    color: #BAE6FD; text-transform: uppercase; opacity: 0;
    text-shadow: 0 4px 18px rgba(0,0,0,0.9);
  }
  #flare {
    position: absolute; top: 50%; left: 0; width: 100%; height: 12px;
    transform: translateY(-50%); z-index: 9; pointer-events: none;
    background: linear-gradient(90deg, transparent 0%, rgba(56,189,248,0.0) 15%, rgba(245,213,142,0.95) 50%, rgba(56,189,248,0.0) 85%, transparent 100%);
    filter: blur(4px); opacity: 0; mix-blend-mode: screen;
  }
  #flare-core {
    position: absolute; top: 50%; left: 50%; width: 320px; height: 140px;
    transform: translate(-50%, -50%); z-index: 10; pointer-events: none;
    background: radial-gradient(ellipse at center, rgba(255,255,255,0.95) 0%, rgba(245,213,142,0.55) 35%, transparent 72%);
    filter: blur(12px); opacity: 0; mix-blend-mode: screen;
  }
  #fade-black {
    position: absolute; inset: 0; background: #000; z-index: 20; opacity: 0; pointer-events: none;
  }
</style>
</head>
<body>
<div id="stage">
  <img id="bg-horizon" src="" alt="" />
  <canvas id="stars" width="1920" height="1080"></canvas>
  <div id="vignette"></div>
  <div id="center-lockup">
    <div id="emblem-wrap"><img id="emblem-img" src="" alt="" /></div>
    <div id="title"></div>
    <div id="divider"></div>
    <div id="subtitle"></div>
  </div>
  <div id="flare"></div>
  <div id="flare-core"></div>
  <div id="fade-black"></div>
</div>
<script>
const CFG = __CFG_JSON__;
const bg = document.getElementById("bg-horizon");
const emblemWrap = document.getElementById("emblem-wrap");
const titleEl = document.getElementById("title");
const divEl = document.getElementById("divider");
const subEl = document.getElementById("subtitle");
const flare = document.getElementById("flare");
const flareCore = document.getElementById("flare-core");
const fadeBlack = document.getElementById("fade-black");
const canvas = document.getElementById("stars");
const ctx = canvas.getContext("2d");

bg.src = CFG.bg_uri;
document.getElementById("emblem-img").src = CFG.avatar_uri;
titleEl.textContent = CFG.title;
subEl.textContent = CFG.subtitle;

function mulberry32(a) {
  return function() {
    let t = a += 0x6D2B79F5;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const rng = mulberry32(42026);
const STARS = Array.from({length: 140}, () => ({
  angle: rng() * Math.PI * 2,
  dist: 40 + rng() * 980,
  speed: 65 + rng() * 180,
  r: 1.0 + rng() * 2.4,
  gold: rng() > 0.72
}));

function easeOutExpo(x) { return x >= 1 ? 1 : 1 - Math.pow(2, -10 * x); }
function easeInOutCubic(x) { return x < 0.5 ? 4*x*x*x : 1 - Math.pow(-2*x+2, 3)/2; }
function clamp01(x) { return Math.max(0, Math.min(1, x)); }

window.render = function(t) {
  const dur = CFG.duration;

  // 1. Campo estelar 3D com warp suave desacelerando
  ctx.clearRect(0, 0, 1920, 1080);
  const warpFactor = 1.0 + (1.0 - easeOutExpo(clamp01(t / 1.2))) * 2.8;
  for (const s of STARS) {
    const d = s.dist + t * s.speed * (0.45 + 0.55 * warpFactor);
    const x = 960 + Math.cos(s.angle) * d;
    const y = 540 + Math.sin(s.angle) * d * 0.65;
    if (x < -20 || x > 1940 || y < -20 || y > 1100) continue;
    const alpha = clamp01(t / 0.4) * (0.3 + 0.65 * clamp01(d / 600));
    ctx.beginPath();
    ctx.arc(x, y, s.r, 0, Math.PI * 2);
    ctx.fillStyle = s.gold ? `rgba(245,213,142,${alpha.toFixed(2)})` : `rgba(200,232,255,${alpha.toFixed(2)})`;
    ctx.fill();
  }

  // 2. Fundo do horizonte planetário acendendo com zoom cinematográfico
  const bgIn = easeOutExpo(clamp01((t - 0.15) / 1.1));
  const bgScale = 1.14 - 0.11 * easeOutExpo(clamp01(t / dur));
  bg.style.opacity = (bgIn * 0.92).toFixed(3);
  bg.style.transform = `scale(${bgScale.toFixed(4)})`;

  // 3. Emblema Eclipse entrando com escala suave
  const embP = easeOutExpo(clamp01((t - 0.25) / 0.85));
  emblemWrap.style.opacity = embP.toFixed(3);
  emblemWrap.style.transform = `scale(${(0.72 + 0.28 * embP).toFixed(4)})`;

  // 4. Feixe anamórfico varrendo o centro (0.55s -> 1.55s)
  const flP = clamp01((t - 0.50) / 1.10);
  if (flP > 0 && flP < 1) {
    const bell = Math.sin(flP * Math.PI);
    const sweepX = -480 + flP * 960;
    flare.style.opacity = (bell * 0.95).toFixed(3);
    flare.style.transform = `translate(${sweepX.toFixed(1)}px, 38px) scaleY(${(0.6 + bell * 1.4).toFixed(2)})`;
    flareCore.style.opacity = (bell * 0.85).toFixed(3);
    flareCore.style.transform = `translate(calc(-50% + ${sweepX.toFixed(1)}px), calc(-50% + 38px)) scale(${(0.7 + bell * 0.6).toFixed(2)})`;
  } else {
    flare.style.opacity = "0";
    flareCore.style.opacity = "0";
  }

  // 5. Título revelando com tracking fechando (estilo trailer de cinema!)
  const titP = easeOutExpo(clamp01((t - 0.72) / 1.15));
  const tracking = 32 - 14 * titP;
  titleEl.style.opacity = titP.toFixed(3);
  titleEl.style.letterSpacing = `${tracking.toFixed(2)}px`;
  titleEl.style.transform = `translateY(${((1 - titP) * 14).toFixed(1)}px)`;

  // 6. Linha divisória abrindo do centro + Subtítulo
  const divP = easeInOutCubic(clamp01((t - 1.15) / 0.75));
  divEl.style.opacity = divP.toFixed(3);
  divEl.style.width = `${(divP * 680).toFixed(1)}px`;

  const subP = easeOutExpo(clamp01((t - 1.35) / 0.80));
  subEl.style.opacity = subP.toFixed(3);
  subEl.style.transform = `translateY(${((1 - subP) * 12).toFixed(1)}px)`;

  // 7. Fade-out limpo nos últimos 0.45s
  const outP = clamp01((t - (dur - 0.45)) / 0.45);
  fadeBlack.style.opacity = outP.toFixed(3);
};

window.render(0);
</script>
</body>
</html>
"""


def _img_uri(path: Path, max_w: int = 1920) -> str:
    img = Image.open(path).convert("RGB")
    img.thumbnail((max_w, max_w), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=90)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def _synth_intro_stinger(out_wav: Path, duration: float = 3.4) -> Path:
    """
    Sintetiza um stinger musical cinematográfico limpo em Dsus2 (estilo Interstellar / Netflix):
    acorde harmônico crescente com sub-bass limpo, quinta justa e shimmer reverberante (ZERO ruído de sopro!).
    """
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", f"sine=frequency=73.42:duration={duration}",   # D2 sub
            "-f", "lavfi", "-i", f"sine=frequency=146.83:duration={duration}",  # D3 base
            "-f", "lavfi", "-i", f"sine=frequency=220.00:duration={duration}",  # A3 quinta
            "-f", "lavfi", "-i", f"sine=frequency=293.66:duration={duration}",  # D4 oitava
            "-f", "lavfi", "-i", f"sine=frequency=329.63:duration={duration}",  # E4 sus2 cinema
            "-f", "lavfi", "-i", f"sine=frequency=659.25:duration={duration}",  # E5 shimmer
            "-filter_complex",
            (
                "[0:a]volume=0.38,afade=t=in:st=0.0:d=0.45,afade=t=out:st=2.2:d=1.2[a0];"
                "[1:a]volume=0.26,afade=t=in:st=0.15:d=0.65,afade=t=out:st=2.3:d=1.1[a1];"
                "[2:a]volume=0.22,afade=t=in:st=0.35:d=0.70,afade=t=out:st=2.3:d=1.1[a2];"
                "[3:a]volume=0.16,afade=t=in:st=0.55:d=0.65,afade=t=out:st=2.4:d=1.0[a3];"
                "[4:a]volume=0.14,afade=t=in:st=0.70:d=0.60,afade=t=out:st=2.4:d=1.0[a4];"
                "[5:a]volume=0.07,afade=t=in:st=0.85:d=0.50,afade=t=out:st=2.1:d=1.3[a5];"
                "[a0][a1][a2][a3][a4][a5]amix=inputs=6:normalize=0,"
                "lowpass=f=1800,aecho=0.8:0.85:90|160:0.42|0.28,"
                "loudnorm=I=-14:TP=-1.5:LRA=11[out]"
            ),
            "-map", "[out]", "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2",
            str(out_wav),
        ],
        check=True,
        timeout=45,
    )
    return out_wav


def _find_browser() -> Optional[str]:
    for c in [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ]:
        if Path(c).exists():
            return c
    return shutil.which("msedge") or shutil.which("chrome")


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


async def _capture_intro_frames(ws_url: str, html_uri: str, total_frames: int, fps: int, ffmpeg_stdin) -> None:
    msg_id = 0

    async def send(ws, method: str, params: Optional[dict] = None) -> dict:
        nonlocal msg_id
        msg_id += 1
        await ws.send(json.dumps({"id": msg_id, "method": method, "params": params or {}}))
        while True:
            data = json.loads(await ws.recv())
            if data.get("id") == msg_id:
                return data.get("result", {})

    async with websockets.connect(ws_url, max_size=25 * 1024 * 1024) as ws:
        await send(ws, "Page.enable")
        await send(
            ws,
            "Emulation.setDeviceMetricsOverride",
            {"width": 1920, "height": 1080, "deviceScaleFactor": 1, "mobile": False},
        )
        await send(ws, "Page.navigate", {"url": html_uri})
        await asyncio.sleep(0.7)
        for i in range(total_frames):
            t = i / fps
            await send(ws, "Runtime.evaluate", {"expression": f"window.render({t:.4f});"})
            shot = await send(ws, "Page.captureScreenshot", {"format": "jpeg", "quality": 90})
            if shot.get("data"):
                ffmpeg_stdin.write(base64.b64decode(shot["data"]))


def ensure_channel_intro(
    lang: str = "pt-BR",
    width: int = 1920,
    height: int = 1080,
    fps: int = 30,
    force_rebuild: bool = False,
) -> Path:
    out_dir = BASE_DIR / "assets" / "branding"
    out_dir.mkdir(parents=True, exist_ok=True)
    intro_mp4 = out_dir / f"intro_{lang}.mp4"
    if (not force_rebuild) and intro_mp4.exists() and intro_mp4.stat().st_size > 100_000:
        return intro_mp4

    bg_raw = BASE_DIR / "branding" / "banner_bg_raw.png"
    av_path = BASE_DIR / "branding" / "avatar_800x800.png"
    duration = 3.4

    app_cfg = load_config()
    taglines = (app_cfg.get("project") or {}).get("tagline") or {}
    default_sub = "HISTÓRIAS E DESCOBERTAS REAIS" if lang.startswith("pt") else "REAL STORIES & DISCOVERIES"
    cfg = {
        "duration": duration,
        "title": get_channel_name(lang).upper(),
        "subtitle": str(taglines.get(lang) or default_sub).upper(),
        "bg_uri": _img_uri(bg_raw, max_w=1920),
        "avatar_uri": _img_uri(av_path, max_w=320),
    }

    work_dir = out_dir / f"_work_intro_{lang}"
    work_dir.mkdir(parents=True, exist_ok=True)
    html_path = work_dir / f"intro_{lang}.html"
    html_path.write_text(INTRO_HTML.replace("__CFG_JSON__", json.dumps(cfg, ensure_ascii=False)), encoding="utf-8")

    stinger_wav = work_dir / "stinger.wav"
    _synth_intro_stinger(stinger_wav, duration=duration)

    raw_vid = work_dir / "silent.mp4"
    browser = _find_browser()
    if not browser:
        raise RuntimeError("Navegador Chrome/Edge não encontrado para renderizar a vinheta.")

    port = _free_port()
    profile = (work_dir / "cdp").resolve()
    profile.mkdir(parents=True, exist_ok=True)
    proc = subprocess.Popen(
        [
            browser, "--headless=new", "--disable-gpu", "--no-first-run",
            "--no-default-browser-check", f"--remote-debugging-port={port}",
            f"--user-data-dir={profile}", "--window-size=1920,1080", "about:blank",
        ],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )

    try:
        ws_url = None
        for _ in range(30):
            try:
                tabs = requests.get(f"http://127.0.0.1:{port}/json", timeout=1).json()
                tab = next((x for x in tabs if x.get("type") == "page" and x.get("webSocketDebuggerUrl")), None)
                if tab:
                    ws_url = tab["webSocketDebuggerUrl"]
                    break
            except Exception:
                time.sleep(0.25)

        total_frames = int(round(duration * fps))
        ff = subprocess.Popen(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-f", "image2pipe", "-vcodec", "mjpeg", "-framerate", str(fps),
                "-i", "-",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                "-pix_fmt", "yuv420p", str(raw_vid),
            ],
            stdin=subprocess.PIPE,
        )
        asyncio.run(_capture_intro_frames(ws_url, html_path.resolve().as_uri(), total_frames, fps, ff.stdin))
        ff.stdin.close()
        ff.wait(timeout=120)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()

    # Junta vídeo animado + stinger musical Dsus2
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(raw_vid),
            "-i", str(stinger_wav),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
            "-movflags", "+faststart", "-shortest",
            str(intro_mp4),
        ],
        check=True,
        timeout=60,
    )
    return intro_mp4
