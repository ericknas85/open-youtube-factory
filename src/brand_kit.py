"""
Compõe os arquivos oficiais de Branding do YouTube nas dimensões exatas:
- branding/avatar_800x800.png (Foto de Perfil)
- branding/watermark_150x150.png (Marca d'água do vídeo com cantos arredondados)
- branding/pt-BR/banner_horizonte_cosmico_2560x1440.png (Banner na zona segura 1546x423)
- branding/en-US/banner_cosmic_horizon_2560x1440.png (Banner na zona segura 1546x423)
"""

from pathlib import Path
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

from src.config import BASE_DIR


def _font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    candidates = (
        [
            Path("C:/Windows/Fonts/ariblk.ttf"),
            Path("C:/Windows/Fonts/arialbd.ttf"),
            Path("C:/Windows/Fonts/segoeuib.ttf"),
        ]
        if bold
        else [
            Path("C:/Windows/Fonts/segoeui.ttf"),
            Path("C:/Windows/Fonts/arial.ttf"),
        ]
    )
    for p in candidates:
        if p.exists():
            return ImageFont.truetype(str(p), size=size)
    return ImageFont.load_default()


def _fit_cover(img: Image.Image, target_w: int, target_h: int) -> Image.Image:
    ratio = max(target_w / img.width, target_h / img.height)
    nw, nh = int(img.width * ratio), int(img.height * ratio)
    resized = img.resize((nw, nh), Image.Resampling.LANCZOS)
    left = (nw - target_w) // 2
    top = (nh - target_h) // 2
    return resized.crop((left, top, left + target_w, top + target_h))


def build_banner(
    bg_path: Path,
    avatar_img: Image.Image,
    title_top: str,
    title_highlight: str,
    subtitle: str,
    output_png: Path,
) -> Path:
    W, H = 2560, 1440
    bg = _fit_cover(Image.open(bg_path).convert("RGB"), W, H)
    bg = ImageEnhance.Brightness(bg).enhance(0.82)
    bg = ImageEnhance.Contrast(bg).enhance(1.12)

    # Faixa sutil escura na zona segura central (1546x423 -> y=508..932) para leitura cristalina em TV/Desktop/Mobile
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)
    odraw.rectangle([0, 490, W, 950], fill=(7, 11, 30, 135))
    # Linhas finas ciano delimitando a faixa elegante
    odraw.rectangle([520, 505, W - 520, 509], fill=(56, 189, 248, 170))
    odraw.rectangle([520, 931, W - 520, 935], fill=(255, 212, 0, 170))
    canvas = Image.alpha_composite(bg.convert("RGBA"), overlay)

    # Emblema circular do avatar à esquerda da zona segura (x=590..810, y=610..830)
    badge_size = 220
    badge = avatar_img.resize((badge_size, badge_size), Image.Resampling.LANCZOS).convert("RGBA")
    mask = Image.new("L", (badge_size, badge_size), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, badge_size, badge_size], fill=255)
    # Aro dourado em volta do emblema
    ring_draw = ImageDraw.Draw(canvas)
    bx, by = 600, (H - badge_size) // 2
    ring_draw.ellipse([bx - 8, by - 8, bx + badge_size + 8, by + badge_size + 8], fill=(255, 212, 0, 255))
    canvas.paste(badge, (bx, by), mask)

    draw = ImageDraw.Draw(canvas)
    f_title = _font(94, bold=True)
    f_sub = _font(38, bold=False)

    # Texto principal dentro da zona segura (x=865..1980)
    tx = 870
    ty = 595
    draw.text((tx + 4, ty + 4), title_top, font=f_title, fill=(0, 0, 0, 220))
    draw.text((tx, ty), title_top, font=f_title, fill=(255, 255, 255, 255))

    ty2 = ty + 104
    draw.text((tx + 4, ty2 + 4), title_highlight, font=f_title, fill=(0, 0, 0, 220))
    draw.text((tx, ty2), title_highlight, font=f_title, fill=(255, 212, 0, 255))

    # Subtítulo ciano claro
    draw.text((tx, ty2 + 124), subtitle, font=f_sub, fill=(186, 230, 253, 255))

    output_png.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(output_png, "PNG", optimize=True)
    return output_png


def build_all_brand_assets() -> dict:
    bdir = BASE_DIR / "branding"
    avatar_raw = bdir / "avatar_raw.png"
    banner_raw = bdir / "banner_bg_raw.png"

    av_img = _fit_cover(Image.open(avatar_raw).convert("RGB"), 800, 800)
    avatar_800 = bdir / "avatar_800x800.png"
    av_img.save(avatar_800, "PNG", optimize=True)

    # Watermark 150x150 com cantos arredondados e borda dourada
    wm = av_img.resize((150, 150), Image.Resampling.LANCZOS).convert("RGBA")
    wm_mask = Image.new("L", (150, 150), 0)
    ImageDraw.Draw(wm_mask).rounded_rectangle([0, 0, 149, 149], radius=28, fill=255)
    wm_out = Image.new("RGBA", (150, 150), (0, 0, 0, 0))
    wm_out.paste(wm, (0, 0), wm_mask)
    watermark_150 = bdir / "watermark_150x150.png"
    wm_out.save(watermark_150, "PNG", optimize=True)

    banner_pt = build_banner(
        bg_path=banner_raw,
        avatar_img=av_img,
        title_top="HORIZONTE",
        title_highlight="CÓSMICO",
        subtitle="CIÊNCIA, ESPAÇO E MISTÉRIOS REAIS • NOVOS VÍDEOS TODA SEMANA",
        output_png=bdir / "pt-BR" / "banner_horizonte_cosmico_2560x1440.png",
    )

    banner_en = build_banner(
        bg_path=banner_raw,
        avatar_img=av_img,
        title_top="COSMIC",
        title_highlight="HORIZON",
        subtitle="DEEP SPACE, SCIENCE & REAL MYSTERIES • NEW EPISODES WEEKLY",
        output_png=bdir / "en-US" / "banner_cosmic_horizon_2560x1440.png",
    )

    return {
        "avatar_800": str(avatar_800),
        "watermark_150": str(watermark_150),
        "banner_pt": str(banner_pt),
        "banner_en": str(banner_en),
    }


if __name__ == "__main__":
    print(build_all_brand_assets())
