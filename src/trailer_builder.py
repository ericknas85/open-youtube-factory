"""
Gerador de Trailers Oficiais dos Canais — Padrão v7.0 (Potencial Máximo):
- Arte Autoral IMAX Viva (FLUX 1.1 Pro na abertura + FLUX nas cenas + Parallax 3D + Poeira Cósmica)
- Números Gigantes Discovery sincronizados + Buraco Negro 3D com anéis passando na frente
- Suas trilhas instrumentais reais (assets/music/real/) + Spotify Pedalboard + Sidechain Music Ducking
- Vinheta Oficial v2.0 no encerramento + Thumbnail FLUX 1.1 Pro + COPIAR_E_COLAR_STUDIO.txt
"""

import argparse
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List

from src.config import BASE_DIR, load_config
from src.intro_builder import ensure_channel_intro
from src.media_fetcher import fetch_visual_asset, generate_pollinations_image
from src.music_director import ensure_music_pack
from src.native_motion import render_blackhole_motion, render_living_imax_scene
from src.sfx import ensure_sfx_pack
from src.thumbnail import generate_thumbnail
from src.tts import get_audio_duration, synthesize_scene
from src.video_builder import _run_ffmpeg


TRAILER_SCRIPTS: Dict[str, dict] = {
    "pt-BR": {
        "slug": "trailer-horizonte-cosmico",
        "title": "Bem-vindo ao Horizonte Cósmico — Trailer Oficial do Canal",
        "thumbnail_text": "ALÉM DO HORIZONTE",
        "thumbnail_query": "james webb deep space nebula glowing golden event horizon black hole",
        "kicker": "HORIZONTE CÓSMICO",
        "description": (
            "Bem-vindo ao Horizonte Cósmico.\n\n"
            "Toda semana, transformamos descobertas reais do Telescópio James Webb, dados oficiais da NASA e da ESA "
            "e os maiores mistérios da astrofísica em documentários cinematográficos de 10 minutos — além de Shorts "
            "rápidos no dia a dia com os enigmas que desafiam a física atual.\n\n"
            "🔔 Inscreva-se para explorar buracos negros, exoplanetas, matéria escura e o universo profundo toda semana.\n\n"
            "#espaco #astronomia #ciencia #universo #horizontecosmico"
        ),
        "tags": [
            "horizonte cósmico", "trailer do canal", "astronomia", "espaço",
            "ciência", "telescópio james webb", "buracos negros", "documentário científico",
        ],
        "scenes": [
            {
                "kind": "imax_live",
                "model": "black-forest-labs/flux.1.1-pro",
                "narration": "O universo observável guarda mistérios que desafiam tudo o que achávamos saber sobre a realidade.",
                "prompt": "Epic widescreen 16:9 view of the golden mirrors of the James Webb Space Telescope floating in deep cosmos staring at glowing ancient red galaxies",
                "callout_big": "",
                "callout_sub": "",
            },
            {
                "kind": "imax_live",
                "model": "flux",
                "narration": "A cada semana, telescópios como o James Webb revelam galáxias impossíveis, estrelas buraco negro e mundos que não deveriam existir.",
                "prompt": "Colossal blazing red supergiant star with a glowing golden black hole accretion disk inside its core surrounded by ancient deep space filaments, widescreen 16:9",
                "callout_big": "CIÊNCIA REAL",
                "callout_sub": "JAMES WEBB • NASA • ESA",
            },
            {
                "kind": "motion_blackhole",
                "narration": "Aqui no Horizonte Cósmico, nós transformamos descobertas reais da astrofísica em documentários cinematográficos de oito a doze minutos.",
                "title": "DOCUMENTÁRIOS DE 8 A 12 MINUTOS",
            },
            {
                "kind": "imax_live",
                "model": "flux",
                "narration": "Sem exageros e sem ficção: mergulhe toda semana em buracos negros, matéria escura, exoplanetas e os maiores enigmas do cosmos.",
                "prompt": "Dramatic alien ocean exoplanet orbiting a glowing binary star system with aurora rings in deep obsidian space, cinematic Interstellar style, widescreen 16:9",
                "callout_big": "TODA SEMANA",
                "callout_sub": "DOCUMENTÁRIOS + SHORTS DIÁRIOS",
            },
            {
                "kind": "imax_live",
                "model": "flux",
                "narration": "Se você olha para o céu noturno e quer entender o que realmente existe além do que podemos ver, inscreva-se agora e venha explorar o Horizonte Cósmico.",
                "prompt": "Breathtaking sunrise over the curved horizon of Earth seen from deep orbit with a golden atmospheric glow and the Milky Way rising behind, widescreen 16:9",
                "callout_big": "",
                "callout_sub": "",
            },
        ],
    },
    "en-US": {
        "slug": "trailer-cosmic-horizon",
        "title": "Welcome to Cosmic Horizon — Official Channel Trailer",
        "thumbnail_text": "BEYOND THE HORIZON",
        "thumbnail_query": "james webb deep space nebula glowing golden event horizon black hole",
        "kicker": "COSMIC HORIZON",
        "description": (
            "Welcome to Cosmic Horizon.\n\n"
            "Every week, we turn real James Webb Space Telescope discoveries, official NASA and ESA data, "
            "and the deepest paradoxes in astrophysics into cinematic 10-minute documentaries — plus fast daily Shorts "
            "exploring the discoveries rewriting modern physics.\n\n"
            "🔔 Subscribe to explore black holes, exoplanets, dark matter, and deep space every week.\n\n"
            "#space #astronomy #science #universe #cosmichorizon"
        ),
        "tags": [
            "cosmic horizon", "channel trailer", "astronomy", "space documentary",
            "science", "james webb telescope", "black holes", "astrophysics",
        ],
        "scenes": [
            {
                "kind": "imax_live",
                "model": "black-forest-labs/flux.1.1-pro",
                "narration": "The observable universe holds mysteries that challenge everything we thought we knew about reality.",
                "prompt": "Epic widescreen 16:9 view of the golden mirrors of the James Webb Space Telescope floating in deep cosmos staring at glowing ancient red galaxies",
                "callout_big": "",
                "callout_sub": "",
            },
            {
                "kind": "imax_live",
                "model": "flux",
                "narration": "Every week, telescopes like James Webb uncover impossible galaxies, black hole stars, and worlds that should not exist.",
                "prompt": "Colossal blazing red supergiant star with a glowing golden black hole accretion disk inside its core surrounded by ancient deep space filaments, widescreen 16:9",
                "callout_big": "REAL SCIENCE",
                "callout_sub": "JAMES WEBB • NASA • ESA",
            },
            {
                "kind": "motion_blackhole",
                "narration": "Here on Cosmic Horizon, we turn real astrophysics breakthroughs into cinematic eight to twelve minute documentaries.",
                "title": "8 TO 12 MINUTE DOCUMENTARIES",
            },
            {
                "kind": "imax_live",
                "model": "flux",
                "narration": "No hype and no fiction: dive every week into black holes, dark matter, alien exoplanets, and the deepest paradoxes of deep space.",
                "prompt": "Dramatic alien ocean exoplanet orbiting a glowing binary star system with aurora rings in deep obsidian space, cinematic Interstellar style, widescreen 16:9",
                "callout_big": "EVERY WEEK",
                "callout_sub": "DOCUMENTARIES + DAILY SHORTS",
            },
            {
                "kind": "imax_live",
                "model": "flux",
                "narration": "If you look up at the night sky and want to understand what truly lies beyond what we can see, subscribe now and explore Cosmic Horizon.",
                "prompt": "Breathtaking sunrise over the curved horizon of Earth seen from deep orbit with a golden atmospheric glow and the Milky Way rising behind, widescreen 16:9",
                "callout_big": "",
                "callout_sub": "",
            },
        ],
    },
}


def build_channel_trailer(lang: str = "pt-BR") -> dict:
    if lang not in TRAILER_SCRIPTS:
        raise ValueError(f"Idioma não suportado para trailer: {lang}")

    cfg = load_config()
    vcfg = cfg["video"]
    width, height = vcfg["long_resolution"]
    fps = int(vcfg["fps"])
    bg_vol = float(vcfg["bg_music_volume"])

    spec = TRAILER_SCRIPTS[lang]
    date_str = datetime.now().strftime("%Y-%m-%d_%H%M")
    out_dir = BASE_DIR / "output" / f"{date_str}_{spec['slug']}_v7" / lang
    work_dir = out_dir / "_work"
    work_dir.mkdir(parents=True, exist_ok=True)

    music_pack = ensure_music_pack()
    sfx_pack = ensure_sfx_pack()
    used_urls = set()
    scene_clips: List[Path] = []
    ping_times: List[float] = []
    elapsed = 0.0
    scenes = spec["scenes"]

    print(f"\n================ [{lang}] TRAILER OFICIAL v7.0 (POTENCIAL MÁXIMO) ================")
    for idx, sc in enumerate(scenes):
        aud_path = work_dir / f"voice_{idx:02d}.mp3"
        dur, _ = synthesize_scene(sc["narration"], aud_path, lang=lang)
        scene_dur = max(4.2, dur + 0.25)

        vis_path = work_dir / f"vis_{idx:02d}.mp4"
        if sc["kind"] == "motion_blackhole":
            render_blackhole_motion(duration=scene_dur, output_mp4=vis_path, title=sc.get("title", ""), fps=fps)
            ping_times.append(elapsed + 0.8)
        else:
            img_path = work_dir / "assets" / f"imax_{idx:02d}.jpg"
            gen = generate_pollinations_image(
                scene_prompt=sc["prompt"],
                dest_path=img_path,
                width=1280,
                height=736,
                model=sc.get("model", "flux"),
                seed=700 + idx * 29,
                use_style_bible=True,
            )
            if not gen:
                img_path, _ = fetch_visual_asset("james webb deep space nebula", work_dir / "assets", f"fb_{idx}", "landscape", used_urls, prefer_image=True)
            render_living_imax_scene(
                img_path=img_path,
                duration=scene_dur,
                output_mp4=vis_path,
                scene_idx=idx,
                callout_big=sc.get("callout_big", ""),
                callout_sub=sc.get("callout_sub", ""),
                callout_start=0.8,
                fps=fps,
            )
            if sc.get("callout_big"):
                ping_times.append(elapsed + 0.8)

        clip_out = work_dir / f"clip_{idx:02d}.mp4"
        fade_out_st = max(0.4, scene_dur - 0.30)
        _run_ffmpeg([
            "-i", str(vis_path),
            "-i", str(aud_path),
            "-vf", f"fade=t=in:st=0:d=0.30,fade=t=out:st={fade_out_st:.2f}:d=0.30",
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-r", str(fps),
            "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k",
            "-shortest", str(clip_out),
        ])
        scene_clips.append(clip_out)
        elapsed += scene_dur
        print(f"  -> Cena {idx + 1}/{len(scenes)} concluída ({scene_dur:.1f}s | {sc['kind']})", flush=True)

    # Fecha com a Vinheta Oficial v2.0 (3.4s)
    intro_mp4 = ensure_channel_intro(lang=lang, width=width, height=height, fps=fps)
    intro_dur = get_audio_duration(intro_mp4)
    scene_clips.append(intro_mp4)
    elapsed += intro_dur
    print(f"  -> Vinheta oficial v2.0 adicionada no encerramento ({intro_dur:.1f}s)", flush=True)

    # Concatena tudo em 48kHz stereo
    concat_txt = work_dir / "concat.txt"
    concat_txt.write_text("".join(f"file '{c.resolve().as_posix()}'\n" for c in scene_clips), encoding="utf-8")
    raw_concat = work_dir / "raw_concat.mp4"
    _run_ffmpeg(["-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(raw_concat)])

    # Mixagem final com trilha real (wonder) + Sidechain Music Ducking + Boom + Data Pings + -14 LUFS
    output_mp4 = out_dir / f"{spec['slug']}.mp4"
    ff_args = [
        "-i", str(raw_concat),
        "-stream_loop", "-1", "-i", str(music_pack["wonder"]),
        "-i", str(sfx_pack["boom"]),
    ]
    fc = [
        "[0:a]asplit=2[voice][voice_sc]",
        f"[1:a]volume={bg_vol * 1.5:.3f}[bgm_raw]",
        "[bgm_raw][voice_sc]sidechaincompress=threshold=0.025:ratio=6:attack=40:release=420[bgm]",
        "[2:a]volume=0.26[boom]",
    ]
    mix_lbls = ["[voice]", "[bgm]", "[boom]"]
    in_idx = 3
    for p_i, pt in enumerate(ping_times[:4]):
        ff_args += ["-i", str(music_pack["data_ping"])]
        d_ms = max(0, int(round(pt * 1000)))
        fc.append(f"[{in_idx}:a]volume=0.22,adelay={d_ms}|{d_ms}[ping{p_i}]")
        mix_lbls.append(f"[ping{p_i}]")
        in_idx += 1

    audio_fc = (
        ";".join(fc)
        + f";{''.join(mix_lbls)}amix=inputs={len(mix_lbls)}:duration=first:dropout_transition=2:normalize=0,"
        + "loudnorm=I=-14:TP=-1.5:LRA=11[aout]"
    )
    _run_ffmpeg(
        ff_args
        + [
            "-filter_complex", audio_fc,
            "-map", "0:v:0", "-map", "[aout]",
            "-c:v", "copy", "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k",
            "-movflags", "+faststart", "-shortest",
            str(output_mp4),
        ]
    )

    # Thumbnail dedicada em FLUX 1.1 Pro
    thumb_jpg = generate_thumbnail(
        title_text=spec["thumbnail_text"],
        visual_query=spec["thumbnail_query"],
        output_jpg=out_dir / f"{spec['slug']}_thumbnail.jpg",
        work_dir=work_dir,
        kicker=spec["kicker"],
    )

    # Gera COPIAR_E_COLAR_STUDIO.txt pronto para subir no YouTube Studio
    studio_txt = "\n".join([
        f"================ TRAILER OFICIAL [{lang}] ================",
        f"ARQUIVO: {output_mp4}",
        f"THUMBNAIL: {thumb_jpg}",
        f"TÍTULO: {spec['title']}",
        "",
        "DESCRIÇÃO:",
        spec["description"],
        "",
        "TAGS:",
        ", ".join(spec["tags"]),
    ])
    (out_dir / "COPIAR_E_COLAR_STUDIO.txt").write_text(studio_txt, encoding="utf-8")

    meta = {
        "lang": lang,
        "title": spec["title"],
        "description": spec["description"],
        "tags": spec["tags"],
        "duration_seconds": round(elapsed, 2),
        "video_path": str(output_mp4),
        "thumbnail_path": str(thumb_jpg),
    }
    (out_dir / "metadata.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[{lang}] Trailer v7.0 concluído ({elapsed:.1f}s): {output_mp4}")
    return meta


def main():
    parser = argparse.ArgumentParser(description="Gera Trailer Oficial v7.0 do Canal (PT-BR / EN-US)")
    parser.add_argument("--langs", nargs="+", default=["pt-BR", "en-US"], choices=["pt-BR", "en-US"])
    args = parser.parse_args()
    results = [build_channel_trailer(lang) for lang in args.langs]
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
