"""
Motor Híbrido v8.0 Universal — Diretor Visual Dinâmico (Agnóstico de Nicho)
Regra 70 / 20 / 10:
  - 70% B-Roll Cinematográfico (FLUX + Stock + Cache cross-language)
  - 20% Camadas Editoriais Nativas (Pillow + FFmpeg GPU h264_qsv):
        * polaroid_archive  (foto com fitas adesivas + etiqueta máquina de escrever)
        * quad_grid         (grid 2x2 com 4 fatos/provas reais da cena)
        * split_comparison  (comparação lado a lado com badge VS e métricas)
        * dynamic_timeline  (linha do tempo 100% dinâmica para o tema do episódio)
        * telemetry_card    (ficha técnica / painel de dados sobre fundo)
        * editorial_quote   (citação / frase de impacto cinematográfica)
  - 10% Quadros Documentais (até 3 por episódio):
        * skia_doc          (documento/jornal com marca-texto amarelo + carimbo + contador)

100% configurável por canal via `config.yaml` (`primary_accent`, `secondary_accent`).
Renderiza quadros-chave em alta resolução (~1s) e anima via FFmpeg com Intel QuickSync (h264_qsv)
e fallback automático para CPU (libx264).
"""
from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

W, H = 1920, 1080
CREAM = (244, 240, 232)
DARK_BG = (8, 12, 20)
WHITE = (246, 248, 252)
MUTED = (168, 180, 198)
HIGHLIGHT_YELLOW = (250, 214, 72)
STAMP_RED = (210, 48, 48)

SUPPORTED_LAYERS = {
    "polaroid_archive",
    "quad_grid",
    "split_comparison",
    "dynamic_timeline",
    "telemetry_card",
    "editorial_quote",
    "skia_doc",
}


def hex_to_rgb(hex_color: str, default: Tuple[int, int, int]) -> Tuple[int, int, int]:
    try:
        h = hex_color.strip().lstrip("#")
        if len(h) == 6:
            return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
    except Exception:
        pass
    return default


def load_font(size: int, bold: bool = False, mono: bool = False, serif: bool = False) -> ImageFont.FreeTypeFont:
    if mono:
        candidates = [r"C:\Windows\Fonts\consolab.ttf", r"C:\Windows\Fonts\consola.ttf", r"C:\Windows\Fonts\cour.ttf"]
    elif serif:
        candidates = [r"C:\Windows\Fonts\georgiab.ttf", r"C:\Windows\Fonts\georgia.ttf", r"C:\Windows\Fonts\timesbd.ttf"]
    elif bold:
        candidates = [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\calibrib.ttf"]
    else:
        candidates = [r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\calibri.ttf"]
    for p in candidates:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def fit_cover(img: Image.Image, tw: int, th: int) -> Image.Image:
    iw, ih = img.size
    scale = max(tw / max(iw, 1), th / max(ih, 1))
    nw, nh = max(1, int(iw * scale)), max(1, int(ih * scale))
    resized = img.resize((nw, nh), Image.Resampling.LANCZOS)
    x0, y0 = (nw - tw) // 2, (nh - th) // 2
    return resized.crop((x0, y0, x0 + tw, y0 + th))


def _make_backdrop(bg_path: Optional[Path], blur: int = 22, dim: float = 0.28) -> Image.Image:
    if bg_path and bg_path.exists():
        try:
            im = fit_cover(Image.open(bg_path).convert("RGB"), W, H).filter(ImageFilter.GaussianBlur(blur))
            arr = (np.asarray(im, dtype=np.float32) * dim).astype(np.uint8)
            return Image.fromarray(arr, "RGB").convert("RGBA")
        except Exception:
            pass
    return Image.new("RGBA", (W, H), DARK_BG + (255,))


def _fit_font(draw: ImageDraw.ImageDraw, text: str, max_w: int, start_size: int, min_size: int = 18,
              bold: bool = False, mono: bool = False, serif: bool = False) -> ImageFont.FreeTypeFont:
    """Garante respiro tipográfico (padding mínimo) reduzindo a fonte automaticamente se o texto for longo."""
    size = start_size
    while size > min_size:
        f = load_font(size, bold=bold, mono=mono, serif=serif)
        if draw.textbbox((0, 0), text or "", font=f)[2] <= max_w:
            return f
        size -= 2
    return load_font(min_size, bold=bold, mono=mono, serif=serif)


def _wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_w: int, max_lines: int = 4) -> List[str]:
    words = (text or "").split()
    lines, cur = [], ""
    for w in words:
        test = f"{cur} {w}".strip()
        if draw.textbbox((0, 0), test, font=font)[2] <= max_w:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines[:max_lines]


# ---------------------------------------------------------------------------
# 1. POLAROID ARCHIVE
# ---------------------------------------------------------------------------
def _draw_polaroid_archive(data: Dict[str, Any], bg_path: Optional[Path], primary: Tuple[int, int, int], secondary: Tuple[int, int, int]) -> Image.Image:
    frame = _make_backdrop(bg_path, blur=24, dim=0.25)
    cw, ch = 720, 780
    card = Image.new("RGBA", (cw + 100, ch + 100), (0, 0, 0, 0))
    ox, oy = 50, 50

    shadow = Image.new("RGBA", card.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((ox + 16, oy + 22, ox + cw + 16, oy + ch + 22), radius=8, fill=(0, 0, 0, 175))
    card = Image.alpha_composite(card, shadow.filter(ImageFilter.GaussianBlur(20)))

    d = ImageDraw.Draw(card)
    d.rounded_rectangle((ox, oy, ox + cw, oy + ch), radius=6, fill=CREAM + (255,), outline=(210, 205, 195, 255), width=2)

    pw, ph = cw - 68, ch - 200
    if bg_path and bg_path.exists():
        pic = fit_cover(Image.open(bg_path).convert("RGB"), pw, ph).convert("RGBA")
    else:
        pic = Image.new("RGBA", (pw, ph), (28, 36, 52, 255))
    card.paste(pic, (ox + 34, oy + 34))

    f_cap = load_font(28, mono=True)
    f_sub = load_font(19, mono=True)
    d.text((ox + 38, oy + ch - 134), str(data.get("label", "ARCHIVE RECORD"))[:34], font=f_cap, fill=(28, 32, 40, 255))
    d.text((ox + 38, oy + ch - 86), str(data.get("sublabel", "DOCUMENTARY FILE"))[:44], font=f_sub, fill=(100, 108, 120, 255))

    for (tx, ty, ang) in [(ox + 50, oy - 10, -22), (ox + cw - 140, oy - 10, 20)]:
        tape = Image.new("RGBA", (140, 40), (245, 238, 210, 140))
        card.alpha_composite(tape.rotate(ang, expand=True, resample=Image.Resampling.BICUBIC), (tx, ty))

    card_rot = card.rotate(-4.0, expand=True, resample=Image.Resampling.BICUBIC)
    frame.alpha_composite(card_rot, (95, (H - card_rot.height) // 2))

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    tx = 1000
    od.rectangle((tx, 290, tx + 90, 296), fill=secondary + (255,))
    od.text((tx, 314), str(data.get("kicker", "ARQUIVO HISTÓRICO")).upper()[:42], font=load_font(24, bold=True), fill=secondary + (255,))
    f_title = load_font(60, bold=True)
    y = 365
    for idx, ln in enumerate(_wrap_text(od, str(data.get("headline", "O PONTO DE VIRADA")), f_title, 820, 3)):
        od.text((tx, y), ln, font=f_title, fill=(primary if idx == 1 else WHITE) + (255,))
        y += 74
    f_body = load_font(30, bold=False)
    y += 24
    for ln in _wrap_text(od, str(data.get("summary", "")), f_body, 800, 4):
        od.text((tx, y), ln, font=f_body, fill=MUTED + (255,))
        y += 44
    return Image.alpha_composite(frame, ov)


# ---------------------------------------------------------------------------
# 2. QUAD GRID (2x2)
# ---------------------------------------------------------------------------
def _draw_quad_grid(data: Dict[str, Any], bg_path: Optional[Path], primary: Tuple[int, int, int], secondary: Tuple[int, int, int]) -> Image.Image:
    frame = _make_backdrop(bg_path, blur=26, dim=0.22)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    d.text((130, 70), str(data.get("headline", "4 PONTOS-CHAVE")).upper()[:60], font=load_font(30, bold=True), fill=primary + (255,))
    d.rectangle((130, 114, 340, 120), fill=secondary + (255,))

    items = data.get("items") or []
    while len(items) < 4:
        items.append({"title": f"Ponto {len(items)+1}", "detail": ""})

    cw, ch = 790, 380
    positions = [(130, 160), (1000, 160), (130, 590), (1000, 590)]
    f_num = load_font(26, bold=True)
    f_tit = load_font(36, bold=True)
    f_det = load_font(26, bold=False)

    for idx, (item, (px, py)) in enumerate(zip(items[:4], positions)):
        d.rounded_rectangle((px, py, px + cw, py + ch), radius=10, fill=(12, 17, 28, 232), outline=primary + (235,), width=3)
        d.rectangle((px, py, px + 10, py + ch), fill=secondary + (255,))
        d.text((px + 34, py + 32), f"{idx+1:02d}", font=f_num, fill=secondary + (255,))
        ty = py + 76
        for ln in _wrap_text(d, str(item.get("title", "")), f_tit, cw - 70, 2):
            d.text((px + 34, ty), ln, font=f_tit, fill=WHITE + (255,))
            ty += 46
        dy = ty + 20
        for ln in _wrap_text(d, str(item.get("detail", "")), f_det, cw - 70, 4):
            d.text((px + 34, dy), ln, font=f_det, fill=MUTED + (255,))
            dy += 36
    return Image.alpha_composite(frame, ov)


# ---------------------------------------------------------------------------
# 3. SPLIT COMPARISON (Lado a Lado)
# ---------------------------------------------------------------------------
def _draw_split_comparison(data: Dict[str, Any], bg_path: Optional[Path], primary: Tuple[int, int, int], secondary: Tuple[int, int, int]) -> Image.Image:
    frame = _make_backdrop(bg_path, blur=18, dim=0.30)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    d.rectangle((0, 0, W // 2, H), fill=(8, 14, 26, 170))
    d.rectangle((W // 2, 0, W, H), fill=(16, 14, 12, 170))
    d.rectangle((W // 2 - 2, 110, W // 2 + 2, H - 110), fill=primary + (245,))
    d.ellipse((W // 2 - 46, H // 2 - 46, W // 2 + 46, H // 2 + 46), fill=(10, 14, 24, 250), outline=primary + (255,), width=3)
    d.text((W // 2 - 24, H // 2 - 20), "VS", font=load_font(36, bold=True), fill=primary + (255,))

    left = data.get("left") or {"tag": "LADO A", "title": "Cenário A", "metric": "", "detail": ""}
    right = data.get("right") or {"tag": "LADO B", "title": "Cenário B", "metric": "", "detail": ""}

    for side, bx, accent in [(left, 100, secondary), (right, W // 2 + 100, primary)]:
        d.text((bx, 250), str(side.get("tag", "")).upper()[:30], font=load_font(26, bold=True), fill=accent + (255,))
        y = 300
        f_t = load_font(64, bold=True)
        for ln in _wrap_text(d, str(side.get("title", "")), f_t, 760, 2):
            d.text((bx, y), ln, font=f_t, fill=WHITE + (255,))
            y += 76
        d.rectangle((bx, y + 18, bx + 480, y + 32), fill=accent + (235,))
        d.text((bx, y + 58), str(side.get("metric", ""))[:36], font=load_font(44, bold=True), fill=accent + (255,))
        dy = y + 132
        f_d = load_font(28, bold=False)
        for ln in _wrap_text(d, str(side.get("detail", "")), f_d, 760, 4):
            d.text((bx, dy), ln, font=f_d, fill=MUTED + (255,))
            dy += 40
    return Image.alpha_composite(frame, ov)


# ---------------------------------------------------------------------------
# 4. DYNAMIC TIMELINE (100% Gerada para o Episódio)
# ---------------------------------------------------------------------------
def _draw_dynamic_timeline(data: Dict[str, Any], bg_path: Optional[Path], primary: Tuple[int, int, int], secondary: Tuple[int, int, int]) -> Image.Image:
    frame = _make_backdrop(bg_path, blur=24, dim=0.22)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    d.text((130, 95), str(data.get("headline", "LINHA DO TEMPO")).upper()[:56], font=load_font(42, bold=True), fill=WHITE + (255,))
    d.rectangle((130, 156, 360, 162), fill=primary + (255,))

    events = data.get("events") or []
    while len(events) < 4:
        events.append({"date": f"FASE {len(events)+1}", "label": ""})

    x0, x1, y = 210, 1710, 560
    d.line([(x0, y), (x1, y)], fill=secondary + (210,), width=6)

    f_date = load_font(34, bold=True)
    f_lbl = load_font(26, bold=False)
    for idx, ev in enumerate(events[:4]):
        px = int(x0 + (x1 - x0) * (idx / 3.0))
        is_hi = bool(ev.get("highlight")) or idx == 2
        col = primary if is_hi else secondary
        r = 22 if is_hi else 16
        d.ellipse((px - r, y - r, px + r, y + r), fill=col + (255,), outline=WHITE + (255,), width=3)
        d.text((px - 110, y - 90), str(ev.get("date", ""))[:18], font=f_date, fill=col + (255,))
        ly = y + 48
        for ln in _wrap_text(d, str(ev.get("label", "")), f_lbl, 320, 3):
            d.text((px - 120, ly), ln, font=f_lbl, fill=WHITE + (255,))
            ly += 36
    return Image.alpha_composite(frame, ov)


# ---------------------------------------------------------------------------
# 5. TELEMETRY CARD (Ficha Técnica / Painel de Dados)
# ---------------------------------------------------------------------------
def _draw_telemetry_card(data: Dict[str, Any], bg_path: Optional[Path], primary: Tuple[int, int, int], secondary: Tuple[int, int, int]) -> Image.Image:
    frame = _make_backdrop(bg_path, blur=8, dim=0.55)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    px, py, pw, ph = 1120, 140, 700, 800
    d.rounded_rectangle((px, py, px + pw, py + ph), radius=14, fill=(8, 12, 22, 228), outline=primary + (235,), width=3)
    d.rectangle((px, py, px + pw, py + 10), fill=secondary + (255,))
    d.text((px + 42, py + 38), str(data.get("kicker", "FICHA TÉCNICA")).upper()[:32], font=load_font(22, bold=True), fill=secondary + (255,))
    d.text((px + 42, py + 74), str(data.get("headline", "DADOS REAIS"))[:26], font=load_font(44, bold=True), fill=WHITE + (255,))

    stats = data.get("stats") or []
    sy = py + 170
    for st in stats[:4]:
        d.line([(px + 42, sy - 14), (px + pw - 42, sy - 14)], fill=(255, 255, 255, 40), width=1)
        d.text((px + 42, sy), str(st.get("label", "")).upper()[:34], font=load_font(22, bold=True), fill=MUTED + (255,))
        val_s = str(st.get("value", ""))[:26]
        d.text((px + 44, sy + 32), val_s, font=_fit_font(d, val_s, pw - 96, 46, 22, bold=True), fill=primary + (255,))
        sy += 145
    return Image.alpha_composite(frame, ov)


# ---------------------------------------------------------------------------
# 6. EDITORIAL QUOTE (Citação / Virada de Roteiro)
# ---------------------------------------------------------------------------
def _draw_editorial_quote(data: Dict[str, Any], bg_path: Optional[Path], primary: Tuple[int, int, int], secondary: Tuple[int, int, int]) -> Image.Image:
    frame = _make_backdrop(bg_path, blur=26, dim=0.22)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    d.rectangle((220, 310, 232, 730), fill=primary + (255,))
    f_q = load_font(56, serif=True)
    y = 330
    quote = f'"{str(data.get("quote", "")).strip()}"'
    for ln in _wrap_text(d, quote, f_q, 1400, 4):
        d.text((280, y), ln, font=f_q, fill=WHITE + (255,))
        y += 78
    author = str(data.get("author", "")).strip()
    if author:
        d.text((280, y + 36), f"— {author}", font=load_font(30, bold=True), fill=secondary + (255,))
    return Image.alpha_composite(frame, ov)


# ---------------------------------------------------------------------------
# 7. SKIA_DOC (Documento / Jornal + Marca-Texto + Carimbo + Contador)
# ---------------------------------------------------------------------------
def _draw_skia_doc(data: Dict[str, Any], bg_path: Optional[Path], primary: Tuple[int, int, int], secondary: Tuple[int, int, int]) -> Image.Image:
    frame = _make_backdrop(bg_path, blur=28, dim=0.20)
    pw, ph = 1120, 860
    doc = Image.new("RGBA", (pw + 80, ph + 80), (0, 0, 0, 0))
    ox, oy = 40, 40

    sh = Image.new("RGBA", doc.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((ox + 18, oy + 22, ox + pw + 18, oy + ph + 22), radius=8, fill=(0, 0, 0, 185))
    doc = Image.alpha_composite(doc, sh.filter(ImageFilter.GaussianBlur(20)))

    d = ImageDraw.Draw(doc)
    d.rounded_rectangle((ox, oy, ox + pw, oy + ph), radius=6, fill=CREAM + (255,), outline=(195, 190, 180, 255), width=2)

    # Cabeçalho de relatório/jornal
    d.text((ox + 60, oy + 48), str(data.get("publication", "DOCUMENTO DE ARQUIVO")).upper()[:44], font=load_font(38, serif=True), fill=(25, 25, 28, 255))
    d.text((ox + 60, oy + 98), str(data.get("date_line", "CONFIDENCIAL · REGISTRO OFICIAL")).upper()[:56], font=load_font(20, mono=True), fill=(110, 105, 100, 255))
    d.line([(ox + 60, oy + 136), (ox + pw - 60, oy + 136)], fill=(40, 40, 45, 220), width=3)

    # Linhas de texto simuladas acima/abaixo para realismo editorial
    for r in range(3):
        ry = oy + 175 + r * 36
        d.rectangle((ox + 60, ry, ox + pw - 120 - (r % 2) * 140, ry + 14), fill=(195, 190, 182, 180))

    # Frase-chave destacada com marca-texto amarelo!
    f_body = load_font(36, serif=True)
    highlight_phrase = str(data.get("highlight", data.get("quote", "Dado decisivo confirmado nos arquivos.")))
    hy = oy + 320
    for ln in _wrap_text(d, highlight_phrase, f_body, pw - 140, 4):
        bb = d.textbbox((0, 0), ln, font=f_body)
        lw = bb[2] - bb[0]
        d.rectangle((ox + 54, hy - 4, ox + 70 + lw, hy + 46), fill=HIGHLIGHT_YELLOW + (210,))
        d.text((ox + 62, hy), ln, font=f_body, fill=(22, 22, 26, 255))
        hy += 62

    for r in range(3):
        ry = hy + 30 + r * 36
        if ry < oy + ph - 90:
            d.rectangle((ox + 60, ry, ox + pw - 160 - (r % 2) * 100, ry + 14), fill=(195, 190, 182, 180))

    # Carimbo vermelho opcional (ex.: "FALIDO", "ADIADO", "CONFIRMADO")
    stamp_text = str(data.get("stamp", "")).strip().upper()
    if stamp_text:
        st_img = Image.new("RGBA", (540, 150), (0, 0, 0, 0))
        sd = ImageDraw.Draw(st_img)
        sd.rounded_rectangle((8, 8, 532, 142), radius=10, outline=STAMP_RED + (230,), width=9)
        f_st = load_font(56, bold=True)
        sb = sd.textbbox((0, 0), stamp_text[:14], font=f_st)
        sd.text(((540 - (sb[2] - sb[0])) // 2, 38), stamp_text[:14], font=f_st, fill=STAMP_RED + (235,))
        doc.alpha_composite(st_img.rotate(-12, expand=True, resample=Image.Resampling.BICUBIC), (ox + pw - 520, oy + ph - 250))

    doc_rot = doc.rotate(-1.5, expand=True, resample=Image.Resampling.BICUBIC)
    frame.alpha_composite(doc_rot, (110, (H - doc_rot.height) // 2))

    # Contador numérico à direita (se fornecido)
    counter_val = str(data.get("counter_value", "")).strip()
    if counter_val:
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        cx = 1340
        od.rounded_rectangle((cx, 330, cx + 490, 660), radius=12, fill=(10, 15, 26, 235), outline=primary + (240,), width=3)
        od.text((cx + 36, 380), str(data.get("counter_label", "MARCO")).upper()[:22], font=load_font(24, bold=True), fill=secondary + (255,))
        cv = counter_val[:18]
        od.text((cx + 40, 435), cv, font=_fit_font(od, cv, 490 - 84, 74, 30, bold=True), fill=primary + (255,))
        od.text((cx + 36, 550), str(data.get("counter_sub", ""))[:28], font=load_font(24, bold=False), fill=MUTED + (255,))
        frame = Image.alpha_composite(frame, ov)

    return frame


def render_v8_layer(
    layer_spec: Dict[str, Any],
    duration: float,
    output_mp4: Path,
    bg_image_path: Optional[Path] = None,
    primary_hex: str = "#F5D58E",
    secondary_hex: str = "#38BDF8",
    fps: int = 30,
    encoder_args: Optional[List[str]] = None,
) -> Path:
    """
    Renderiza qualquer uma das 7 camadas editoriais v8.0 como clipe MP4 1080p animado
    via FFmpeg (zoompan suave + Intel QuickSync h264_qsv quando disponível).
    """
    kind = str(layer_spec.get("type", "")).strip().lower()
    if kind not in SUPPORTED_LAYERS:
        raise ValueError(f"Camada v8.0 não suportada: '{kind}'")

    primary = hex_to_rgb(primary_hex, (245, 213, 142))
    secondary = hex_to_rgb(secondary_hex, (56, 189, 248))

    builders = {
        "polaroid_archive": _draw_polaroid_archive,
        "quad_grid": _draw_quad_grid,
        "split_comparison": _draw_split_comparison,
        "dynamic_timeline": _draw_dynamic_timeline,
        "telemetry_card": _draw_telemetry_card,
        "editorial_quote": _draw_editorial_quote,
        "skia_doc": _draw_skia_doc,
    }
    img = builders[kind](layer_spec, bg_image_path, primary, secondary).convert("RGB")

    enc = encoder_args or ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20"]
    frames = max(1, int(round(duration * fps)))
    zp = (
        f"zoompan=z='min(zoom+0.00035,1.06)':d={frames}:"
        f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={W}x{H}:fps={fps}"
    )

    output_mp4.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        still = Path(td) / "v8_keyframe.png"
        img.save(still)
        cmd = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(still),
            "-vf", zp, "-an",
            *enc, "-pix_fmt", "yuv420p", "-r", str(fps),
            str(output_mp4),
        ]
        subprocess.run(cmd, check=True, timeout=120)
    return output_mp4
