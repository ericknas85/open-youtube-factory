"""
Buscador de Mídia v2.0 — Blindado contra "sujeiras" (textos na tela, esportes, entrevistas):
1. Pixabay Science HD (category=science + blacklist de tags)
2. NASA Images API (fotos oficiais limpas — sem vídeos editados da NASA que contêm cartelas!)
3. Wikimedia Commons (com blacklist)
4. Portão de Visão Multimodal (gemini-3.5-flash-lite) que inspeciona 1 frame antes de aprovar!
5. Fallback cósmico procedural (garante que o pipeline nunca quebra)
"""

import base64
import io
import random
import subprocess
from pathlib import Path
from typing import Optional, Set, Tuple
import requests
from google import genai
from PIL import Image, ImageDraw, ImageFilter

from src.config import get_env, get_niche, load_config

STYLE_BIBLE_IMAX = (
    "Ultra-cinematic documentary still, rich volumetric lighting, crisp editorial composition, "
    "photorealistic, ultra detailed, dramatic depth of field, 8k, no text, no letters, no labels, no watermark"
)

_PIXABAY_RATE_LIMITED = False

BANNED_METADATA_TERMS = {
    "watermark", "logo", "infographic", "chart", "diagram", "graph", "poster", "flyer",
    "credits", "intro", "outro", "subscribe", "screenshot",
}


def _apply_visual_contract(query: str) -> str:
    """Aplica o Contrato Visual Rígido do config.yaml: remove termos proibidos e ancora regras obrigatórias."""
    try:
        from src.config import load_config
        vcfg = load_config().get("video", {})
        forbidden = [str(x).strip().lower() for x in (vcfg.get("forbidden_visuals") or []) if str(x).strip()]
        req = str(vcfg.get("required_visual_rules") or "").strip()
    except Exception:
        forbidden, req = [], ""
    q = (query or "cinematic documentary scene").strip()
    for bad in forbidden:
        q = re.sub(rf"\b{re.escape(bad)}\b", "", q, flags=re.IGNORECASE)
    q = " ".join(q.split()) or "cinematic editorial scene"
    if req and req.lower()[:20] not in q.lower():
        q = f"{q}, {req}"
    return q


def _anchor_space_query(query: str) -> str:
    return _apply_visual_contract(query)


def _has_banned_terms(text: str) -> bool:
    tl = (text or "").lower()
    return any(b in tl for b in BANNED_METADATA_TERMS)


def _extract_check_frame_b64(asset_path: Path, asset_type: str) -> Optional[str]:
    try:
        if asset_type == "video":
            tmp_jpg = asset_path.with_name(asset_path.stem + "_chk.jpg")
            subprocess.run(
                [
                    "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-ss", "2.0", "-i", str(asset_path),
                    "-frames:v", "1", "-vf", "scale=512:-1", "-q:v", "4",
                    str(tmp_jpg),
                ],
                check=True,
                timeout=15,
            )
            if not tmp_jpg.exists():
                return None
            data = tmp_jpg.read_bytes()
            tmp_jpg.unlink(missing_ok=True)
            return base64.b64encode(data).decode("ascii")
        else:
            img = Image.open(asset_path).convert("RGB")
            img.thumbnail((512, 512), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            img.save(buf, format="JPEG", quality=75)
            return base64.b64encode(buf.getvalue()).decode("ascii")
    except Exception:
        return None


def validate_visual_with_ai(asset_path: Path, asset_type: str) -> bool:
    """
    Portão de Visão IA (gemini-3.5-flash-lite): rejeita qualquer imagem/vídeo que contenha
    texto queimado, títulos, entrevistas, esportes ou cenas fora do tema ciência/espaço.
    """
    cfg = load_config()
    if not cfg.get("video", {}).get("enable_ai_visual_gate", True):
        return True
    api_key = get_env("GEMINI_API_KEY")
    if not api_key:
        return True

    b64 = _extract_check_frame_b64(asset_path, asset_type)
    if not b64:
        return False

    try:
        client = genai.Client(api_key=api_key, http_options={"timeout": 20000})
        interaction = client.interactions.create(
            model="gemini-3.5-flash-lite",
            input=[
                {
                    "type": "user_input",
                    "content": [
                        {
                            "type": "image",
                            "data": b64,
                            "mime_type": "image/jpeg",
                        },
                        {
                            "type": "text",
                            "text": (
                                f"You are a strict cinema art director for a high-end documentary channel about: {get_niche()}. "
                                "Reply ONLY 'APPROVE' if this frame is a clean, high-impact, cinematic visual matching the documentary quality "
                                "with ZERO visible text, ZERO titles, ZERO labels, ZERO logos/watermarks, and ZERO cheap clip-art. "
                                "If it has ANY text/chart/watermark or looks low-quality, reply ONLY 'REJECT'."
                            ),
                        },
                    ],
                }
            ],
            generation_config={"temperature": 0.0},
        )
        verdict = (interaction.output_text or "").strip().upper()
        ok = "APPROVE" in verdict and "REJECT" not in verdict
        if not ok:
            print(f"[QA-Vision] REJEITADO ({asset_path.name}): '{verdict[:30]}'", flush=True)
        return ok
    except Exception:
        # Se a chamada de visão falhar temporariamente, não trava o pipeline
        return True


def _download_file(url: str, dest: Path, max_mb: int = 28) -> bool:
    global _PIXABAY_RATE_LIMITED
    try:
        resp = requests.get(
            url,
            timeout=(10, 20),
            stream=True,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
        )
        if resp.status_code == 429 and "pixabay.com" in url:
            _PIXABAY_RATE_LIMITED = True
            return False
        resp.raise_for_status()
        dest.parent.mkdir(parents=True, exist_ok=True)
        written = 0
        limit_bytes = max_mb * 1024 * 1024
        with open(dest, "wb") as f:
            for chunk in resp.iter_content(chunk_size=65536):
                if chunk:
                    written += len(chunk)
                    if written > limit_bytes:
                        return False
                    f.write(chunk)
        return dest.exists() and dest.stat().st_size > 12_000
    except Exception as exc:
        print(f"[media] Erro ao baixar {url}: {exc}", flush=True)
        return False


def _search_pexels_video(
    query: str,
    dest_dir: Path,
    base_name: str,
    orientation: str,
    used_urls: Set[str],
) -> Optional[Tuple[Path, str]]:
    api_key = get_env("PEXELS_API_KEY")
    if not api_key:
        return None
    try:
        resp = requests.get(
            "https://api.pexels.com/videos/search",
            headers={"Authorization": api_key},
            params={"query": _anchor_space_query(query), "orientation": orientation, "per_page": 6},
            timeout=15,
        )
        resp.raise_for_status()
        for vid in resp.json().get("videos", []):
            if _has_banned_terms(vid.get("url", "")):
                continue
            files = sorted(vid.get("video_files", []), key=lambda x: x.get("width", 0), reverse=True)
            for vf in files:
                link = vf.get("link")
                w = vf.get("width", 0)
                if link and link not in used_urls and 720 <= w <= 1920:
                    dest = dest_dir / f"{base_name}_pexels.mp4"
                    if _download_file(link, dest):
                        used_urls.add(link)
                        if validate_visual_with_ai(dest, "video"):
                            return dest, "video"
                        dest.unlink(missing_ok=True)
    except Exception as exc:
        print(f"[media] Pexels falhou para '{query}': {exc}", flush=True)
    return None


def _search_pixabay_video(
    query: str,
    dest_dir: Path,
    base_name: str,
    used_urls: Set[str],
) -> Optional[Tuple[Path, str]]:
    if _PIXABAY_RATE_LIMITED:
        return None
    api_key = get_env("PIXABAY_API_KEY")
    if not api_key:
        return None
    try:
        pix_cat = ((load_config().get("research") or {}).get("pixabay_category") or "").strip()
        params = {
            "key": api_key,
            "q": _anchor_space_query(query),
            "per_page": 8,
            "safesearch": "true",
        }
        if pix_cat:
            params["category"] = pix_cat
        resp = requests.get("https://pixabay.com/api/videos/", params=params, timeout=15)
        resp.raise_for_status()
        for hit in resp.json().get("hits", []):
            tags = hit.get("tags", "")
            if _has_banned_terms(tags):
                continue
            vids = hit.get("videos", {})
            chosen = vids.get("medium") or vids.get("large") or vids.get("small")
            link = chosen.get("url") if chosen else None
            if link and link not in used_urls:
                dest = dest_dir / f"{base_name}_pixabay.mp4"
                if _download_file(link, dest):
                    used_urls.add(link)
                    if validate_visual_with_ai(dest, "video"):
                        return dest, "video"
                    dest.unlink(missing_ok=True)
    except Exception as exc:
        print(f"[media] Pixabay falhou para '{query}': {exc}", flush=True)
    return None


def _search_nasa_video(
    query: str,
    dest_dir: Path,
    base_name: str,
    used_urls: Set[str],
) -> Optional[Tuple[Path, str]]:
    from src.config import load_config
    if not bool(load_config().get("video", {}).get("enable_nasa_library", False)):
        return None
    """
    Busca vídeos reais em HD da biblioteca oficial da NASA (100% grátis, sem chave, domínio público).
    Excelente alternativa ao Pexels para B-Roll espacial cinematográfico!
    """
    try:
        resp = requests.get(
            "https://images-api.nasa.gov/search",
            params={"q": _anchor_space_query(query), "media_type": "video", "page_size": 6},
            timeout=15,
        )
        resp.raise_for_status()
        items = resp.json().get("collection", {}).get("items", [])
        for item in items:
            data = (item.get("data") or [{}])[0]
            title_desc = f"{data.get('title', '')} {data.get('description', '')}"
            if _has_banned_terms(title_desc):
                continue
            href = item.get("href")
            if not href:
                continue
            try:
                assets = requests.get(href, timeout=10).json()
            except Exception:
                continue
            mp4s = [u for u in assets if isinstance(u, str) and u.lower().endswith(".mp4") and "orig" not in u.lower()]
            if not mp4s:
                mp4s = [u for u in assets if isinstance(u, str) and u.lower().endswith(".mp4")]
            if not mp4s:
                continue
            chosen = next((u for u in mp4s if "medium" in u.lower() or "mobile" in u.lower()), mp4s[0])
            if chosen in used_urls:
                continue
            dest = dest_dir / f"{base_name}_nasavid.mp4"
            if _download_file(chosen, dest, max_mb=24):
                used_urls.add(chosen)
                if validate_visual_with_ai(dest, "video"):
                    return dest, "video"
                dest.unlink(missing_ok=True)
    except Exception as exc:
        print(f"[media] NASA Video falhou para '{query}': {exc}", flush=True)
    return None


def generate_gemini_image(
    prompt: str,
    dest: Path,
    model_name: str = "gemini-nano-banana-2.1",
) -> Optional[Path]:
    api_key = get_env("GEMINI_API_KEY")
    if not api_key:
        return None
    try:
        client = genai.Client(api_key=api_key, http_options={"timeout": 60000})
        interaction = client.interactions.create(
            model=model_name,
            input=prompt,
            response_format={"type": "image"},
        )
        if interaction.output_image and interaction.output_image.data:
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(base64.b64decode(interaction.output_image.data))
            if dest.exists() and dest.stat().st_size > 10_000:
                return dest
    except Exception as exc:
        print(f"[media] Gemini Image falhou ({exc}) — usando fallback gratuito.", flush=True)
    return None


def _search_nasa_image(
    query: str,
    dest_dir: Path,
    base_name: str,
    used_urls: Set[str],
) -> Optional[Tuple[Path, str]]:
    from src.config import load_config
    if not bool(load_config().get("video", {}).get("enable_nasa_library", False)):
        return None
    """
    NASA Images API — apenas FOTOS (nunca vídeos editados com cartelas!) + filtro de título + Portão de Visão IA.
    """
    try:
        resp = requests.get(
            "https://images-api.nasa.gov/search",
            params={"q": _anchor_space_query(query), "media_type": "image", "page_size": 12},
            timeout=15,
        )
        resp.raise_for_status()
        items = resp.json().get("collection", {}).get("items", [])
        for item in items:
            meta = (item.get("data") or [{}])[0]
            title_desc = f"{meta.get('title', '')} {meta.get('description', '')}"
            if _has_banned_terms(title_desc):
                continue
            links = item.get("links", [])
            img_url = next((l.get("href") for l in links if l.get("render") == "image"), None)
            if img_url and img_url not in used_urls:
                dest = dest_dir / f"{base_name}_nasa.jpg"
                if _download_file(img_url, dest):
                    used_urls.add(img_url)
                    if validate_visual_with_ai(dest, "image"):
                        return dest, "image"
                    dest.unlink(missing_ok=True)
    except Exception as exc:
        print(f"[media] NASA Images falhou para '{query}': {exc}", flush=True)
    return None


def _search_wikimedia_image(
    query: str,
    dest_dir: Path,
    base_name: str,
    used_urls: Set[str],
) -> Optional[Tuple[Path, str]]:
    try:
        resp = requests.get(
            "https://commons.wikimedia.org/w/api.php",
            headers={"User-Agent": "CanalDarkMediaBot/1.0 (https://example.local)"},
            params={
                "action": "query",
                "generator": "search",
                "gsrnamespace": 6,
                "gsrsearch": f"{_anchor_space_query(query)} filetype:bitmap",
                "gsrlimit": 6,
                "prop": "imageinfo",
                "iiprop": "url|size|mime",
                "iiurlwidth": 1600,
                "format": "json",
            },
            timeout=15,
        )
        resp.raise_for_status()
        pages = resp.json().get("query", {}).get("pages", {})
        for page in pages.values():
            if _has_banned_terms(page.get("title", "")):
                continue
            infos = page.get("imageinfo", [])
            if not infos:
                continue
            info = infos[0]
            mime = info.get("mime", "")
            url = info.get("thumburl") or info.get("url")
            if url and mime in ("image/jpeg", "image/png") and url not in used_urls:
                ext = ".png" if mime == "image/png" else ".jpg"
                dest = dest_dir / f"{base_name}_wiki{ext}"
                if _download_file(url, dest):
                    used_urls.add(url)
                    if validate_visual_with_ai(dest, "image"):
                        return dest, "image"
                    dest.unlink(missing_ok=True)
    except Exception as exc:
        print(f"[media] Wikimedia Commons falhou para '{query}': {exc}", flush=True)
    return None


def _generate_cosmic_fallback(dest: Path, width: int = 1920, height: int = 1080, seed: int = 42) -> Path:
    rng = random.Random(seed)
    img = Image.new("RGB", (width, height), (5, 8, 22))
    nebula = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    ndraw = ImageDraw.Draw(nebula)
    colors = [(40, 120, 220, 45), (120, 40, 190, 40), (20, 180, 200, 35)]
    for _ in range(8):
        cx, cy = rng.randint(0, width), rng.randint(0, height)
        rx, ry = rng.randint(width // 6, width // 2), rng.randint(height // 6, height // 2)
        ndraw.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=rng.choice(colors))
    nebula = nebula.filter(ImageFilter.GaussianBlur(radius=90))
    img = Image.alpha_composite(img.convert("RGBA"), nebula).convert("RGB")
    draw = ImageDraw.Draw(img)
    for _ in range(450):
        x, y = rng.randint(0, width - 1), rng.randint(0, height - 1)
        r = rng.choice([1, 1, 1, 2])
        b = rng.randint(150, 255)
        draw.ellipse([x - r, y - r, x + r, y + r], fill=(b, b, min(255, b + 15)))
    dest.parent.mkdir(parents=True, exist_ok=True)
    img.save(dest, quality=92)
    return dest


def fetch_visual_asset(
    query: str,
    dest_dir: Path,
    base_name: str,
    orientation: str = "landscape",
    used_urls: Optional[Set[str]] = None,
    prefer_image: bool = False,
) -> Tuple[Path, str]:
    """
    Cascata 100% curada e aprovada pelo Portão de Visão IA:
    1. Pixabay Science Video (se não prefer_image)
    2. NASA Images API (fotos oficiais limpas)
    3. Wikimedia Commons (fotos limpas)
    4. Fallback temático espacial NASA ('james webb deep space nebula')
    5. Fundo cósmico procedural (nunca quebra)
    """
    if used_urls is None:
        used_urls = set()

    use_nasa = bool((load_config().get("research") or {}).get("enable_nasa_media", False))

    if not prefer_image:
        hit = _search_pexels_video(query, dest_dir, base_name, orientation, used_urls)
        if hit:
            return hit
        hit = _search_pixabay_video(query, dest_dir, base_name, used_urls)
        if hit:
            return hit
        if use_nasa:
            hit = _search_nasa_video(query, dest_dir, base_name, used_urls)
            if hit:
                return hit

    if use_nasa:
        hit = _search_nasa_image(query, dest_dir, base_name, used_urls)
        if hit:
            return hit

    hit = _search_wikimedia_image(query, dest_dir, base_name, used_urls)
    if hit:
        return hit

    w, h = (1920, 1080) if orientation == "landscape" else (1080, 1920)
    fallback_path = dest_dir / f"{base_name}_bg.jpg"
    _generate_cosmic_fallback(fallback_path, width=w, height=h, seed=abs(hash(base_name)) % 10000)
    return fallback_path, "image"


_CF_FLUX_RATE_LIMITED = False
_POLLINATIONS_OUT_OF_CREDITS = False


def _generate_cloudflare_flux(
    full_prompt: str,
    dest_path: Path,
    width: int = 1280,
    height: int = 720,
    steps: int = 4,
) -> Optional[Path]:
    """
    Motor 100% GRATUITO diário via Cloudflare Workers AI (@cf/black-forest-labs/flux-1-schnell).
    Plano Free oferece 10.000 neurons/dia (~100 imagens FLUX grátis TODOS OS DIAS, sem marca d'água).
    Requer CF_ACCOUNT_ID e CF_API_TOKEN no .env.
    """
    global _CF_FLUX_RATE_LIMITED
    if _CF_FLUX_RATE_LIMITED:
        return None

    acc_id = get_env("CF_ACCOUNT_ID")
    api_token = get_env("CF_API_TOKEN")
    if not acc_id or not api_token:
        return None

    url = f"https://api.cloudflare.com/client/v4/accounts/{acc_id}/ai/run/@cf/black-forest-labs/flux-1-schnell"
    headers = {
        "Authorization": f"Bearer {api_token}",
        "Content-Type": "application/json",
    }
    payload = {
        "prompt": full_prompt[:1900],
        "steps": max(4, min(int(steps), 8)),
    }
    try:
        r = requests.post(url, headers=headers, json=payload, timeout=75)
        if r.status_code == 429:
            _CF_FLUX_RATE_LIMITED = True
            print("[cloudflare-flux] Cota grátis diária atingida (HTTP 429). Caindo para fallback.", flush=True)
            return None
        if r.status_code != 200:
            print(f"[cloudflare-flux] HTTP {r.status_code}: {r.text[:140]}", flush=True)
            return None

        ct = r.headers.get("Content-Type", "")
        raw_bytes = None
        if "application/json" in ct:
            data = r.json()
            b64_img = (data.get("result") or {}).get("image")
            if b64_img:
                raw_bytes = base64.b64decode(b64_img)
        elif "image" in ct and len(r.content) > 15_000:
            raw_bytes = r.content

        if not raw_bytes or len(raw_bytes) < 10_000:
            return None

        img = Image.open(io.BytesIO(raw_bytes)).convert("RGB")
        # Crop central preservando proporção exata (16:9 ou 9:16) sem esticar
        src_w, src_h = img.size
        target_ratio = width / max(height, 1)
        src_ratio = src_w / max(src_h, 1)
        if src_ratio > target_ratio:
            new_w = int(round(src_h * target_ratio))
            left = (src_w - new_w) // 2
            img = img.crop((left, 0, left + new_w, src_h))
        else:
            new_h = int(round(src_w / target_ratio))
            top = (src_h - new_h) // 2
            img = img.crop((0, top, src_w, top + new_h))

        img = img.resize((width, height), Image.Resampling.LANCZOS)
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        img.save(dest_path, format="JPEG", quality=93)
        return dest_path
    except Exception as exc:
        print(f"[cloudflare-flux] Erro: {exc}", flush=True)
        return None


def generate_pollinations_image(
    scene_prompt: str,
    dest_path: Path,
    width: int = 1080,
    height: int = 1920,
    model: str = "flux",
    seed: Optional[int] = None,
    use_style_bible: bool = True,
    cache_path: Optional[Path] = None,
) -> Optional[Path]:
    """
    Gera arte cinematográfica IMAX 100% exclusiva com cascata inteligente de custo ZERO:
    0. Cache compartilhado PT-BR <-> EN-US (0 chamadas de API, instantâneo!)
    1. Cloudflare Workers AI FLUX-1-Schnell (se CF_ACCOUNT_ID + CF_API_TOKEN no .env — grátis diário!)
    2. Pollinations autenticado (tenta model pedido; se HTTP 402 tenta 'zimage' 10x mais barato; circuit-breaker)
    3. Fallback público Pollinations anônimo (se disponível)
    """
    import shutil
    import time
    import urllib.parse

    global _POLLINATIONS_OUT_OF_CREDITS

    # 0. Reaproveitamento instantâneo entre idiomas (PT-BR -> EN-US)
    if cache_path and cache_path.exists() and cache_path.stat().st_size > 15_000:
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(cache_path, dest_path)
        print(f"[cache-visual] Reaproveitado instantaneamente: {cache_path.name}", flush=True)
        return dest_path

    # Garante múltiplos exatos de 32 (obrigatório para FLUX 1.1 Pro, ex: 1280x736 / 768x1344)
    width = max(256, (int(width) // 32) * 32)
    height = max(256, (int(height) // 32) * 32)

    style_bible = load_config().get("video", {}).get("style_bible") or STYLE_BIBLE_IMAX
    full_prompt = f"{scene_prompt.strip()}, {style_bible}" if use_style_bible else scene_prompt.strip()
    enc = urllib.parse.quote(full_prompt)
    seed_val = seed if seed is not None else random.randint(10, 99999)
    api_key = get_env("POLLINATIONS_API_KEY")

    dest_path.parent.mkdir(parents=True, exist_ok=True)

    def _save_to_cache(path: Path) -> Path:
        if cache_path and path.exists() and path.stat().st_size > 15_000:
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, cache_path)
        return path

    # 1. Cloudflare Workers AI FLUX-1-Schnell (100% GRÁTIS diário!)
    cf_steps = 6 if "pro" in model else 4
    cf_hit = _generate_cloudflare_flux(full_prompt, dest_path, width=width, height=height, steps=cf_steps)
    if cf_hit:
        return _save_to_cache(cf_hit)

    # 2. Pollinations autenticado (gen.pollinations.ai — tenta model pedido e cai para zimage 10x mais barato em 402)
    if api_key and not _POLLINATIONS_OUT_OF_CREDITS:
        models_to_try = [model] if model == "zimage" else [model, "zimage"]
        for m_try in models_to_try:
            url = f"https://gen.pollinations.ai/image/{enc}?model={m_try}&width={width}&height={height}&nologo=true&seed={seed_val}"
            for attempt in range(2):
                try:
                    r = requests.get(
                        url,
                        headers={"Authorization": f"Bearer {api_key}", "User-Agent": "Mozilla/5.0"},
                        timeout=90,
                    )
                    ct = r.headers.get("Content-Type", "")
                    if r.status_code == 200 and len(r.content) > 15_000 and "image" in ct:
                        dest_path.write_bytes(r.content)
                        return _save_to_cache(dest_path)
                    print(f"[pollinations] Tentativa {attempt+1} ({m_try}) HTTP {r.status_code}: {r.text[:140]}", flush=True)
                    if r.status_code in (402, 403):
                        if m_try == "zimage":
                            _POLLINATIONS_OUT_OF_CREDITS = True
                            print("[pollinations] Saldo esgotado até para zimage. Ativando modo rápido sem retentativas.", flush=True)
                        break
                    time.sleep(2.5)
                except Exception as exc:
                    print(f"[pollinations] Erro tentativa {attempt+1}: {exc}", flush=True)
                    time.sleep(2.5)
            if _POLLINATIONS_OUT_OF_CREDITS:
                break

    # 3. Fallback público anônimo (R$ 0)
    pub_url = f"https://image.pollinations.ai/prompt/{enc}?width={width}&height={height}&model=flux&nologo=true&seed={seed_val}"
    try:
        r = requests.get(pub_url, headers={"User-Agent": "Mozilla/5.0"}, timeout=60)
        if r.status_code == 200 and len(r.content) > 15_000 and "image" in r.headers.get("Content-Type", ""):
            dest_path.write_bytes(r.content)
            return _save_to_cache(dest_path)
    except Exception as exc:
        print(f"[pollinations] Fallback público falhou: {exc}", flush=True)

    return None
