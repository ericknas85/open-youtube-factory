"""
Motor v3.0 de Cenas Visuais Científicas Originais e Title Cards de Capítulo.
Renderiza em 1920x1080 @ 30fps via Chrome/Edge Headless (CDP) + FFmpeg,
com estética Deep Space Cinema (Apple TV+ / Netflix / IMAX):
- Title Cards de Capítulo em tela cheia (2.8s) com acorde musical limpo (substitui caixas genéricas)
- Cenas animadas exclusivas:
  1. motion_blackhole  -> Buraco negro / Estrela Buraco Negro com disco de acreção luminoso
  2. motion_scale      -> Comparação de escala cósmica animada (círculos concêntricos + métricas)
  3. motion_timeline   -> Linha do tempo cósmica animada (Big Bang -> Descoberta -> Hoje)
  4. motion_telemetry  -> Espectro infravermelho / Redshift JWST animado
"""

import asyncio
import base64
import html as html_lib
import json
import shutil
import socket
import subprocess
import time
import urllib.request
from pathlib import Path
from typing import List, Optional

import websockets


def _find_browser() -> Optional[str]:
    for c in [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    ]:
        if Path(c).exists():
            return c
    return shutil.which("msedge") or shutil.which("chrome")


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


async def _capture_frames_cdp(ws_url: str, html_uri: str, total_frames: int, fps: int, ffmpeg_stdin) -> None:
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
        await asyncio.sleep(0.55)
        for i in range(total_frames):
            t = i / fps
            await send(
                ws,
                "Runtime.evaluate",
                {"expression": f"window.__setTime({t:.4f});", "returnByValue": True},
            )
            shot = await send(ws, "Page.captureScreenshot", {"format": "jpeg", "quality": 91})
            raw = base64.b64decode(shot["data"])
            ffmpeg_stdin.write(raw)
        ffmpeg_stdin.close()


def _render_html_to_video(
    html_code: str,
    duration: float,
    output_mp4: Path,
    work_dir: Path,
    audio_path: Optional[Path] = None,
    fps: int = 30,
) -> Path:
    browser = _find_browser()
    if not browser:
        raise RuntimeError("Chrome/Edge não encontrado para renderizar cena motion v3.0.")

    work_dir = work_dir.resolve()
    output_mp4 = output_mp4.resolve()
    work_dir.mkdir(parents=True, exist_ok=True)
    output_mp4.parent.mkdir(parents=True, exist_ok=True)

    html_path = work_dir / f"{output_mp4.stem}.html"
    html_path.write_text(html_code, encoding="utf-8")

    port = _free_port()
    profile_dir = work_dir / f"_prof_{output_mp4.stem}"
    profile_dir.mkdir(parents=True, exist_ok=True)

    bproc = subprocess.Popen(
        [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--hide-scrollbars",
            "--window-size=1920,1080",
            f"--remote-debugging-port={port}",
            f"--user-data-dir={str(profile_dir)}",
            "about:blank",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    total_frames = max(1, int(round(duration * fps)))
    ff_cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "image2pipe", "-vcodec", "mjpeg", "-r", str(fps), "-i", "-",
    ]
    if audio_path and audio_path.exists():
        ff_cmd += ["-i", str(audio_path), "-map", "0:v:0", "-map", "1:a:0"]
    else:
        ff_cmd += ["-map", "0:v:0"]

    ff_cmd += [
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
        "-pix_fmt", "yuv420p", "-r", str(fps),
    ]
    if audio_path and audio_path.exists():
        ff_cmd += ["-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k", "-shortest"]
    ff_cmd += ["-movflags", "+faststart", str(output_mp4)]

    ff_proc = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE)
    try:
        ws_url = None
        for _ in range(45):
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/json", timeout=1.5) as resp:
                    tabs = json.loads(resp.read().decode("utf-8"))
                    for t in tabs:
                        if t.get("type") == "page" and t.get("webSocketDebuggerUrl"):
                            ws_url = t["webSocketDebuggerUrl"]
                            break
                if ws_url:
                    break
            except Exception:
                time.sleep(0.18)
        if not ws_url:
            raise RuntimeError("Não conectou ao CDP do navegador para cena motion v3.0.")

        asyncio.run(_capture_frames_cdp(ws_url, html_path.as_uri(), total_frames, fps, ff_proc.stdin))
        ff_proc.wait(timeout=180)
        if ff_proc.returncode != 0:
            raise RuntimeError(f"FFmpeg falhou em {output_mp4.name} (code {ff_proc.returncode})")
    finally:
        try:
            bproc.terminate()
            bproc.wait(timeout=5)
        except Exception:
            bproc.kill()
        shutil.rmtree(profile_dir, ignore_errors=True)

    return output_mp4


def _build_chapter_chime(out_wav: Path, duration: float = 2.6) -> Path:
    """Acorde musical sutil e elegante (D3 + A3 + E4) para abertura de capítulo, 48kHz stereo."""
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", f"sine=frequency=146.83:duration={duration}",
            "-f", "lavfi", "-i", f"sine=frequency=220.00:duration={duration}",
            "-f", "lavfi", "-i", f"sine=frequency=329.63:duration={duration}",
            "-filter_complex",
            (
                "[0:a]volume=0.22,afade=t=in:st=0.0:d=0.35,afade=t=out:st=1.4:d=1.2[a0];"
                "[1:a]volume=0.16,afade=t=in:st=0.12:d=0.45,afade=t=out:st=1.5:d=1.1[a1];"
                "[2:a]volume=0.11,afade=t=in:st=0.24:d=0.50,afade=t=out:st=1.5:d=1.1[a2];"
                "[a0][a1][a2]amix=inputs=3:normalize=0,lowpass=f=1600,"
                "aecho=0.8:0.8:80|150:0.35|0.22,loudnorm=I=-16:TP=-2.0:LRA=11[out]"
            ),
            "-map", "[out]", "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2",
            str(out_wav),
        ],
        check=True,
        timeout=30,
    )
    return out_wav


def render_chapter_card(
    act_label: str,
    title: str,
    output_mp4: Path,
    work_dir: Path,
    duration: float = 2.6,
    fps: int = 30,
) -> Path:
    """
    Title Card Cinematográfico de Capítulo (2.6s, 1920x1080 @ 30fps, 48kHz stereo).
    Substitui completamente caixinhas genéricas no canto da tela.
    """
    act_esc = html_lib.escape(act_label.upper())
    title_esc = html_lib.escape(title.upper())
    chime_wav = work_dir / f"{output_mp4.stem}_chime.wav"
    _build_chapter_chime(chime_wav, duration=duration)

    html_code = f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"/>
<style>
  * {{ box-sizing:border-box; margin:0; padding:0; }}
  html, body {{
    width:1920px; height:1080px; overflow:hidden; background:#03060f;
    font-family:'Bahnschrift','Segoe UI',system-ui,sans-serif;
  }}
  canvas {{ position:absolute; inset:0; width:1920px; height:1080px; }}
  .wrap {{
    position:absolute; inset:0; display:flex; flex-direction:column;
    align-items:center; justify-content:center; padding:0 180px; text-align:center;
  }}
  .act {{
    font-size:24px; font-weight:600; letter-spacing:14px; color:#38BDF8;
    margin-bottom:24px; opacity:0;
    text-shadow:0 0 24px rgba(56,189,248,0.45);
  }}
  .title {{
    font-size:74px; font-weight:700; letter-spacing:16px; line-height:1.15;
    background:linear-gradient(180deg, #ffffff 15%, #f5d58e 95%);
    -webkit-background-clip:text; -webkit-text-fill-color:transparent;
    filter:drop-shadow(0 10px 35px rgba(0,0,0,0.9));
    opacity:0;
  }}
  .line {{
    margin-top:34px; height:2px; width:0px;
    background:linear-gradient(90deg, transparent, #38BDF8, #F5D58E, transparent);
    opacity:0;
  }}
  .flare {{
    position:absolute; left:50%; top:50%; width:1500px; height:3px;
    transform:translate(-50%,-50%);
    background:linear-gradient(90deg, transparent, rgba(245,213,142,0.75), rgba(255,255,255,0.95), rgba(56,189,248,0.75), transparent);
    filter:blur(2px); opacity:0;
  }}
</style></head><body>
<canvas id="bg" width="1920" height="1080"></canvas>
<div class="flare" id="flare"></div>
<div class="wrap" id="wrap">
  <div class="act" id="act">{act_esc}</div>
  <div class="title" id="title">{title_esc}</div>
  <div class="line" id="line"></div>
</div>
<script>
const c = document.getElementById('bg'), ctx = c.getContext('2d');
const stars = Array.from({{length:260}}, (_,i)=>({{
  x: (Math.sin(i*78.233)*43758.5453 % 1 + 1) % 1 * 1920,
  y: (Math.sin(i*19.193)*19283.1234 % 1 + 1) % 1 * 1080,
  r: 0.7 + ((i*17)%10)*0.18,
  sp: 12 + (i%5)*6,
  gold: i%9===0
}}));
const easeOut = t => 1 - Math.pow(1 - Math.max(0, Math.min(1, t)), 3);
const dur = {duration:.3f};

window.__setTime = function(t) {{
  const g = ctx.createRadialGradient(960, 540, 60, 960, 540, 1100);
  g.addColorStop(0, '#0a1428');
  g.addColorStop(0.55, '#050916');
  g.addColorStop(1, '#02040a');
  ctx.fillStyle = g;
  ctx.fillRect(0,0,1920,1080);

  for (const s of stars) {{
    const x = (s.x + t * s.sp) % 1920;
    ctx.fillStyle = s.gold ? 'rgba(245,213,142,0.55)' : 'rgba(220,235,255,0.45)';
    ctx.beginPath(); ctx.arc(x, s.y, s.r, 0, Math.PI*2); ctx.fill();
  }}

  const inP = easeOut(t / 0.85);
  const outP = t > (dur - 0.55) ? Math.max(0, 1 - (t - (dur - 0.55))/0.55) : 1;
  const master = outP;

  const act = document.getElementById('act');
  act.style.opacity = (easeOut(t / 0.55) * master).toFixed(3);
  act.style.transform = `translateY(${{(1 - inP)*18}}px)`;

  const title = document.getElementById('title');
  title.style.opacity = (easeOut((t - 0.12)/0.7) * master).toFixed(3);
  title.style.letterSpacing = `${{20 - inP*11}}px`;
  title.style.transform = `scale(${{0.96 + inP*0.04}})`;

  const line = document.getElementById('line');
  line.style.opacity = (easeOut((t - 0.25)/0.6) * master).toFixed(3);
  line.style.width = `${{easeOut((t - 0.25)/0.75) * 620}}px`;

  const fl = document.getElementById('flare');
  const fp = Math.max(0, Math.sin(Math.min(1, t/1.1) * Math.PI));
  fl.style.opacity = (fp * 0.65 * master).toFixed(3);
  fl.style.transform = `translate(${{-50 + (t/dur)*22 - 11}}%, -50%) scaleX(${{0.4 + fp*0.9}})`;
}};
window.__setTime(0);
</script></body></html>"""

    return _render_html_to_video(
        html_code=html_code,
        duration=duration,
        output_mp4=output_mp4,
        work_dir=work_dir,
        audio_path=chime_wav,
        fps=fps,
    )


def render_motion_scene(
    kind: str,
    title: str,
    subtitle: str,
    duration: float,
    output_video_only: Path,
    work_dir: Path,
    fps: int = 30,
) -> Path:
    """
    Renderiza uma cena científica cinematográfica 100% original (vídeo mudo 1920x1080 @ 30fps)
    para ser combinada à narração contínua da cena.
    Tipos suportados:
      - motion_blackhole : Disco de acreção + lente gravitacional + jato relativístico
      - motion_scale     : Comparação de escala cósmica animada
      - motion_timeline  : Linha do tempo cósmica animada (Big Bang -> Descoberta -> Hoje)
      - motion_telemetry : Espectro infravermelho / Redshift JWST animado
    """
    t_esc = html_lib.escape((title or "").upper())
    s_esc = html_lib.escape(subtitle or "")

    if kind == "motion_scale":
        canvas_js = """
  // Comparação de escala cósmica: Sol vs Gigante vs Estrela Buraco Negro
  const p = easeOut(t / Math.min(dur * 0.72, 5.5));
  const drift = t * 14;
  // Grade radial sutil de telemetria
  ctx.strokeStyle = 'rgba(56,189,248,0.10)';
  ctx.lineWidth = 1;
  for (let r = 120; r <= 720; r += 120) {
    ctx.beginPath(); ctx.arc(960, 540, r, 0, Math.PI*2); ctx.stroke();
  }
  // Disco externo: Estrela Buraco Negro (escala colossal)
  const rBig = 120 + p * 305;
  const gBig = ctx.createRadialGradient(960, 540, rBig*0.25, 960, 540, rBig);
  gBig.addColorStop(0, 'rgba(245,160,70,0.08)');
  gBig.addColorStop(0.75, 'rgba(220,70,40,0.28)');
  gBig.addColorStop(0.96, 'rgba(245,213,142,0.85)');
  gBig.addColorStop(1, 'rgba(245,213,142,0)');
  ctx.fillStyle = gBig;
  ctx.beginPath(); ctx.arc(960, 540, rBig, 0, Math.PI*2); ctx.fill();
  ctx.strokeStyle = 'rgba(245,213,142,0.85)';
  ctx.lineWidth = 2.5;
  ctx.beginPath(); ctx.arc(960, 540, rBig*0.97, 0, Math.PI*2); ctx.stroke();

  // Núcleo escuro (buraco negro interior)
  const rCore = 28 + p * 42;
  ctx.fillStyle = '#02040a';
  ctx.beginPath(); ctx.arc(960, 540, rCore, 0, Math.PI*2); ctx.fill();
  ctx.strokeStyle = '#38BDF8';
  ctx.lineWidth = 2;
  ctx.beginPath(); ctx.arc(960, 540, rCore + 3, 0, Math.PI*2); ctx.stroke();

  // Ponto de referência comparativo (Sol)
  const sunX = 960 - rBig - 150 + drift*0.4;
  ctx.fillStyle = '#FFE4A0';
  ctx.shadowColor = '#F5D58E'; ctx.shadowBlur = 18;
  ctx.beginPath(); ctx.arc(sunX, 540, 7, 0, Math.PI*2); ctx.fill();
  ctx.shadowBlur = 0;

  // Linha de medida minimalista
  ctx.strokeStyle = 'rgba(255,255,255,0.45)';
  ctx.setLineDash([6, 6]);
  ctx.beginPath(); ctx.moveTo(sunX + 16, 540); ctx.lineTo(960 - rBig - 10, 540); ctx.stroke();
  ctx.setLineDash([]);
"""
    elif kind == "motion_timeline":
        canvas_js = """
  // Linha do tempo cósmica animada (Big Bang -> 400M anos -> 13,8 Bi anos)
  const p = easeOut(t / Math.min(dur * 0.78, 6.0));
  const y = 550;
  const xStart = 210, xEnd = 1710;
  const curX = xStart + (xEnd - xStart) * p;

  // Linha base
  ctx.strokeStyle = 'rgba(255,255,255,0.16)';
  ctx.lineWidth = 3;
  ctx.beginPath(); ctx.moveTo(xStart, y); ctx.lineTo(xEnd, y); ctx.stroke();

  // Linha ativa luminosa
  const lg = ctx.createLinearGradient(xStart, y, curX, y);
  lg.addColorStop(0, '#38BDF8');
  lg.addColorStop(1, '#F5D58E');
  ctx.strokeStyle = lg;
  ctx.lineWidth = 5;
  ctx.beginPath(); ctx.moveTo(xStart, y); ctx.lineTo(curX, y); ctx.stroke();

  const marks = [
    { frac: 0.0, top: 'BIG BANG', bot: '0 ANOS', accent: false },
    { frac: 0.28, top: 'DESCOBERTA JWST', bot: '400 MILHÕES DE ANOS', accent: true },
    { frac: 0.65, top: 'GALÁXIAS MODERNAS', bot: '4 BILHÕES DE ANOS', accent: false },
    { frac: 1.0, top: 'UNIVERSO ATUAL', bot: '13,8 BILHÕES DE ANOS', accent: false },
  ];
  for (const m of marks) {
    const mx = xStart + (xEnd - xStart) * m.frac;
    const vis = Math.max(0, Math.min(1, (p - m.frac + 0.14) / 0.14));
    if (vis <= 0) continue;
    ctx.save();
    ctx.globalAlpha = vis;
    if (m.accent) {
      const pulse = 18 + Math.sin(t * 5) * 6;
      ctx.fillStyle = 'rgba(245,213,142,0.22)';
      ctx.beginPath(); ctx.arc(mx, y, pulse * 1.8, 0, Math.PI*2); ctx.fill();
    }
    ctx.fillStyle = m.accent ? '#F5D58E' : '#38BDF8';
    ctx.beginPath(); ctx.arc(mx, y, m.accent ? 12 : 8, 0, Math.PI*2); ctx.fill();

    ctx.fillStyle = m.accent ? '#F5D58E' : '#E2E8F0';
    ctx.font = m.accent ? '700 24px Bahnschrift, Segoe UI' : '600 20px Bahnschrift, Segoe UI';
    ctx.textAlign = 'center';
    ctx.fillText(m.top, mx, y - 34);
    ctx.fillStyle = 'rgba(203,213,225,0.78)';
    ctx.font = '500 18px Bahnschrift, Segoe UI';
    ctx.fillText(m.bot, mx, y + 46);
    ctx.restore();
  }
"""
    elif kind == "motion_telemetry":
        canvas_js = """
  // Espectro infravermelho / Redshift JWST animado
  const p = easeOut(t / Math.min(dur * 0.75, 5.5));
  // Eixo de ondas
  ctx.strokeStyle = 'rgba(56,189,248,0.16)';
  ctx.lineWidth = 1;
  for (let gx = 200; gx <= 1720; gx += 190) {
    ctx.beginPath(); ctx.moveTo(gx, 280); ctx.lineTo(gx, 800); ctx.stroke();
  }
  for (let gy = 300; gy <= 780; gy += 120) {
    ctx.beginPath(); ctx.moveTo(200, gy); ctx.lineTo(1720, gy); ctx.stroke();
  }

  // Onda de luz esticando (Redshift cósmico)
  const waveEnd = 220 + 1480 * p;
  ctx.lineWidth = 4;
  const wg = ctx.createLinearGradient(220, 0, 1700, 0);
  wg.addColorStop(0, '#38BDF8');
  wg.addColorStop(0.45, '#F5D58E');
  wg.addColorStop(1, '#EF4444');
  ctx.strokeStyle = wg;
  ctx.shadowColor = 'rgba(239,68,68,0.45)';
  ctx.shadowBlur = 14;
  ctx.beginPath();
  for (let x = 220; x <= waveEnd; x += 4) {
    const f = (x - 220) / 1480;
    const freq = 0.055 * (1 - f * 0.72);
    const amp = 75 + Math.sin(f * Math.PI) * 55;
    const y = 540 + Math.sin(x * freq - t * 4.2) * amp;
    if (x === 220) ctx.moveTo(x, y); else ctx.lineTo(x, y);
  }
  ctx.stroke();
  ctx.shadowBlur = 0;

  // Rótulos limpos de espectro
  ctx.font = '600 19px Bahnschrift, Segoe UI';
  ctx.fillStyle = '#38BDF8'; ctx.textAlign = 'left';
  ctx.fillText('LUZ EMITIDA (ULTRAVIOLETA / VISÍVEL)', 220, 255);
  ctx.fillStyle = '#F87171'; ctx.textAlign = 'right';
  ctx.fillText('ESTIRADA PARA O INFRAVERMELHO (JWST)', 1700, 255);
"""
    else:
        # motion_blackhole (padrão cinematográfico: disco de acreção + lente gravitacional + jatos)
        canvas_js = """
  // Simulação cinematográfica de Buraco Negro / Disco de Acreção
  const cx = 960, cy = 540;
  const zoom = 1.0 + (t / dur) * 0.14;
  ctx.save();
  ctx.translate(cx, cy);
  ctx.scale(zoom, zoom);

  // Jatos polares suaves
  const jg = ctx.createLinearGradient(0, -480, 0, 480);
  jg.addColorStop(0, 'rgba(56,189,248,0)');
  jg.addColorStop(0.35, 'rgba(56,189,248,0.16)');
  jg.addColorStop(0.5, 'rgba(245,213,142,0.35)');
  jg.addColorStop(0.65, 'rgba(56,189,248,0.16)');
  jg.addColorStop(1, 'rgba(56,189,248,0)');
  ctx.fillStyle = jg;
  ctx.beginPath();
  ctx.moveTo(-10, 0); ctx.lineTo(-46, -480); ctx.lineTo(46, -480); ctx.lineTo(10, 0);
  ctx.lineTo(46, 480); ctx.lineTo(-46, 480); ctx.closePath(); ctx.fill();

  // Arco de lente gravitacional (anel superior/inferior)
  for (let k = 0; k < 4; k++) {
    ctx.strokeStyle = k === 0 ? 'rgba(255,244,210,0.85)' : `rgba(245,175,90,${0.32 - k*0.06})`;
    ctx.lineWidth = 4 + k * 7;
    ctx.beginPath();
    ctx.arc(0, 0, 178 + k * 9, 0, Math.PI * 2);
    ctx.stroke();
  }

  // Disco de acreção inclinado com partículas orbitais
  ctx.save();
  ctx.rotate(-0.14);
  for (let ring = 0; ring < 7; ring++) {
    const rx = 260 + ring * 44;
    const ry = 62 + ring * 10;
    ctx.strokeStyle = ring < 2 ? 'rgba(255,240,200,0.75)' : `rgba(240,140,60,${0.48 - ring*0.055})`;
    ctx.lineWidth = 5 - ring * 0.4;
    ctx.beginPath();
    ctx.ellipse(0, 0, rx, ry, 0, 0, Math.PI * 2);
    ctx.stroke();
  }
  for (let i = 0; i < 120; i++) {
    const ang = (i * 0.618 * Math.PI * 2) + t * (1.2 + (i % 5) * 0.25);
    const rx = 210 + (i % 26) * 14;
    const ry = rx * 0.24;
    const px = Math.cos(ang) * rx;
    const py = Math.sin(ang) * ry;
    ctx.fillStyle = i % 3 === 0 ? 'rgba(255,245,215,0.85)' : 'rgba(245,165,85,0.65)';
    ctx.beginPath(); ctx.arc(px, py, 1.8 + (i%3)*0.7, 0, Math.PI*2); ctx.fill();
  }
  ctx.restore();

  // Horizonte de eventos (negro absoluto)
  ctx.fillStyle = '#010206';
  ctx.beginPath(); ctx.arc(0, 0, 168, 0, Math.PI * 2); ctx.fill();

  // Anel de fótons fino
  ctx.strokeStyle = 'rgba(255,248,225,0.92)';
  ctx.lineWidth = 2.5;
  ctx.beginPath(); ctx.arc(0, 0, 171, 0, Math.PI * 2); ctx.stroke();

  ctx.restore();
"""

    html_code = f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"/>
<style>
  * {{ box-sizing:border-box; margin:0; padding:0; }}
  html, body {{
    width:1920px; height:1080px; overflow:hidden; background:#03060f;
    font-family:'Bahnschrift','Segoe UI',system-ui,sans-serif;
  }}
  canvas {{ position:absolute; inset:0; width:1920px; height:1080px; }}
  .hud {{
    position:absolute; left:92px; bottom:78px; max-width:960px;
    border-left:3px solid #F5D58E; padding-left:22px; opacity:0;
  }}
  .hud h1 {{
    font-size:34px; font-weight:700; letter-spacing:4px; color:#FFFFFF;
    text-shadow:0 4px 20px rgba(0,0,0,0.9);
  }}
  .hud p {{
    margin-top:8px; font-size:21px; font-weight:500; letter-spacing:2px;
    color:rgba(203,213,225,0.88);
  }}
</style></head><body>
<canvas id="c" width="1920" height="1080"></canvas>
<div class="hud" id="hud">
  <h1>{t_esc}</h1>
  <p>{s_esc}</p>
</div>
<script>
const c = document.getElementById('c'), ctx = c.getContext('2d');
const dur = {duration:.3f};
const easeOut = x => 1 - Math.pow(1 - Math.max(0, Math.min(1, x)), 3);
const stars = Array.from({{length:240}}, (_,i)=>({{
  x: (Math.sin(i*41.233)*43758.5453 % 1 + 1) % 1 * 1920,
  y: (Math.sin(i*17.193)*19283.1234 % 1 + 1) % 1 * 1080,
  r: 0.6 + ((i*13)%10)*0.16,
  sp: 5 + (i%4)*4,
  gold: i%8===0
}}));

window.__setTime = function(t) {{
  const bg = ctx.createRadialGradient(960, 540, 80, 960, 540, 1150);
  bg.addColorStop(0, '#0a1326');
  bg.addColorStop(0.6, '#050914');
  bg.addColorStop(1, '#02040a');
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, 1920, 1080);

  for (const s of stars) {{
    const x = (s.x + t * s.sp) % 1920;
    ctx.fillStyle = s.gold ? 'rgba(245,213,142,0.48)' : 'rgba(220,235,255,0.42)';
    ctx.beginPath(); ctx.arc(x, s.y, s.r, 0, Math.PI*2); ctx.fill();
  }}

  {canvas_js}

  const hud = document.getElementById('hud');
  const hIn = easeOut((t - 0.35) / 0.7);
  const hOut = t > (dur - 0.5) ? Math.max(0, 1 - (t - (dur - 0.5))/0.5) : 1;
  hud.style.opacity = ("{t_esc}".length > 0 ? (hIn * hOut) : 0).toFixed(3);
  hud.style.transform = `translateY(${{(1 - hIn)*14}}px)`;
}};
window.__setTime(0);
</script></body></html>"""

    return _render_html_to_video(
        html_code=html_code,
        duration=duration,
        output_mp4=output_video_only,
        work_dir=work_dir,
        audio_path=None,
        fps=fps,
    )
