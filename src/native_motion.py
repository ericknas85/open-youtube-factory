"""
Motor v5.0 de Motion Graphics Nativos (Discovery / History Channel / LEMMiNO):
100% Python + NumPy + Pillow + FFmpeg pipe (ZERO Chrome headless, nunca trava!).
Renderiza em 1920x1080 @ 30fps com estética Deep Space Cinema (#050814, #38BDF8, #F5D58E):
  1. render_living_imax_scene -> Arte FLUX/IMAX com poeira cósmica em paralaxe + luz atmosférica + Dado Gigante opcional
  2. render_act_title_card    -> Title Card de Ato em tela cheia (2.6s) + acorde musical Dsus2 em 48kHz stereo
  3. render_timeline_motion   -> Linha do Tempo Cósmica animada (Big Bang -> 400M anos -> Hoje)
  4. render_scale_motion      -> Comparação de Escala animada (Sol vs Estrela Buraco Negro + contador numérico)
  5. render_blackhole_motion  -> Simulação procedural de Buraco Negro / Disco de Acreção + jatos relativísticos
"""

import math
import subprocess
from pathlib import Path
from typing import List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont


W, H = 1920, 1080

def _brand_colors():
    """Lê (primary_rgb, secondary_rgb) dinamicamente do config.yaml (100% White-Label)."""
    try:
        from src.config import load_config
        vcfg = load_config().get("video", {})
        def _h(hx, d):
            h = str(hx or "").strip().lstrip("#")
            return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)) if len(h) == 6 else d
        return _h(vcfg.get("primary_accent"), (243, 240, 231)), _h(vcfg.get("secondary_accent"), (40, 50, 60))
    except Exception:
        return (243, 240, 231), (40, 50, 60)



def _font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    cands = (
        [Path("C:/Windows/Fonts/bahnschrift.ttf"), Path("C:/Windows/Fonts/segoeuib.ttf"), Path("C:/Windows/Fonts/arialbd.ttf")]
        if bold
        else [Path("C:/Windows/Fonts/seguisb.ttf"), Path("C:/Windows/Fonts/segoeui.ttf"), Path("C:/Windows/Fonts/arial.ttf")]
    )
    for p in cands:
        if p.exists():
            return ImageFont.truetype(str(p), size=size)
    return ImageFont.load_default()


def _ease_out(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def _composite_with_glow(base_rgba: Image.Image, glow_layer: Image.Image, sharp_layer: Image.Image, radius: int = 12) -> Image.Image:
    """Adiciona brilho holográfico real (bloom) atrás dos elementos gráficos nítidos."""
    bloom = glow_layer.filter(ImageFilter.GaussianBlur(radius=radius))
    out = Image.alpha_composite(base_rgba, bloom)
    return Image.alpha_composite(out, sharp_layer)


def _open_ffmpeg_pipe(output_mp4: Path, fps: int = 30, audio_path: Optional[Path] = None) -> subprocess.Popen:
    output_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
    ]
    if audio_path and audio_path.exists():
        cmd += ["-i", str(audio_path), "-map", "0:v:0", "-map", "1:a:0"]
    else:
        cmd += ["-map", "0:v:0"]

    cmd += [
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
        "-pix_fmt", "yuv420p", "-r", str(fps),
    ]
    if audio_path and audio_path.exists():
        cmd += ["-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k", "-shortest"]
    else:
        cmd += ["-an"]
    cmd += ["-movflags", "+faststart", str(output_mp4)]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE)


def _make_stars(n: int = 160, seed: int = 42):
    rng = np.random.default_rng(seed)
    return [
        (
            float(rng.uniform(0, W)),
            float(rng.uniform(0, H)),
            float(rng.uniform(1.0, 2.8)),
            float(rng.uniform(14.0, 52.0)),
            bool(rng.random() < 0.25),
            float(rng.uniform(0, 6.28)),
        )
        for _ in range(n)
    ]


def _draw_stars(draw: ImageDraw.ImageDraw, stars: list, t: float, alpha_scale: float = 1.0):
    """Desenha micro-movimento ambiente conforme video.ambient_motion_style no config.yaml (White-Label)."""
    import math
    try:
        from src.config import load_config
        vcfg = load_config().get("video", {})
        style = str(vcfg.get("ambient_motion_style", "none")).strip().lower()
        p_hex = str(vcfg.get("primary_accent", "#C5FF35")).strip().lstrip("#")
        accent = (int(p_hex[0:2], 16), int(p_hex[2:4], 16), int(p_hex[4:6], 16)) if len(p_hex) == 6 else (197, 255, 53)
    except Exception:
        style, accent = "editorial_grid", (197, 255, 53)

    if style == "none":
        return
    if style == "stars":
        for x, y, r, phase in stars:
            tw = int((120 + 110 * math.sin(t * 2.2 + phase)) * alpha_scale)
            draw.ellipse((x - r, y - r, x + r, y + r), fill=(225, 238, 255, max(0, min(255, tw))))
        return
    if style == "light_sweep":
        cx = int(((t % 6.0) / 6.0) * (W + 600) - 300)
        for dx in range(-260, 261, 20):
            a = int(32 * alpha_scale * (1.0 - abs(dx) / 260.0))
            draw.line([(cx + dx, 0), (cx + dx - 220, H)], fill=accent + (max(0, a),), width=20)
        return
    if style == "floating_bokeh":
        for x, y, r, phase in stars[:45]:
            bx = (x + t * 12.0) % W
            by = (y - t * 8.0) % H
            br = int(r * 6 + 6)
            ba = int((22 + 24 * (0.5 + 0.5 * math.sin(t * 1.4 + phase))) * alpha_scale)
            draw.ellipse((bx - br, by - br, bx + br, by + br), fill=accent + (max(0, min(90, ba)),))
        return
    if style == "editorial_grid":
        step = 120
        ox = int((t * 18) % step)
        oy = int((t * 10) % step)
        ga = max(4, int(16 * alpha_scale))
        for x in range(-step, W + step, step):
            draw.line([(x + ox, 0), (x + ox, H)], fill=(243, 240, 231, ga), width=1)
        for y in range(-step, H + step, step):
            draw.line([(0, y + oy), (W, y + oy)], fill=(243, 240, 231, ga), width=1)
        for x in range(-step, W + step, step * 2):
            for y in range(-step, H + step, step * 2):
                px, py = x + ox, y + oy
                pulse = int((55 + 85 * (0.5 + 0.5 * math.sin(t * 2.5 + (x + y) * 0.01))) * alpha_scale)
                draw.line([(px - 6, py), (px + 6, py)], fill=accent + (max(0, min(255, pulse)),), width=2)
                draw.line([(px, py - 6), (px, py + 6)], fill=accent + (max(0, min(255, pulse)),), width=2)


def _build_act_chime(out_wav: Path, duration: float = 2.6) -> Path:
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    whoosh = Path(__file__).resolve().parent.parent / "assets" / "sfx" / "act_whoosh.mp3"
    if whoosh.exists() and whoosh.stat().st_size > 5_000:
        subprocess.run(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-f", "lavfi", "-i", f"sine=frequency=73.42:duration={duration}",
                "-f", "lavfi", "-i", f"sine=frequency=146.83:duration={duration}",
                "-f", "lavfi", "-i", f"sine=frequency=220.00:duration={duration}",
                "-f", "lavfi", "-i", f"sine=frequency=329.63:duration={duration}",
                "-i", str(whoosh),
                "-filter_complex",
                (
                    "[0:a]volume=0.25,afade=t=in:st=0.0:d=0.35,afade=t=out:st=1.4:d=1.2[a0];"
                    "[1:a]volume=0.18,afade=t=in:st=0.10:d=0.45,afade=t=out:st=1.45:d=1.15[a1];"
                    "[2:a]volume=0.14,afade=t=in:st=0.20:d=0.45,afade=t=out:st=1.5:d=1.1[a2];"
                    "[3:a]volume=0.10,afade=t=in:st=0.30:d=0.45,afade=t=out:st=1.5:d=1.1[a3];"
                    f"[4:a]atrim=0:{duration},volume=0.22,afade=t=out:st={max(0.2, duration - 0.5):.2f}:d=0.5[w0];"
                    "[a0][a1][a2][a3][w0]amix=inputs=5:duration=first:normalize=0,lowpass=f=2400,"
                    "aecho=0.8:0.82:85|160:0.35|0.20,loudnorm=I=-15:TP=-1.8:LRA=11[out]"
                ),
                "-map", "[out]", "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2",
                str(out_wav),
            ],
            check=True,
            timeout=30,
        )
        return out_wav
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", f"sine=frequency=73.42:duration={duration}",
            "-f", "lavfi", "-i", f"sine=frequency=146.83:duration={duration}",
            "-f", "lavfi", "-i", f"sine=frequency=220.00:duration={duration}",
            "-f", "lavfi", "-i", f"sine=frequency=329.63:duration={duration}",
            "-filter_complex",
            (
                "[0:a]volume=0.28,afade=t=in:st=0.0:d=0.35,afade=t=out:st=1.4:d=1.2[a0];"
                "[1:a]volume=0.20,afade=t=in:st=0.10:d=0.45,afade=t=out:st=1.45:d=1.15[a1];"
                "[2:a]volume=0.16,afade=t=in:st=0.20:d=0.45,afade=t=out:st=1.5:d=1.1[a2];"
                "[3:a]volume=0.11,afade=t=in:st=0.30:d=0.45,afade=t=out:st=1.5:d=1.1[a3];"
                "[a0][a1][a2][a3]amix=inputs=4:normalize=0,lowpass=f=1700,"
                "aecho=0.8:0.82:85|160:0.38|0.24,loudnorm=I=-15:TP=-1.8:LRA=11[out]"
            ),
            "-map", "[out]", "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2",
            str(out_wav),
        ],
        check=True,
        timeout=30,
    )
    return out_wav


def _make_space_bg() -> Image.Image:
    """Fundo editorial escuro 100% White-Label baseado no secondary_accent do config.yaml (zero espaço hardcoded)."""
    _, sec = _brand_colors()
    bg = Image.new("RGB", (W, H), (18, 20, 22))
    d = ImageDraw.Draw(bg)
    for y in range(0, H, 6):
        frac = 1.0 - abs((y / H) - 0.5) * 2.0
        r = int(18 + frac * sec[0] * 0.30)
        g = int(20 + frac * sec[1] * 0.30)
        b = int(22 + frac * sec[2] * 0.30)
        d.line([(0, y), (W, y)], fill=(min(255, r), min(255, g), min(255, b)), width=6)
    return bg


def render_act_title_card(
    act_label: str,
    title: str,
    output_mp4: Path,
    work_dir: Path,
    duration: float = 2.6,
    fps: int = 30,
) -> Path:
    """Title Card de Ato cinematográfico em tela cheia (2.6s) + acorde musical Dsus2."""
    chime_wav = work_dir / f"{output_mp4.stem}_chime.wav"
    _build_act_chime(chime_wav, duration=duration)

    base_bg = _make_space_bg().convert("RGBA")
    stars = _make_stars(220, seed=abs(hash(title)) % 9999)
    f_act = _font(28, bold=False)
    f_title = _font(74, bold=True)
    act_txt = "  ".join(list(act_label.upper()))
    title_txt = title.upper()

    total_frames = max(1, int(round(duration * fps)))
    proc = _open_ffmpeg_pipe(output_mp4, fps=fps, audio_path=chime_wav)
    try:
        for i in range(total_frames):
            t = i / fps
            p_in = _ease_out(t / 0.85)
            p_out = max(0.0, 1.0 - (t - (duration - 0.55)) / 0.55) if t > (duration - 0.55) else 1.0
            m = p_in * p_out

            frame = base_bg.copy()
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(ov)
            _draw_stars(d, stars, t, alpha_scale=0.85 * p_out)

            # Linha luminosa central ciano -> champagne gold crescendo do meio
            line_w = int(680 * _ease_out((t - 0.2) / 0.75))
            if line_w > 4:
                lx0 = W // 2 - line_w // 2
                lx1 = W // 2 + line_w // 2
                d.rectangle([lx0, 610, W // 2, 613], fill=_brand_colors()[0] + ( int(235 * m)))
                d.rectangle([W // 2, 610, lx1, 613], fill=_brand_colors()[0] + ( int(235 * m)))

            # Texto ATO I
            ab = d.textbbox((0, 0), act_txt, font=f_act)
            aw = ab[2] - ab[0]
            ay = int(430 + (1.0 - p_in) * 22)
            d.text((W // 2 - aw // 2, ay), act_txt, font=f_act, fill=_brand_colors()[0] + ( int(245 * m)))

            # Título principal
            tb = d.textbbox((0, 0), title_txt, font=f_title)
            tw = tb[2] - tb[0]
            ty = int(492 + (1.0 - p_in) * 16)
            d.text((W // 2 - tw // 2 + 3, ty + 6), title_txt, font=f_title, fill=(0, 0, 0, int(200 * m)))
            d.text((W // 2 - tw // 2, ty), title_txt, font=f_title, fill=(250, 236, 198, int(255 * m)))

            comp = Image.alpha_composite(frame, ov).convert("RGB")
            proc.stdin.write(comp.tobytes())
        proc.stdin.close()
        proc.wait(timeout=120)
    finally:
        if proc.poll() is None:
            proc.kill()
    return output_mp4


def render_living_imax_scene(
    img_path: Path,
    duration: float,
    output_mp4: Path,
    scene_idx: int = 0,
    callout_big: str = "",
    callout_sub: str = "",
    callout_start: float = 0.7,
    fps: int = 30,
) -> Path:
    """
    Arte FLUX/IMAX VIVA v6.0 (Parallax 3D + Poeira Cósmica + Audio-Visual Lock):
    - Câmera 2.5D suave + Parallax diferencial de profundidade (destaque luminoso frontal desloca
      independente do fundo, criando profundidade 3D real dentro da imagem!)
    - Poeira cósmica e estrelas em 3 profundidades
    - Número Gigante Discovery sincronizado no segundo exato (callout_start) em que o narrador fala o dado
    """
    src = Image.open(img_path).convert("RGB")
    bw, bh = int(W * 1.18), int(H * 1.18)
    sc = max(bw / src.width, bh / src.height)
    src = src.resize((int(src.width * sc), int(src.height * sc)), Image.Resampling.LANCZOS)
    l0 = (src.width - bw) // 2
    t0 = (src.height - bh) // 2
    src = src.crop((l0, t0, l0 + bw, t0 + bh))
    src = ImageEnhance.Contrast(src).enhance(1.07)
    src = ImageEnhance.Color(src).enhance(1.08)

    # Mapa suave de destaque frontal (zonas mais brilhantes/sujeito principal para parallax 3D sutil)
    luma = src.convert("L")
    fg_mask = luma.point(lambda v: max(0, min(145, int((v - 115) * 1.35)))).filter(ImageFilter.GaussianBlur(radius=14))
    fg_rgba = src.convert("RGBA")
    fg_rgba.putalpha(fg_mask)

    stars = _make_stars(135, seed=100 + scene_idx * 19)
    f_big = _font(118, bold=True)
    f_sub = _font(32, bold=False)
    total_frames = max(1, int(round(duration * fps)))
    mode = scene_idx % 3
    c_t0 = max(0.35, min(callout_start, max(0.4, duration - 2.2)))
    c_t1 = min(duration - 0.45, c_t0 + 3.8)

    proc = _open_ffmpeg_pipe(output_mp4, fps=fps, audio_path=None)
    try:
        for i in range(total_frames):
            t = i / fps
            frac = i / max(1, total_frames - 1)

            # Plano de fundo (câmera suave)
            if mode == 0:
                zoom = 1.02 + 0.11 * frac
                cx, cy = bw * 0.5, bh * 0.5
                fg_dx, fg_dy = int(-26 * (frac - 0.5)), int(-12 * (frac - 0.5))
            elif mode == 1:
                zoom = 1.13 - 0.10 * frac
                cx, cy = bw * (0.48 + 0.04 * frac), bh * 0.5
                fg_dx, fg_dy = int(28 * (frac - 0.5)), int(10 * (frac - 0.5))
            else:
                zoom = 1.08
                cx, cy = bw * (0.46 + 0.08 * frac), bh * (0.52 - 0.04 * frac)
                fg_dx, fg_dy = int(32 * (frac - 0.5)), int(-14 * (frac - 0.5))

            cw, ch = int(W / zoom), int(H / zoom)
            x1 = max(0, min(bw - cw, int(cx - cw / 2)))
            y1 = max(0, min(bh - ch, int(cy - ch / 2)))
            frame = src.crop((x1, y1, x1 + cw, y1 + ch)).resize((W, H), Image.Resampling.BILINEAR).convert("RGBA")

            # Camada frontal com deslocamento parallax 3D sutil (profundidade real!)
            fx1 = max(0, min(bw - cw, x1 + fg_dx))
            fy1 = max(0, min(bh - ch, y1 + fg_dy))
            fg_crop = fg_rgba.crop((fx1, fy1, fx1 + cw, fy1 + ch)).resize((W, H), Image.Resampling.BILINEAR)
            frame = Image.alpha_composite(frame, fg_crop)

            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(ov)
            _draw_stars(d, stars, t, alpha_scale=0.65)

            # Número Gigante Discovery sincronizado no segundo exato (Audio-Visual Lock!)
            if callout_big and c_t0 <= t <= c_t1:
                c_in = _ease_out((t - c_t0) / 0.45)
                c_out = max(0.0, 1.0 - (t - (c_t1 - 0.45)) / 0.45) if t > (c_t1 - 0.45) else 1.0
                cm = c_in * c_out
                d.rectangle([0, 385, W, 685], fill=(4, 8, 20, int(162 * cm)))
                lw = int(520 * c_in)
                d.rectangle([W // 2 - lw // 2, 415, W // 2 + lw // 2, 419], fill=_brand_colors()[0] + ( int(235 * cm)))

                bb = d.textbbox((0, 0), callout_big.upper(), font=f_big)
                bw_t = bb[2] - bb[0]
                by = int(442 + (1.0 - c_in) * 24)
                d.text((W // 2 - bw_t // 2 + 4, by + 6), callout_big.upper(), font=f_big, fill=(0, 0, 0, int(225 * cm)))
                d.text((W // 2 - bw_t // 2, by), callout_big.upper(), font=f_big, fill=_brand_colors()[0] + ( int(255 * cm)))

                if callout_sub:
                    sb = d.textbbox((0, 0), callout_sub.upper(), font=f_sub)
                    sw_t = sb[2] - sb[0]
                    d.text((W // 2 - sw_t // 2, by + 138), callout_sub.upper(), font=f_sub, fill=(226, 232, 240, int(235 * cm)))

            comp = Image.alpha_composite(frame, ov).convert("RGB")
            proc.stdin.write(comp.tobytes())
        proc.stdin.close()
        proc.wait(timeout=180)
    finally:
        if proc.poll() is None:
            proc.kill()
    return output_mp4


def render_timeline_motion(
    duration: float,
    output_mp4: Path,
    title: str = "LINHA DO TEMPO CÓSMICA",
    highlight_label: str = "400 MILHÕES DE ANOS",
    highlight_sub: str = "DESCOBERTA JAMES WEBB",
    fps: int = 30,
) -> Path:
    """Infográfico Animado: Linha do Tempo Cósmica (Big Bang -> Descoberta JWST -> Hoje)."""
    base_bg = _make_space_bg().convert("RGBA")
    stars = _make_stars(180, seed=301)
    f_hdr = _font(36, bold=True)
    f_lbl = _font(28, bold=True)
    f_sub = _font(22, bold=False)

    marks = [
        (0.0, "BIG BANG", "0 ANOS", False),
        (0.26, highlight_sub.upper(), highlight_label.upper(), True),
        (0.64, "PRIMEIRAS GALÁXIAS MODERNAS", "4 BILHÕES DE ANOS", False),
        (1.0, "UNIVERSO ATUAL", "13,8 BILHÕES DE ANOS", False),
    ]
    x0, x1, y = 190, 1730, 560
    total_frames = max(1, int(round(duration * fps)))
    proc = _open_ffmpeg_pipe(output_mp4, fps=fps)
    try:
        for i in range(total_frames):
            t = i / fps
            p = _ease_out(t / min(duration * 0.72, 4.8))
            frame = base_bg.copy()
            glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            gd = ImageDraw.Draw(glow)
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(ov)
            _draw_stars(d, stars, t, 0.75)

            # Cabeçalho minimalista
            d.rectangle([90, 82, 98, 128], fill=_brand_colors()[0] + ( 235))
            d.text((118, 86), title.upper(), font=f_hdr, fill=(255, 255, 255, 240))

            # Linha base e linha luminosa animada (com glow holográfico)
            d.line([(x0, y), (x1, y)], fill=(255, 255, 255, 45), width=4)
            cx = int(x0 + (x1 - x0) * p)
            gd.line([(x0, y), (cx, y)], fill=_brand_colors()[0] + ( 210), width=14)
            d.line([(x0, y), (cx, y)], fill=_brand_colors()[0] + ( 245), width=6)

            for frac, top_t, bot_t, accent in marks:
                mx = int(x0 + (x1 - x0) * frac)
                vis = max(0.0, min(1.0, (p - frac + 0.14) / 0.14))
                if vis <= 0:
                    continue
                a = int(255 * vis)
                if accent:
                    pulse = int(32 + 12 * math.sin(t * 5.5))
                    gd.ellipse([mx - pulse, y - pulse, mx + pulse, y + pulse], fill=_brand_colors()[0] + ( int(190 * vis)))
                    d.ellipse([mx - 14, y - 14, mx + 14, y + 14], fill=_brand_colors()[0] + ( a))
                else:
                    gd.ellipse([mx - 18, y - 18, mx + 18, y + 18], fill=_brand_colors()[0] + ( int(140 * vis)))
                    d.ellipse([mx - 10, y - 10, mx + 10, y + 10], fill=_brand_colors()[0] + ( a))

                tb = d.textbbox((0, 0), top_t, font=f_lbl)
                bb = d.textbbox((0, 0), bot_t, font=f_sub)
                col_t = _brand_colors()[0] + ( a) if accent else (240, 245, 255, a)
                d.text((mx - (tb[2] - tb[0]) // 2, y - 70), top_t, font=f_lbl, fill=col_t)
                d.text((mx - (bb[2] - bb[0]) // 2, y + 40), bot_t, font=f_sub, fill=(190, 205, 225, int(215 * vis)))

            proc.stdin.write(_composite_with_glow(frame, glow, ov, radius=14).convert("RGB").tobytes())
        proc.stdin.close()
        proc.wait(timeout=180)
    finally:
        if proc.poll() is None:
            proc.kill()
    return output_mp4


def render_scale_motion(
    duration: float,
    output_mp4: Path,
    title: str = "COMPARAÇÃO DE ESCALA GRAVITACIONAL",
    left_label: str = "SOL (1×)",
    right_label: str = "ESTRELA BURACO NEGRO",
    target_num: int = 10_000_000,
    unit_suffix: str = " MASSAS SOLARES",
    fps: int = 30,
) -> Path:
    """Infográfico Animado: Comparação de Escala com contador numérico subindo ao vivo."""
    base_bg = _make_space_bg().convert("RGBA")
    stars = _make_stars(160, seed=404)
    f_hdr = _font(36, bold=True)
    f_num = _font(72, bold=True)
    f_lbl = _font(26, bold=False)

    total_frames = max(1, int(round(duration * fps)))
    proc = _open_ffmpeg_pipe(output_mp4, fps=fps)
    try:
        for i in range(total_frames):
            t = i / fps
            p = _ease_out(t / min(duration * 0.72, 4.8))
            frame = base_bg.copy()
            glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            gd = ImageDraw.Draw(glow)
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(ov)
            _draw_stars(d, stars, t, 0.7)

            d.rectangle([90, 72, 98, 118], fill=_brand_colors()[0] + ( 235))
            d.text((118, 76), title.upper(), font=f_hdr, fill=(255, 255, 255, 240))

            # Painel de contador limpo no canto superior esquerdo (ZERO sobreposição com estrela ou player!)
            cur_val = int(target_num * (p ** 1.4))
            num_main = f"{cur_val:,}".replace(",", ".")
            d.rectangle([90, 175, 650, 320], fill=(8, 16, 36, 170), outline=_brand_colors()[0] + ( 95), width=2)
            d.rectangle([90, 175, 96, 320], fill=_brand_colors()[0] + ( 245))
            d.text((120, 192), num_main, font=f_num, fill=_brand_colors()[0] + ( 255))
            d.text((122, 274), unit_suffix.strip().upper(), font=f_lbl, fill=(186, 230, 253, 235))

            # Grade concêntrica sutil (posicionada com folga acima da zona segura 130px do player!)
            cx, cy = 1220, 510
            for rr in (120, 225, 330):
                d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=_brand_colors()[0] + ( 38), width=2)

            # Estrela Buraco Negro expandindo com brilho holográfico real
            r_big = int(85 + 205 * p)
            gd.ellipse([cx - r_big, cy - r_big, cx + r_big, cy + r_big], fill=(220, 70, 35, 110), outline=_brand_colors()[0] + ( 245), width=12)
            d.ellipse([cx - r_big, cy - r_big, cx + r_big, cy + r_big], fill=(175, 45, 28, 115), outline=_brand_colors()[0] + ( 245), width=4)
            r_core = int(26 + 44 * p)
            gd.ellipse([cx - r_core - 6, cy - r_core - 6, cx + r_core + 6, cy + r_core + 6], outline=_brand_colors()[0] + ( 220), width=10)
            d.ellipse([cx - r_core, cy - r_core, cx + r_core, cy + r_core], fill=(2, 4, 10, 255), outline=_brand_colors()[0] + ( 250), width=3)

            # Sol minúsculo à esquerda para contraste absurdo de escala
            sx, sy = 450, cy
            gd.ellipse([sx - 24, sy - 24, sx + 24, sy + 24], fill=_brand_colors()[0] + ( 180))
            d.ellipse([sx - 7, sy - 7, sx + 7, sy + 7], fill=(255, 245, 200, 255))
            d.line([(sx + 28, sy), (cx - r_big - 18, sy)], fill=(255, 255, 255, 100), width=2)

            d.text((sx - 55, sy + 34), left_label, font=f_lbl, fill=(210, 225, 240, 235))
            rb = d.textbbox((0, 0), right_label, font=f_lbl)
            # Rótulo da estrela em y <= 835 (145px acima do player do YouTube!)
            d.text((cx - (rb[2] - rb[0]) // 2, cy + r_big + 24), right_label, font=f_lbl, fill=_brand_colors()[0] + ( 245))

            proc.stdin.write(_composite_with_glow(frame, glow, ov, radius=14).convert("RGB").tobytes())
        proc.stdin.close()
        proc.wait(timeout=180)
    finally:
        if proc.poll() is None:
            proc.kill()
    return output_mp4


def render_blackhole_motion(
    duration: float,
    output_mp4: Path,
    title: str = "HORIZONTE DE EVENTOS E DISCO DE ACREÇÃO",
    fps: int = 30,
) -> Path:
    """Simulação procedural animada de Buraco Negro com partículas orbitando em tempo real."""
    base_bg = _make_space_bg().convert("RGBA")
    stars = _make_stars(200, seed=707)
    f_hdr = _font(34, bold=True)
    rng = np.random.default_rng(99)
    orbiters = [
        (float(rng.uniform(0, 6.28)), float(rng.uniform(210, 520)), float(rng.uniform(0.9, 2.4)), bool(rng.random() < 0.35))
        for _ in range(130)
    ]

    total_frames = max(1, int(round(duration * fps)))
    proc = _open_ffmpeg_pipe(output_mp4, fps=fps)
    try:
        for i in range(total_frames):
            t = i / fps
            cx, cy = W // 2, H // 2
            frame = base_bg.copy()
            glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            gd = ImageDraw.Draw(glow)
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(ov)
            _draw_stars(d, stars, t, 0.72)

            # Jatos polares relativísticos com brilho difuso
            gd.polygon([(cx - 12, cy), (cx - 58, 30), (cx + 58, 30), (cx + 12, cy)], fill=_brand_colors()[0] + ( 120))
            gd.polygon([(cx - 12, cy), (cx - 58, H - 30), (cx + 58, H - 30), (cx + 12, cy)], fill=_brand_colors()[0] + ( 120))
            d.polygon([(cx - 8, cy), (cx - 34, 45), (cx + 34, 45), (cx + 8, cy)], fill=(140, 220, 255, 48))
            d.polygon([(cx - 8, cy), (cx - 34, H - 45), (cx + 34, H - 45), (cx + 8, cy)], fill=(140, 220, 255, 48))

            # Anéis de lente gravitacional (traseiros/halo ao redor do horizonte)
            for k in range(4):
                rr = 178 + k * 14
                gd.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=(245, 180, 90, 185 - k * 35), width=12)
                d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=(255, 210, 130, 170 - k * 35), width=4)

            # 1. METADE TRASEIRA do disco de acreção (180° -> 360°, passa ATRÁS do buraco negro)
            for ring in range(6):
                rx = 260 + ring * 46
                ry = int(rx * 0.24)
                gd.arc([cx - rx, cy - ry, cx + rx, cy + ry], start=180, end=360, fill=(245, 145, 65, 165 - ring * 20), width=10)
                d.arc([cx - rx, cy - ry, cx + rx, cy + ry], start=180, end=360, fill=(255, 185, 95, 150 - ring * 18), width=3)

            # Partículas da metade traseira (sin(ang) < 0)
            for a0, rx, spd, bright in orbiters:
                ang = a0 + t * spd
                if math.sin(ang) < 0:
                    px = cx + math.cos(ang) * rx
                    py = cy + math.sin(ang) * (rx * 0.24)
                    r = 3 if bright else 2
                    col = (255, 245, 210, 220) if bright else (245, 165, 80, 170)
                    d.ellipse([px - r, py - r, px + r, py + r], fill=col)

            # 2. HORIZONTE DE EVENTOS (esfera negra absoluta no centro) + anel de fótons
            gd.ellipse([cx - 172, cy - 172, cx + 172, cy + 172], outline=(255, 245, 210, 230), width=10)
            d.ellipse([cx - 168, cy - 168, cx + 168, cy + 168], fill=(2, 3, 8, 255), outline=(255, 248, 225, 250), width=3)

            # 3. METADE FRONTAL do disco de acreção (0° -> 180°, passa NA FRENTE do buraco negro — efeito 3D Interstellar!)
            for ring in range(6):
                rx = 260 + ring * 46
                ry = int(rx * 0.24)
                gd.arc([cx - rx, cy - ry, cx + rx, cy + ry], start=0, end=180, fill=(255, 175, 85, 220 - ring * 24), width=12)
                d.arc([cx - rx, cy - ry, cx + rx, cy + ry], start=0, end=180, fill=(255, 225, 150, 215 - ring * 22), width=4)

            # Partículas da metade frontal (sin(ang) >= 0) passando na frente da esfera negra!
            for a0, rx, spd, bright in orbiters:
                ang = a0 + t * spd
                if math.sin(ang) >= 0:
                    px = cx + math.cos(ang) * rx
                    py = cy + math.sin(ang) * (rx * 0.24)
                    r = 3 if bright else 2
                    col = (255, 248, 220, 250) if bright else (255, 185, 100, 215)
                    if bright:
                        gd.ellipse([px - 6, py - 6, px + 6, py + 6], fill=(255, 230, 170, 210))
                    d.ellipse([px - r, py - r, px + r, py + r], fill=col)

            d.rectangle([90, 82, 98, 126], fill=_brand_colors()[0] + ( 235))
            d.text((118, 86), title.upper(), font=f_hdr, fill=(255, 255, 255, 240))

            proc.stdin.write(_composite_with_glow(frame, glow, ov, radius=14).convert("RGB").tobytes())
        proc.stdin.close()
        proc.wait(timeout=180)
    finally:
        if proc.poll() is None:
            proc.kill()
    return output_mp4


def render_spacetime_motion(
    duration: float,
    output_mp4: Path,
    title: str = "CURVATURA DO ESPAÇO-TEMPO",
    fps: int = 30,
) -> Path:
    """
    Animação Científica 3D estilo 3Blue1Brown / Discovery:
    Malha gravitacional 3D em perspectiva afundando em tempo real sob uma massa colossal,
    com brilho holográfico ciano-dourado e corpo orbitando a curvatura.
    """
    base_bg = _make_space_bg().convert("RGBA")
    stars = _make_stars(180, seed=808)
    f_hdr = _font(34, bold=True)

    grid_n = 19
    coords = np.linspace(-1.0, 1.0, grid_n)

    def project(x: float, y: float, z: float, yaw: float):
        # Rotação suave no eixo Y (câmera orbitando a malha 3D)
        rx = x * math.cos(yaw) - z * math.sin(yaw)
        rz = x * math.sin(yaw) + z * math.cos(yaw)
        # Inclinação de câmera (pitch ~32°)
        pitch = 0.56
        ry = y * math.cos(pitch) - rz * math.sin(pitch)
        rz2 = y * math.sin(pitch) + rz * math.cos(pitch) + 2.75
        fov = 1350.0
        sx = W * 0.5 + (rx / rz2) * fov
        sy = H * 0.44 + (ry / rz2) * fov
        return sx, sy

    total_frames = max(1, int(round(duration * fps)))
    proc = _open_ffmpeg_pipe(output_mp4, fps=fps)
    try:
        for i in range(total_frames):
            t = i / fps
            depth = 0.15 + 0.78 * _ease_out(t / min(duration * 0.6, 3.8))
            yaw = 0.25 + t * 0.16

            frame = base_bg.copy()
            glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            gd = ImageDraw.Draw(glow)
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(ov)
            _draw_stars(d, stars, t, 0.7)

            # Desenha linhas X e Z da malha 3D curvada pela gravidade
            for axis in (0, 1):
                for a in coords:
                    pts = []
                    for b in coords:
                        gx, gz = (a, b) if axis == 0 else (b, a)
                        r2 = gx * gx + gz * gz
                        # Poço gravitacional Lorentziano suave
                        gy = depth / (0.14 + r2 * 2.4)
                        pts.append(project(gx * 1.15, gy, gz * 1.15, yaw))
                    # Intensidade maior perto do centro gravitacional
                    near = max(0.0, 1.0 - abs(a))
                    col_g = _brand_colors()[0] + ( int(90 + 110 * near))
                    col_s = (130, 220, 255, int(110 + 115 * near))
                    gd.line(pts, fill=col_g, width=5)
                    d.line(pts, fill=col_s, width=2)

            # Massa central brilhante flutuando sobre o poço gravitacional
            mx, my = project(0.0, depth * 0.42, 0.0, yaw)
            gd.ellipse([mx - 58, my - 58, mx + 58, my + 58], fill=(245, 195, 100, 210))
            d.ellipse([mx - 34, my - 34, mx + 34, my + 34], fill=(4, 6, 14, 255), outline=_brand_colors()[0] + ( 250), width=4)

            # Planeta/estrela orbitando a curvatura
            o_ang = t * 1.8
            ox, oz = math.cos(o_ang) * 0.62, math.sin(o_ang) * 0.62
            oy = depth / (0.14 + (ox * ox + oz * oz) * 2.4) - 0.05
            px, py = project(ox * 1.15, oy, oz * 1.15, yaw)
            gd.ellipse([px - 18, py - 18, px + 18, py + 18], fill=_brand_colors()[0] + ( 220))
            d.ellipse([px - 8, py - 8, px + 8, py + 8], fill=(255, 248, 220, 255))

            d.rectangle([90, 72, 98, 118], fill=_brand_colors()[0] + ( 235))
            d.text((118, 76), title.upper(), font=f_hdr, fill=(255, 255, 255, 240))

            proc.stdin.write(_composite_with_glow(frame, glow, ov, radius=12).convert("RGB").tobytes())
        proc.stdin.close()
        proc.wait(timeout=180)
    finally:
        if proc.poll() is None:
            proc.kill()
    return output_mp4


def render_radar_motion(
    duration: float,
    output_mp4: Path,
    title: str = "VARREDURA DE RADAR CÓSMICO",
    fps: int = 30,
) -> Path:
    """
    Insert inspirado no estilo 'Radar Sweep Documentary' (lemo-opuscar):
    Feixe de radar girando 360° no espaço profundo, revelando alvos e anomalias com glow holográfico.
    """
    base_bg = _make_space_bg().convert("RGBA")
    stars = _make_stars(160, seed=909)
    f_hdr = _font(34, bold=True)
    f_tag = _font(22, bold=True)
    cx, cy = W // 2, 550
    targets = [
        (0.6, 210, "ANOMALIA JWST-01"),
        (2.1, 310, "FONTE INFRAVERMELHA"),
        (3.8, 250, "SINAL PRIMORDIAL"),
        (5.2, 340, "MASSA SUPERDENSIDADE"),
    ]
    total_frames = max(1, int(round(duration * fps)))
    proc = _open_ffmpeg_pipe(output_mp4, fps=fps)
    try:
        for i in range(total_frames):
            t = i / fps
            sweep = (t * 1.35) % (2 * math.pi)
            frame = base_bg.copy()
            glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            gd = ImageDraw.Draw(glow)
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(ov)
            _draw_stars(d, stars, t, 0.6)

            # Anéis concêntricos e eixos do radar
            for rr in (120, 230, 340, 430):
                d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=_brand_colors()[0] + ( 65), width=2)
            d.line([(cx - 450, cy), (cx + 450, cy)], fill=_brand_colors()[0] + ( 45), width=1)
            d.line([(cx, cy - 440), (cx, cy + 440)], fill=_brand_colors()[0] + ( 45), width=1)

            # Feixe luminoso giratório (setor de varredura)
            deg_end = math.degrees(sweep)
            deg_start = deg_end - 38
            gd.pieslice([cx - 430, cy - 430, cx + 430, cy + 430], start=deg_start, end=deg_end, fill=_brand_colors()[0] + ( 85))
            ex = cx + math.cos(sweep) * 430
            ey = cy + math.sin(sweep) * 430
            gd.line([(cx, cy), (ex, ey)], fill=(125, 211, 252, 230), width=8)
            d.line([(cx, cy), (ex, ey)], fill=(224, 242, 254, 250), width=3)

            # Alvos que acendem conforme o feixe passa
            for ang_t, rad_t, lbl in targets:
                diff = (sweep - ang_t) % (2 * math.pi)
                fade = max(0.18, 1.0 - diff / (2 * math.pi))
                tx = cx + math.cos(ang_t) * rad_t
                ty = cy + math.sin(ang_t) * rad_t
                a = int(255 * fade)
                gd.ellipse([tx - 18, ty - 18, tx + 18, ty + 18], fill=_brand_colors()[0] + ( int(200 * fade)))
                d.ellipse([tx - 7, ty - 7, tx + 7, ty + 7], fill=_brand_colors()[0] + ( a))
                d.ellipse([tx - 16, ty - 16, tx + 16, ty + 16], outline=_brand_colors()[0] + ( int(180 * fade)), width=2)
                d.text((tx + 22, ty - 12), lbl, font=f_tag, fill=(245, 236, 200, a))

            d.rectangle([90, 72, 98, 118], fill=_brand_colors()[0] + ( 235))
            d.text((118, 76), title.upper(), font=f_hdr, fill=(255, 255, 255, 240))
            proc.stdin.write(_composite_with_glow(frame, glow, ov, radius=12).convert("RGB").tobytes())
        proc.stdin.close()
        proc.wait(timeout=180)
    finally:
        if proc.poll() is None:
            proc.kill()
    return output_mp4


def render_thermal_motion(
    duration: float,
    output_mp4: Path,
    title: str = "ESPECTRO TÉRMICO INFRAVERMELHO (JWST)",
    fps: int = 30,
) -> Path:
    """
    Insert inspirado no estilo 'Thermal Camera' (lemo-opuscar):
    Ondas de luz esticando do ultravioleta ao infravermelho profundo + assinatura térmica animada.
    """
    base_bg = _make_space_bg().convert("RGBA")
    stars = _make_stars(140, seed=999)
    f_hdr = _font(34, bold=True)
    f_sub = _font(22, bold=True)
    total_frames = max(1, int(round(duration * fps)))
    proc = _open_ffmpeg_pipe(output_mp4, fps=fps)
    try:
        for i in range(total_frames):
            t = i / fps
            p = _ease_out(t / min(duration * 0.72, 4.5))
            frame = base_bg.copy()
            glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            gd = ImageDraw.Draw(glow)
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(ov)
            _draw_stars(d, stars, t, 0.55)

            # Grade de espectrômetro (zona segura acima de y=880)
            for gx in range(180, 1741, 195):
                d.line([(gx, 250), (gx, 820)], fill=(120, 80, 180, 38), width=1)
            for gy in range(250, 821, 114):
                d.line([(180, gy), (1740, gy)], fill=(120, 80, 180, 38), width=1)

            # Onda eletromagnética esticando (Redshift cósmico térmico: ciano -> roxo -> laranja -> vermelho)
            x_end = int(190 + 1540 * p)
            prev = None
            for x in range(190, x_end, 8):
                f = (x - 190) / 1540.0
                freq = 0.058 * (1.0 - f * 0.72)
                amp = 85 + 75 * math.sin(f * math.pi)
                y = 535 + math.sin(x * freq - t * 4.5) * amp
                if f < 0.35:
                    col = _brand_colors()[0] + ( 245)
                elif f < 0.68:
                    col = (245, 180, 90, 245)
                else:
                    col = (239, 68, 68, 245)
                if prev is not None:
                    gd.line([prev, (x, y)], fill=col, width=12)
                    d.line([prev, (x, y)], fill=col, width=4)
                prev = (x, y)

            d.text((190, 208), "LUZ EMITIDA (ULTRAVIOLETA / VISÍVEL)", font=f_sub, fill=(125, 211, 252, 235))
            rt = "ESTIRADA PARA O INFRAVERMELHO (JWST)"
            rb = d.textbbox((0, 0), rt, font=f_sub)
            d.text((1730 - (rb[2] - rb[0]), 208), rt, font=f_sub, fill=(248, 113, 113, 240))

            d.rectangle([90, 72, 98, 118], fill=_brand_colors()[0] + ( 235))
            d.text((118, 76), title.upper(), font=f_hdr, fill=(255, 255, 255, 240))
            proc.stdin.write(_composite_with_glow(frame, glow, ov, radius=12).convert("RGB").tobytes())
        proc.stdin.close()
        proc.wait(timeout=180)
    finally:
        if proc.poll() is None:
            proc.kill()
    return output_mp4
