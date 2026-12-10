"""
Gerador de Thumbnails Cinematográficas v3.0 (1920x1080 Full HD):
- Foto real UHD da NASA / James Webb (aprovada pelo Diretor de Arte IA)
- Vinheta orgânica direcional para leitura imediata em celular e desktop
- Tipografia geométrica limpa (branco puro + champagne gold #F5D58E) com sombra Gaussiana real
- Micro-emblema circular oficial do canal no canto superior direito
- Gera também preview mobile (320x180) para checagem instantânea de legibilidade
"""

import textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

from src.config import BASE_DIR, load_config
from src.media_fetcher import (
    _generate_cosmic_fallback,
    _search_nasa_image,
    _search_wikimedia_image,
    generate_gemini_image,
    generate_pollinations_image,
)


def _load_cinema_font(size: int, heavy: bool = True) -> ImageFont.FreeTypeFont:
    candidates = (
        [
            Path("C:/Windows/Fonts/bahnschrift.ttf"),
            Path("C:/Windows/Fonts/segoeuib.ttf"),
            Path("C:/Windows/Fonts/arialbd.ttf"),
        ]
        if heavy
        else [
            Path("C:/Windows/Fonts/seguisb.ttf"),
            Path("C:/Windows/Fonts/segoeui.ttf"),
            Path("C:/Windows/Fonts/arial.ttf"),
        ]
    )
    for font_path in candidates:
        if font_path.exists():
            return ImageFont.truetype(str(font_path), size=size)
    return ImageFont.load_default()


def _draw_soft_shadow_text(
    base_rgba: Image.Image,
    pos: tuple,
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: tuple,
    blur_radius: int = 20,
    shadow_alpha: int = 230,
) -> Image.Image:
    shadow = Image.new("RGBA", base_rgba.size, (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(shadow)
    x, y = pos
    sdraw.text((x, y + 7), text, font=font, fill=(0, 0, 0, shadow_alpha))
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=blur_radius))
    out = Image.alpha_composite(base_rgba, shadow)
    draw = ImageDraw.Draw(out)
    draw.text((x, y), text, font=font, fill=fill)
    return out


def generate_thumbnail(
    title_text: str,
    visual_query: str,
    output_jpg: Path,
    work_dir: Path,
    kicker: str = "",
    episode_cache_dir: Path = None,
) -> Path:
    cfg = load_config()
    if not kicker:
        kicker = (cfg.get("project") or {}).get("name", "MEU CANAL").upper()
    bg_path = None

    if cfg.get("video", {}).get("use_gemini_thumbnail_bg", False):
        ai_prompt = (
            f"Cinematic Netflix/IMAX documentary thumbnail background in 16:9 widescreen for: {visual_query}. "
            "Dramatic deep space lighting, main visual subject on the right side, "
            "clean dark negative space on the left for sleek cinema typography. "
            "No text, no letters, no logos, no watermarks, no real human faces."
        )
        bg_path = generate_gemini_image(ai_prompt, work_dir / "thumb_bg" / "gemini_thumb_bg.png")

    if not bg_path and cfg.get("video", {}).get("use_autoral_ai_visuals", True):
        thumb_prompt = (
            f"Dramatic widescreen 16:9 movie poster visual for: {visual_query}, "
            "main glowing cosmic subject positioned clearly on the right half, "
            "clean deep dark obsidian space negative space on the left half for bold title typography"
        )
        bg_path = generate_pollinations_image(
            scene_prompt=thumb_prompt,
            dest_path=work_dir / "thumb_bg" / "pollinations_thumb_bg.jpg",
            width=1280,
            height=720,
            model="black-forest-labs/flux.1.1-pro",
            use_style_bible=True,
            cache_path=(episode_cache_dir / "thumb_bg.jpg") if episode_cache_dir else None,
        )

    if not bg_path:
        thumb_dir = work_dir / "thumb_bg"
        used = set()
        use_nasa = bool((cfg.get("research") or {}).get("enable_nasa_media", False))
        hit = (_search_nasa_image(visual_query, thumb_dir, "bg", used) if use_nasa else None) or _search_wikimedia_image(visual_query, thumb_dir, "bg", used)
        if hit:
            bg_path, _ = hit
        else:
            bg_path = _generate_cosmic_fallback(thumb_dir / "fallback_bg.jpg", 1920, 1080)

    W, H = 1920, 1080
    bg = Image.open(bg_path).convert("RGB")
    bw, bh = bg.size
    scale = max(W / bw, H / bh)
    nw, nh = int(round(bw * scale)), int(round(bh * scale))
    bg = bg.resize((nw, nh), Image.Resampling.LANCZOS)
    left = (nw - W) // 2
    top = (nh - H) // 2
    bg = bg.crop((left, top, left + W, top + H))

    # Color grading cinematográfico sutil
    bg = ImageEnhance.Contrast(bg).enhance(1.14)
    bg = ImageEnhance.Color(bg).enhance(1.16)
    bg = ImageEnhance.Brightness(bg).enhance(0.92)
    img = bg.convert("RGBA")

    # Vinheta direcional orgânica (escurece suavemente o lado esquerdo para leitura perfeita)
    grad = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(grad)
    for x in range(int(W * 0.68)):
        ratio = 1.0 - (x / (W * 0.68))
        alpha = int(232 * (ratio ** 1.45))
        gdraw.line([(x, 0), (x, H)], fill=(4, 8, 20, alpha))
    img = Image.alpha_composite(img, grad)

    # Kicker minimalista + linha fina champagne-gold
    font_kicker = _load_cinema_font(34, heavy=False)
    kicker_spaced = " ".join(list(kicker.upper()))
    kx, ky = 104, 278
    img = _draw_soft_shadow_text(img, (kx, ky), kicker_spaced, font_kicker, (186, 230, 253, 245), blur_radius=12)
    ldraw = ImageDraw.Draw(img)
    ldraw.rectangle([kx, ky + 48, kx + 148, ky + 52], fill=(245, 213, 142, 235))

    # Título em 2 linhas (Linha 1: Branco Puro | Linha 2: Champagne Gold #F5D58E)
    lines = textwrap.wrap(title_text.strip().upper(), width=13)[:2]
    if not lines:
        lines = [title_text.strip().upper()]
    font_main = _load_cinema_font(154, heavy=True)
    y_cursor = 358
    for idx, line in enumerate(lines):
        color = (255, 255, 255, 255) if idx == 0 else (245, 213, 142, 255)
        img = _draw_soft_shadow_text(img, (100, y_cursor), line, font_main, color, blur_radius=24, shadow_alpha=235)
        y_cursor += 164

    # Micro-emblema circular oficial do canal no canto superior direito
    avatar_path = BASE_DIR / "branding" / "avatar_800x800.png"
    if avatar_path.exists():
        av_size = 104
        av = Image.open(avatar_path).convert("RGBA").resize((av_size, av_size), Image.Resampling.LANCZOS)
        mask = Image.new("L", (av_size, av_size), 0)
        ImageDraw.Draw(mask).ellipse([0, 0, av_size - 1, av_size - 1], fill=255)
        ring = Image.new("RGBA", (av_size + 10, av_size + 10), (0, 0, 0, 0))
        ImageDraw.Draw(ring).ellipse([0, 0, av_size + 9, av_size + 9], outline=(245, 213, 142, 220), width=3)
        ring.paste(av, (5, 5), mask)
        img.alpha_composite(ring, (W - av_size - 64, 52))

    output_jpg.parent.mkdir(parents=True, exist_ok=True)
    final_rgb = img.convert("RGB")
    final_rgb.save(output_jpg, "JPEG", quality=95, optimize=True)

    # Preview mobile 320x180 para checagem instantânea de legibilidade
    mob = final_rgb.resize((320, 180), Image.Resampling.LANCZOS)
    mob.save(output_jpg.with_name(output_jpg.stem + "_mobile320.jpg"), "JPEG", quality=90)

    return output_jpg
