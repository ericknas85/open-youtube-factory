"""
Piloto v5.0 — Estilo Discovery / History Channel (~75s):
Demonstra as 5 camadas de variedade visual e sonora trabalhando juntas:
  1. Arte IMAX Viva (FLUX / FLUX 1.1 Pro + poeira cósmica em paralaxe + Números Gigantes Discovery)
  2. B-Roll Real em Movimento (curado pelo Diretor de Arte IA)
  3. Motion Graphics Científicos Nativos (Title Card de Ato, Linha do Tempo, Comparação de Escala, Disco de Acreção)
  4. Ritmo ágil (~6–8s por plano, nunca repetindo o mesmo tipo de plano seguido)
  5. Trilha Sonora em 3 Humores (mystery -> tension -> wonder) + Spotify Pedalboard + Sidechain Ducking
"""

import json
from datetime import datetime
from pathlib import Path
from typing import List

from src.config import BASE_DIR
from src.intro_builder import ensure_channel_intro
from src.media_fetcher import fetch_visual_asset, generate_pollinations_image
from src.music_director import ensure_music_pack
from src.native_motion import (
    render_act_title_card,
    render_blackhole_motion,
    render_living_imax_scene,
    render_scale_motion,
    render_timeline_motion,
)
from src.sfx import ensure_sfx_pack
from src.tts import get_audio_duration, synthesize_scene
from src.video_builder import _render_visual_take, _run_ffmpeg


PILOT_SCENES = [
    {
        "kind": "imax_live",
        "model": "black-forest-labs/flux.1.1-pro",
        "narration": "Quatrocentos milhões de anos após o Big Bang, o telescópio James Webb flagrou objetos vermelhos que simplesmente não deveriam existir.",
        "prompt": "The golden hexagonal mirrors of the James Webb Space Telescope floating in deep dark cosmos, staring into eerie glowing ruby-red primordial galaxies, widescreen 16:9",
        "callout_big": "",
        "callout_sub": "",
        "mood": "mystery",
    },
    # Após Cena 1 entra: Vinheta v2.0 (3.4s) + Title Card ATO I (2.6s)
    {
        "kind": "broll_video",
        "narration": "Pelas leis da astrofísica, o universo jovem era rápido demais e disperso demais para construir gigantes desse porte.",
        "query": "deep space galaxy stars universe",
        "callout_big": "400 MILHÕES",
        "callout_sub": "DE ANOS APÓS O BIG BANG",
        "mood": "mystery",
    },
    {
        "kind": "motion_timeline",
        "narration": "Na linha do tempo cósmica, isso equivale a encontrar um arranha-céu inteiro pronto poucos minutos depois de o cimento secar.",
        "mood": "mystery",
    },
    {
        "kind": "imax_live",
        "model": "flux",
        "narration": "Mas quando os astrônomos analisaram a luz infravermelha desses pontos, veio o choque: eles brilhavam com uma energia absurda.",
        "prompt": "Deep space infrared view of mysterious blazing crimson luminous dots suspended inside dark primordial cosmic filaments, dramatic volumetric light, widescreen 16:9",
        "callout_big": "",
        "callout_sub": "",
        "mood": "tension",
    },
    {
        "kind": "motion_scale",
        "narration": "A nova hipótese desafia a imaginação: não seriam galáxias, mas estrelas colossais com até dez milhões de vezes a massa do Sol.",
        "mood": "tension",
    },
    {
        "kind": "imax_live",
        "model": "flux",
        "narration": "E o motor escondido no centro de cada uma delas seria o objeto mais extremo da natureza: um buraco negro devorando a estrela por dentro.",
        "prompt": "Dramatic cross-section cosmic view of a colossal red supergiant star revealing a blazing black hole with a glowing golden accretion disk devouring matter inside its core, widescreen 16:9",
        "callout_big": "BURACO NEGRO",
        "callout_sub": "ESCONDIDO NO NÚCLEO",
        "mood": "tension",
    },
    {
        "kind": "motion_blackhole",
        "narration": "Enquanto o horizonte de eventos engole o gás estelar em velocidade relativística, o casulo inteiro acende como um farol vermelho visível do outro lado do cosmos.",
        "mood": "wonder",
    },
    {
        "kind": "imax_live",
        "model": "flux",
        "narration": "Mas como um buraco negro nasce antes mesmo da primeira galáxia existir? A resposta está prestes a reescrever a origem do universo.",
        "prompt": "Wide epic view of a newborn supermassive black hole anchoring the bright golden heart of a forming spiral galaxy across the deep dark universe, awe-inspiring finale, widescreen 16:9",
        "callout_big": "",
        "callout_sub": "",
        "mood": "wonder",
    },
]


def build_pilot_v5() -> dict:
    date_str = datetime.now().strftime("%Y-%m-%d_%H%M")
    out_dir = BASE_DIR / "output" / f"{date_str}_piloto_v5_discovery" / "pt-BR"
    work_dir = out_dir / "_work"
    work_dir.mkdir(parents=True, exist_ok=True)

    music_pack = ensure_music_pack()
    sfx_pack = ensure_sfx_pack()
    used_urls = set()
    fps = 30

    clips: List[Path] = []
    ping_times: List[float] = []
    mood_segments: List[tuple] = []  # (mood_key, duration)
    elapsed = 0.0

    print("\n================ PILOTO v5.0 (ESTILO DISCOVERY / HISTORY) ================")
    for idx, sc in enumerate(PILOT_SCENES):
        # 1. Voz masterizada com Spotify Pedalboard
        aud_path = work_dir / f"voice_{idx:02d}.mp3"
        dur, _ = synthesize_scene(sc["narration"], aud_path, lang="pt-BR")
        scene_dur = max(4.2, dur + 0.25)

        vis_path = work_dir / f"vis_{idx:02d}.mp4"
        kind = sc["kind"]

        if kind == "imax_live":
            img_path = work_dir / "assets" / f"imax_{idx:02d}.jpg"
            gen = generate_pollinations_image(
                scene_prompt=sc["prompt"],
                dest_path=img_path,
                width=1280,
                height=736,
                model=sc.get("model", "flux"),
                seed=500 + idx * 23,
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
                fps=fps,
            )
            if sc.get("callout_big"):
                ping_times.append(elapsed + 0.72)

        elif kind == "broll_video":
            asset_path, asset_type = fetch_visual_asset(
                query=sc["query"],
                dest_dir=work_dir / "assets",
                base_name=f"broll_{idx:02d}",
                orientation="landscape",
                used_urls=used_urls,
                prefer_image=False,
            )
            if asset_type == "video":
                _render_visual_take(
                    asset_path=asset_path,
                    asset_type="video",
                    take_duration=scene_dur,
                    output_video_only=vis_path,
                    width=1920,
                    height=1080,
                    fps=fps,
                    take_index=idx,
                    overlay_vf="",
                )
            else:
                render_living_imax_scene(
                    img_path=asset_path,
                    duration=scene_dur,
                    output_mp4=vis_path,
                    scene_idx=idx,
                    callout_big=sc.get("callout_big", ""),
                    callout_sub=sc.get("callout_sub", ""),
                    fps=fps,
                )
            if sc.get("callout_big"):
                ping_times.append(elapsed + 0.72)

        elif kind == "motion_timeline":
            render_timeline_motion(duration=scene_dur, output_mp4=vis_path, fps=fps)
            ping_times.append(elapsed + 0.9)

        elif kind == "motion_scale":
            render_scale_motion(duration=scene_dur, output_mp4=vis_path, fps=fps)
            ping_times.append(elapsed + 0.9)

        elif kind == "motion_blackhole":
            render_blackhole_motion(duration=scene_dur, output_mp4=vis_path, fps=fps)

        # Combina vídeo + narração em 48kHz stereo com micro-fade cinematográfico de 0.30s nas pontas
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
        clips.append(clip_out)
        mood_segments.append((sc["mood"], scene_dur))
        elapsed += scene_dur
        print(f"  -> Cena {idx + 1}/{len(PILOT_SCENES)} concluída ({scene_dur:.1f}s | {kind} | mood:{sc['mood']})", flush=True)

        # Após Cena 1 (Cold Open): insere Vinheta v2.0 (3.4s) + Title Card ATO I (2.6s)
        if idx == 0:
            intro_mp4 = ensure_channel_intro(lang="pt-BR", width=1920, height=1080, fps=fps)
            intro_dur = get_audio_duration(intro_mp4)
            clips.append(intro_mp4)
            mood_segments.append(("mystery", intro_dur))
            elapsed += intro_dur
            print(f"  -> Vinheta Oficial v2.0 inserida ({intro_dur:.1f}s)", flush=True)

            act_card = work_dir / "act_card_01.mp4"
            render_act_title_card(
                act_label="ATO I",
                title="OS PONTOS IMPOSSÍVEIS",
                output_mp4=act_card,
                work_dir=work_dir,
                duration=2.6,
                fps=fps,
            )
            clips.append(act_card)
            mood_segments.append(("mystery", 2.6))
            elapsed += 2.6
            print("  -> Title Card ATO I inserido (2.6s)", flush=True)

    # Concatena todos os segmentos (todos 1920x1080 30fps + AAC 48kHz stereo!)
    concat_txt = work_dir / "concat.txt"
    concat_txt.write_text("".join(f"file '{c.resolve().as_posix()}'\n" for c in clips), encoding="utf-8")
    raw_concat = work_dir / "raw_concat.mp4"
    _run_ffmpeg(["-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(raw_concat)])

    # Monta trilha musical dinâmica em 3 humores (mystery -> tension -> wonder) com crossfade suave!
    # Agrupa durações contíguas por mood
    grouped = []
    for m, d in mood_segments:
        if grouped and grouped[-1][0] == m:
            grouped[-1] = (m, grouped[-1][1] + d)
        else:
            grouped.append((m, d))

    bgm_full = work_dir / "bgm_dynamic.wav"
    b_in = []
    b_fc = []
    b_lbls = []
    for i, (m, d) in enumerate(grouped):
        b_in += ["-stream_loop", "-1", "-t", f"{d:.2f}", "-i", str(music_pack[m])]
        b_fc.append(f"[{i}:a]afade=t=in:st=0:d=1.2,afade=t=out:st={max(0.5, d - 1.2):.2f}:d=1.2[m{i}]")
        b_lbls.append(f"[m{i}]")
    b_fc.append(f"{''.join(b_lbls)}concat=n={len(grouped)}:v=0:a=1[bgmall]")
    _run_ffmpeg(b_in + ["-filter_complex", ";".join(b_fc), "-map", "[bgmall]", "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", str(bgm_full)])

    # Mixagem final: Voz + Sidechain Music Ducking + Boom inicial + Data Pings sincronizados + -14 LUFS
    output_mp4 = out_dir / "piloto_v5_discovery.mp4"
    ff_args = [
        "-i", str(raw_concat),
        "-i", str(bgm_full),
        "-i", str(sfx_pack["boom"]),
    ]
    fc = [
        "[0:a]asplit=2[voice][voice_sc]",
        "[1:a]volume=0.22[bgm_raw]",
        "[bgm_raw][voice_sc]sidechaincompress=threshold=0.025:ratio=6:attack=40:release=450[bgm]",
        "[2:a]volume=0.26[boom]",
    ]
    mix_lbls = ["[voice]", "[bgm]", "[boom]"]

    in_idx = 3
    for p_i, pt in enumerate(ping_times[:6]):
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

    res = {
        "video_path": str(output_mp4),
        "duration_seconds": round(elapsed, 2),
        "moods_used": [g[0] for g in grouped],
        "data_pings": len(ping_times),
    }
    print("\n[OK] PILOTO v5.0 CONCLUÍDO!")
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return res


if __name__ == "__main__":
    build_pilot_v5()
