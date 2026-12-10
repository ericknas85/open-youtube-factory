"""
Gerador Dinâmico de Trailer Oficial do Canal (100% adaptado ao nicho em config.yaml):
- Lê nome do canal, nicho e tagline direto do config.yaml
- Gera cenas exclusivas com Cloudflare FLUX + Parallax 3D + Números Gigantes
- Masteriza narração com Spotify Pedalboard + Trilha Real com Sidechain Ducking (-14 LUFS)
- Inclui Vinheta Oficial + Thumbnail 1920x1080 + COPIAR_E_COLAR_STUDIO.txt
"""

import argparse
import re
from datetime import datetime
from pathlib import Path
from typing import Dict, List

from src.config import BASE_DIR, get_channel_name, get_niche, load_config
from src.intro_builder import ensure_channel_intro
from src.media_fetcher import fetch_visual_asset, generate_pollinations_image
from src.music_director import ensure_music_pack
from src.native_motion import render_living_imax_scene
from src.sfx import ensure_sfx_pack
from src.thumbnail import generate_thumbnail
from src.tts import get_audio_duration, synthesize_scene
from src.video_builder import _run_ffmpeg


def _slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40] or "canal"


def build_dynamic_trailer_spec(lang: str) -> dict:
    name = get_channel_name(lang)
    niche = get_niche()
    slug = f"trailer-{_slugify(name)}"

    if lang.startswith("pt"):
        return {
            "slug": slug,
            "title": f"Bem-vindo ao {name} — Trailer Oficial do Canal",
            "thumbnail_text": "TRAILER OFICIAL",
            "thumbnail_query": f"cinematic documentary movie poster background about {niche}",
            "kicker": name.upper(),
            "description": (
                f"Bem-vindo ao {name}.\n\n"
                f"Toda semana, trazemos documentários envolventes de 8 a 12 minutos e Shorts diários sobre {niche} — "
                "sempre com pesquisa real, ritmo cinematográfico e histórias que prendem do início ao fim.\n\n"
                f"🔔 Inscreva-se no {name} para não perder os próximos episódios!"
            ),
            "tags": [name.lower(), "trailer do canal", niche.lower(), "documentário"],
            "scenes": [
                {
                    "narration": f"Existem histórias reais sobre {niche} que quase ninguém conta do jeito certo.",
                    "prompt": f"Dramatic widescreen 16:9 opening documentary scene representing {niche}, volumetric lighting",
                    "callout_big": "",
                    "callout_sub": "",
                },
                {
                    "narration": f"Aqui no {name}, nós transformamos fatos reais e curiosidades profundas em vídeos cinematográficos toda semana.",
                    "prompt": f"Editorial widescreen 16:9 visual storytelling scene about {niche}, crisp depth of field",
                    "callout_big": "TODA SEMANA",
                    "callout_sub": "VÍDEOS LONGOS + SHORTS",
                },
                {
                    "narration": f"Se você gosta de aprender de forma visual, direta e sem enrolação, inscreva-se agora e venha acompanhar o {name}.",
                    "prompt": f"Inspiring wide cinematic closing shot representing {niche}, warm golden rim light",
                    "callout_big": name.upper()[:18],
                    "callout_sub": "INSCREVA-SE",
                },
            ],
        }

    return {
        "slug": slug,
        "title": f"Welcome to {name} — Official Channel Trailer",
        "thumbnail_text": "OFFICIAL TRAILER",
        "thumbnail_query": f"cinematic documentary movie poster background about {niche}",
        "kicker": name.upper(),
        "description": (
            f"Welcome to {name}.\n\n"
            f"Every week, we turn real research and fascinating stories about {niche} into cinematic 8–12 minute documentaries "
            "plus fast daily Shorts.\n\n"
            f"🔔 Subscribe to {name} so you never miss an episode!"
        ),
        "tags": [name.lower(), "channel trailer", niche.lower(), "documentary"],
        "scenes": [
            {
                "narration": f"Some of the most fascinating real stories about {niche} are rarely told the right way.",
                "prompt": f"Dramatic widescreen 16:9 opening documentary scene representing {niche}, volumetric lighting",
                "callout_big": "",
                "callout_sub": "",
            },
            {
                "narration": f"Here on {name}, we turn real research and deep insights into cinematic documentaries every single week.",
                "prompt": f"Editorial widescreen 16:9 visual storytelling scene about {niche}, crisp depth of field",
                "callout_big": "EVERY WEEK",
                "callout_sub": "DOCUMENTARIES + DAILY SHORTS",
            },
            {
                "narration": f"If you love clear, visual storytelling without filler, subscribe now and join {name}.",
                "prompt": f"Inspiring wide cinematic closing shot representing {niche}, warm golden rim light",
                "callout_big": name.upper()[:18],
                "callout_sub": "SUBSCRIBE NOW",
            },
        ],
    }


def build_channel_trailer(lang: str = "pt-BR") -> dict:
    spec = build_dynamic_trailer_spec(lang)
    date_str = datetime.now().strftime("%Y-%m-%d_%H%M")
    out_dir = BASE_DIR / "output" / f"{date_str}_{spec['slug']}" / lang
    work_dir = out_dir / "_work"
    out_dir.mkdir(parents=True, exist_ok=True)
    work_dir.mkdir(parents=True, exist_ok=True)

    clips: List[Path] = []
    used_urls = set()
    fps = 30

    for idx, sc in enumerate(spec["scenes"]):
        wav_mp3 = work_dir / f"s{idx:02d}.mp3"
        dur, _ = synthesize_scene(sc["narration"], wav_mp3, lang=lang)
        vid_silent = work_dir / f"s{idx:02d}_silent.mp4"
        clip_out = work_dir / f"s{idx:02d}_clip.mp4"

        img_path = generate_pollinations_image(
            scene_prompt=sc["prompt"],
            dest_path=work_dir / f"s{idx:02d}_ai.jpg",
            width=1280,
            height=720,
            model="flux",
            seed=700 + idx * 17,
            use_style_bible=True,
        )
        if not img_path:
            img_path, _ = fetch_visual_asset(sc["prompt"], work_dir, f"s{idx:02d}_fb", used_urls=used_urls, prefer_image=True)

        render_living_imax_scene(
            img_path=img_path,
            duration=dur,
            output_mp4=vid_silent,
            fps=fps,
            zoom_in=(idx % 2 == 0),
            callout_big=sc.get("callout_big", ""),
            callout_sub=sc.get("callout_sub", ""),
            callout_start=0.6,
            seed=100 + idx,
        )
        _run_ffmpeg([
            "-i", str(vid_silent), "-i", str(wav_mp3),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            "-shortest", str(clip_out),
        ])
        clips.append(clip_out)

    try:
        clips.append(ensure_channel_intro(lang=lang, width=1920, height=1080, fps=fps))
    except Exception as exc:
        print(f"[trailer] Aviso vinheta: {exc}", flush=True)

    concat_txt = work_dir / "concat.txt"
    concat_txt.write_text("\n".join(f"file '{c.resolve().as_posix()}'" for c in clips), encoding="utf-8")
    merged = work_dir / "merged.mp4"
    _run_ffmpeg(["-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", str(merged)])

    final_mp4 = out_dir / f"{spec['slug']}.mp4"
    music_pack = ensure_music_pack()
    bg_music = music_pack.get("wonder") or music_pack.get("mystery")
    if bg_music and Path(bg_music).exists():
        _run_ffmpeg([
            "-i", str(merged), "-stream_loop", "-1", "-i", str(bg_music),
            "-filter_complex", "[1:a]volume=0.14[bg];[0:a][bg]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[aout]",
            "-map", "0:v:0", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            "-movflags", "+faststart", str(final_mp4),
        ])
    else:
        _run_ffmpeg(["-i", str(merged), "-c", "copy", "-movflags", "+faststart", str(final_mp4)])

    thumb_jpg = generate_thumbnail(
        title_text=spec["thumbnail_text"],
        visual_query=spec["thumbnail_query"],
        output_jpg=out_dir / f"{spec['slug']}_thumbnail.jpg",
        work_dir=work_dir,
        kicker=spec["kicker"],
    )

    studio_txt = out_dir / "COPIAR_E_COLAR_STUDIO.txt"
    studio_txt.write_text(
        f"TÍTULO:\n{spec['title']}\n\nDESCRIÇÃO:\n{spec['description']}\n\nTAGS:\n{', '.join(spec['tags'])}\n",
        encoding="utf-8",
    )
    print(f"[trailer][{lang}] Pronto: {final_mp4}")
    return {"video": str(final_mp4), "thumbnail": str(thumb_jpg), "studio_txt": str(studio_txt)}


def main():
    parser = argparse.ArgumentParser(description="Gera Trailer Oficial do Canal")
    parser.add_argument("--langs", nargs="+", default=["pt-BR"], choices=["pt-BR", "en-US"])
    args = parser.parse_args()
    for lg in args.langs:
        build_channel_trailer(lang=lg)


if __name__ == "__main__":
    main()
