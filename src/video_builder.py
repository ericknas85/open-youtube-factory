import subprocess
from pathlib import Path
from typing import List, Optional, Set, Tuple

_QSV_AVAILABLE: Optional[bool] = None


def _has_qsv() -> bool:
    """Detecta uma única vez se o Intel QuickSync (h264_qsv) funciona neste hardware."""
    global _QSV_AVAILABLE
    if _QSV_AVAILABLE is None:
        try:
            r = subprocess.run(
                ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=black:s=320x180:d=0.2",
                 "-c:v", "h264_qsv", "-f", "null", "-"],
                capture_output=True, timeout=8,
            )
            _QSV_AVAILABLE = (r.returncode == 0)
            if _QSV_AVAILABLE:
                print("[video_builder] Aceleração GPU Intel QuickSync (h264_qsv) ATIVADA!")
        except Exception:
            _QSV_AVAILABLE = False
    return _QSV_AVAILABLE


def _venc_args(crf: int = 20) -> List[str]:
    """Retorna flags de encoder H.264 usando Intel QuickSync (GPU) com fallback automático para CPU."""
    if _has_qsv():
        return ["-c:v", "h264_qsv", "-preset", "veryfast", "-global_quality", str(crf)]
    return ["-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf)]

from src.config import BASE_DIR, load_config
from src.intro_builder import ensure_channel_intro
from src.media_fetcher import fetch_visual_asset, generate_pollinations_image
from src.music_director import ensure_music_pack
from src.native_motion import (
    render_act_title_card,
    render_blackhole_motion,
    render_living_imax_scene,
    render_radar_motion,
    render_scale_motion,
    render_spacetime_motion,
    render_thermal_motion,
    render_timeline_motion,
)
from src.sfx import ensure_sfx_pack
from src.tts import build_dynamic_ass_subtitles, get_audio_duration, synthesize_scene
from src.v8_director import SUPPORTED_LAYERS as V8_LAYERS, render_v8_layer


def _run_ffmpeg(args: List[str], timeout_sec: int = 180) -> None:
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"] + args
    subprocess.run(cmd, check=True, timeout=timeout_sec)


def ensure_ambient_music() -> Path:
    """
    Retorna uma trilha MP3 de assets/music/.
    Se a pasta estiver vazia, sintetiza um ambient space drone 100% livre de direitos via FFmpeg.
    """
    music_dir = BASE_DIR / "assets" / "music"
    music_dir.mkdir(parents=True, exist_ok=True)
    existing = list(music_dir.glob("*.mp3")) + list(music_dir.glob("*.wav"))
    if existing:
        return existing[0]

    generated = music_dir / "cosmic_ambient_drone.mp3"
    # Drone espacial suave (acorde grave atmosférico com filtro passa-baixa)
    _run_ffmpeg(
        [
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=55:duration=120",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=82.41:duration=120",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=110:duration=120",
            "-f",
            "lavfi",
            "-i",
            "anoisesrc=color=pink:amplitude=0.015:duration=120",
            "-filter_complex",
            (
                "[0:a]volume=0.28[a0];"
                "[1:a]volume=0.18[a1];"
                "[2:a]volume=0.12[a2];"
                "[3:a]lowpass=f=320,volume=0.35[a3];"
                "[a0][a1][a2][a3]amix=inputs=4:normalize=0,"
                "lowpass=f=420,afade=t=in:st=0:d=3,afade=t=out:st=117:d=3[out]"
            ),
            "-map",
            "[out]",
            "-b:a",
            "128k",
            str(generated),
        ]
    )
    return generated


def _escape_drawtext(text: str) -> str:
    return (
        text.replace("\\", "\\\\")
        .replace(":", "\\:")
        .replace("'", "\\'")
        .replace("%", "\\%")
        .strip()
    )


def _render_visual_take(
    asset_path: Path,
    asset_type: str,
    take_duration: float,
    output_video_only: Path,
    width: int,
    height: int,
    fps: int,
    take_index: int,
    overlay_vf: str = "",
) -> Path:
    """Renderiza um único take visual (sem áudio) de ~7-9s com movimento de câmera e color grading."""
    total_frames = max(int(round(take_duration * fps)), fps)
    cinema_grade = "eq=contrast=1.06:saturation=1.08:brightness=-0.02,vignette=angle=PI/5"

    if asset_type == "image":
        if take_index % 2 == 0:
            z_expr = "min(zoom+0.0011,1.16)"
        else:
            z_expr = "if(lte(on,1),1.15,max(zoom-0.0011,1.0))"
        vf = (
            f"scale={width*2}:{height*2}:force_original_aspect_ratio=increase,"
            f"crop={width*2}:{height*2},"
            f"zoompan=z='{z_expr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={total_frames}:s={width}x{height}:fps={fps},"
            f"{cinema_grade}{overlay_vf},format=yuv420p"
        )
        _run_ffmpeg(
            [
                "-loop", "1", "-i", str(asset_path),
                "-vf", vf, "-an",
                *_venc_args(21),
                "-t", f"{take_duration:.3f}",
                str(output_video_only),
            ]
        )
    else:
        vf = (
            f"scale={width}:{height}:force_original_aspect_ratio=increase,"
            f"crop={width}:{height},"
            f"fps={fps},{cinema_grade}{overlay_vf},format=yuv420p"
        )
        _run_ffmpeg(
            [
                "-stream_loop", "-1", "-i", str(asset_path),
                "-vf", vf, "-an",
                *_venc_args(21),
                "-t", f"{take_duration:.3f}",
                str(output_video_only),
            ]
        )
    return output_video_only


def _render_scene_multitake(
    visual_query: str,
    audio_path: Path,
    duration: float,
    output_clip: Path,
    work_dir: Path,
    width: int,
    height: int,
    fps: int,
    scene_index: int,
    orientation: str,
    used_urls: Set[str],
    chapter_title: str = "",
    data_label: str = "",
    progress_start: float = 0.0,
    progress_end: float = 0.0,
    is_short: bool = False,
    motion_type: str = "",
    motion_title: str = "",
    motion_subtitle: str = "",
    callout_start: float = 0.7,
    episode_cache_dir: Optional[Path] = None,
    cache_prefix: str = "long",
    visual_layer: Optional[dict] = None,
    primary_accent: str = "#F5D58E",
    secondary_accent: str = "#38BDF8",
) -> Tuple[Path, int]:
    """
    Motor v3.0 Multi-Take Cinematográfico:
    - Tela 100% limpa (zero caixinhas genéricas de capítulo ou label!)
    - Intercala cenas científicas animadas originais (motion_scenes.py) + fotos UHD NASA/JWST + vídeos curados
    - Transições suaves xfade=fade (0.45s) entre takes sob narração contínua em 48kHz stereo
    """
    if is_short or duration <= 11.5:
        num_takes = 1
    elif duration <= 20.0:
        num_takes = 2
    else:
        num_takes = 3

    xfade_dur = 0.45 if num_takes > 1 else 0.0
    # Compensa sobreposição do xfade para o vídeo bater exato com a duração do áudio
    take_dur = (duration + xfade_dur * (num_takes - 1)) / num_takes

    cfg = load_config()
    use_autoral = bool(cfg.get("video", {}).get("use_autoral_ai_visuals", True))
    gen_w, gen_h = (768, 1344) if is_short else (1280, 720)
    aspect_hint = "vertical 9:16 composition" if is_short else "widescreen 16:9 cinema composition"

    query_variants = [
        f"{visual_query}, {aspect_hint}",
        f"wide dramatic angle of {visual_query}, deep space scale, {aspect_hint}",
        f"close-up cosmic detail of {visual_query}, glowing plasma and starlight, {aspect_hint}",
    ]
    take_files: List[Path] = []

    for t_idx in range(num_takes):
        t_out = work_dir / f"s{scene_index:02d}_take_{t_idx}.mp4"

        # 0. Motor Híbrido v8.0 Universal (Diretor Visual Dinâmico — 7 camadas agnósticas de nicho)
        if (not is_short) and t_idx == 0 and isinstance(visual_layer, dict) and str(visual_layer.get("type", "")).lower() in V8_LAYERS:
            try:
                bg_img = None
                if episode_cache_dir is not None:
                    cached = sorted(episode_cache_dir.glob("*.jpg"))
                    if cached:
                        bg_img = cached[scene_index % len(cached)]
                render_v8_layer(
                    layer_spec=visual_layer,
                    duration=take_dur,
                    output_mp4=t_out,
                    bg_image_path=bg_img,
                    primary_hex=primary_accent,
                    secondary_hex=secondary_accent,
                    fps=fps,
                    encoder_args=_venc_args(20),
                )
                take_files.append(t_out)
                continue
            except Exception as exc:
                print(f"  -> Aviso v8_director ({visual_layer.get('type')}): {exc}", flush=True)

        # 1. 6 Gráficos Científicos Holográficos Nativos v7.0 (100% Python/FFmpeg, zero sobreposição, 3D real!)
        if (not is_short) and t_idx == 0 and motion_type in (
            "motion_timeline", "motion_scale", "motion_blackhole",
            "motion_spacetime", "motion_radar", "motion_thermal"
        ):
            try:
                if motion_type == "motion_timeline":
                    render_timeline_motion(duration=take_dur, output_mp4=t_out, title=motion_title or "LINHA DO TEMPO CÓSMICA", fps=fps)
                elif motion_type == "motion_scale":
                    render_scale_motion(duration=take_dur, output_mp4=t_out, title=motion_title or "COMPARAÇÃO DE ESCALA", fps=fps)
                elif motion_type == "motion_spacetime":
                    render_spacetime_motion(duration=take_dur, output_mp4=t_out, title=motion_title or "CURVATURA DO ESPAÇO-TEMPO", fps=fps)
                elif motion_type == "motion_radar":
                    render_radar_motion(duration=take_dur, output_mp4=t_out, title=motion_title or "VARREDURA DE RADAR CÓSMICO", fps=fps)
                elif motion_type == "motion_thermal":
                    render_thermal_motion(duration=take_dur, output_mp4=t_out, title=motion_title or "ESPECTRO TÉRMICO INFRAVERMELHO", fps=fps)
                else:
                    render_blackhole_motion(duration=take_dur, output_mp4=t_out, title=motion_title or "HORIZONTE DE EVENTOS E DISCO DE ACREÇÃO", fps=fps)
                take_files.append(t_out)
                continue
            except Exception as exc:
                print(f"  -> Aviso native_motion ({motion_type}): {exc}", flush=True)

        asset_path = None
        asset_type = "image"

        # 2. A cada 3 cenas no vídeo longo, intercala B-Roll real em movimento para quebrar a cadência (estilo Discovery!)
        want_broll = (not is_short) and (scene_index >= 2) and (scene_index % 3 == 2) and (t_idx == 0)
        if want_broll:
            b_path, b_type = fetch_visual_asset(
                query=visual_query,
                dest_dir=work_dir / "assets",
                base_name=f"s{scene_index:02d}_t{t_idx}_broll",
                orientation=orientation,
                used_urls=used_urls,
                prefer_image=False,
            )
            if b_type == "video":
                asset_path, asset_type = b_path, "video"

        # 3. Arte Autoral Cinema IMAX (Cache compartilhado PT<->EN -> Cloudflare FLUX Grátis -> Pollinations)
        if (not asset_path) and use_autoral:
            ai_img = work_dir / "assets" / f"s{scene_index:02d}_t{t_idx}_imax.jpg"
            ai_model = "black-forest-labs/flux.1.1-pro" if (scene_index == 0 and t_idx == 0) else "flux"
            shared_cache = (episode_cache_dir / f"{cache_prefix}_s{scene_index:02d}_t{t_idx}.jpg") if episode_cache_dir else None
            gen = generate_pollinations_image(
                scene_prompt=query_variants[t_idx % len(query_variants)],
                dest_path=ai_img,
                width=gen_w,
                height=gen_h,
                model=ai_model,
                seed=100 + scene_index * 31 + t_idx * 7,
                cache_path=shared_cache,
                use_style_bible=True,
            )
            if gen:
                asset_path, asset_type = gen, "image"

        # 4. Fallback automático para NASA UHD
        if not asset_path:
            asset_path, asset_type = fetch_visual_asset(
                query=visual_query,
                dest_dir=work_dir / "assets",
                base_name=f"s{scene_index:02d}_t{t_idx}",
                orientation=orientation,
                used_urls=used_urls,
                prefer_image=True,
            )

        # No vídeo longo com imagem: aplica Arte IMAX Viva v6.0 (Parallax 3D + Poeira Cósmica + Audio-Visual Lock!)
        if (not is_short) and asset_type == "image":
            callout_b = data_label if (t_idx == 0 and data_label) else ""
            render_living_imax_scene(
                img_path=asset_path,
                duration=take_dur,
                output_mp4=t_out,
                scene_idx=scene_index * 3 + t_idx,
                callout_big=callout_b,
                callout_sub="",
                callout_start=callout_start,
                fps=fps,
            )
            take_files.append(t_out)
            continue

        _render_visual_take(
            asset_path=asset_path,
            asset_type=asset_type,
            take_duration=take_dur,
            output_video_only=t_out,
            width=width,
            height=height,
            fps=fps,
            take_index=scene_index * 3 + t_idx,
            overlay_vf="",
        )
        take_files.append(t_out)

    # Junta os sub-takes com transição suave xfade (fim dos cortes secos!)
    if len(take_files) == 1:
        vis_joined = take_files[0]
    else:
        vis_joined = work_dir / f"s{scene_index:02d}_vis.mp4"
        ff_in = []
        for tf in take_files:
            ff_in += ["-i", str(tf)]
        fc_parts = []
        prev_lbl = "0:v"
        cur_offset = take_dur - xfade_dur
        for i in range(1, len(take_files)):
            out_lbl = f"v{i}"
            fc_parts.append(
                f"[{prev_lbl}][{i}:v]xfade=transition=fade:duration={xfade_dur:.2f}:offset={max(0.2, cur_offset):.2f}[{out_lbl}]"
            )
            prev_lbl = out_lbl
            cur_offset += (take_dur - xfade_dur)
        _run_ffmpeg(
            ff_in
            + [
                "-filter_complex", ";".join(fc_parts),
                "-map", f"[{prev_lbl}]",
                *_venc_args(20),
                "-pix_fmt", "yuv420p", "-r", str(fps), "-an",
                str(vis_joined),
            ]
        )

    fade_out_st = max(0.4, duration - 0.30)
    _run_ffmpeg(
        [
            "-i", str(vis_joined),
            "-i", str(audio_path),
            "-vf", f"fade=t=in:st=0:d=0.30,fade=t=out:st={fade_out_st:.2f}:d=0.30",
            "-map", "0:v:0", "-map", "1:a:0",
            *_venc_args(19), "-pix_fmt", "yuv420p", "-r", str(fps),
            "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k",
            "-shortest", str(output_clip),
        ]
    )
    return output_clip, num_takes


def _escape_ffmpeg_path(p: Path) -> str:
    # Escapa caminho do Windows para o filtro ass= do FFmpeg (C\:/path/file.ass)
    s = str(p.resolve()).replace("\\", "/")
    s = s.replace(":", "\\:")
    return s


def build_video(
    scenes: List[dict],
    work_dir: Path,
    output_mp4: Path,
    lang: str = "pt-BR",
    is_short: bool = False,
    used_urls: Optional[Set[str]] = None,
    episode_cache_dir: Optional[Path] = None,
    cache_prefix: str = "long",
) -> Path:
    """
    Constrói um vídeo completo (Longo 16:9 ou Short 9:16) a partir de uma lista de cenas:
    - TTS neural por cena + captura de timestamps
    - Busca de mídia gratuita (Pexels / NASA / fallback)
    - Renderização com Ken Burns / crop dinâmico
    - Concatenação + Legendas dinâmicas ASS (nos Shorts)
    - Trilha sonora ambiente com ducking + normalização -14 LUFS
    """
    cfg = load_config()
    vcfg = cfg.get("video", {})
    fps = int(vcfg.get("fps", 30))
    width, height = vcfg["short_resolution"] if is_short else vcfg["long_resolution"]
    orientation = "portrait" if is_short else "landscape"
    bg_vol = float(vcfg.get("bg_music_volume", 0.14))
    use_subs = bool(vcfg.get("enable_subtitles_short", True) if is_short else vcfg.get("enable_subtitles_long", False))

    work_dir.mkdir(parents=True, exist_ok=True)
    if used_urls is None:
        used_urls = set()

    scene_clips: List[Path] = []
    global_word_timings: List[dict] = []
    scene_timings_meta: List[dict] = []
    elapsed = 0.0

    # Gráficos 3D temáticos opcionais (ativados somente se video.enable_special_motions: true no config.yaml)
    total_sc = max(len(scenes), 1)
    auto_motion_map = {}
    if (not is_short) and total_sc >= 10 and bool(vcfg.get("enable_special_motions", False)):
        auto_motion_map = {
            max(2, int(total_sc * 0.12)): ("motion_radar", "VARREDURA DE RADAR CÓSMICO" if lang.startswith("pt") else "COSMIC RADAR SWEEP", ""),
            max(4, int(total_sc * 0.27)): ("motion_timeline", "LINHA DO TEMPO CÓSMICA" if lang.startswith("pt") else "COSMIC TIMELINE", ""),
            max(6, int(total_sc * 0.43)): ("motion_scale", "COMPARAÇÃO DE ESCALA GRAVITACIONAL" if lang.startswith("pt") else "GRAVITATIONAL SCALE COMPARISON", ""),
            max(8, int(total_sc * 0.59)): ("motion_thermal", "ESPECTRO TÉRMICO INFRAVERMELHO (JWST)" if lang.startswith("pt") else "JWST INFRARED THERMAL SPECTRUM", ""),
            max(10, int(total_sc * 0.75)): ("motion_blackhole", "HORIZONTE DE EVENTOS E DISCO DE ACREÇÃO" if lang.startswith("pt") else "EVENT HORIZON & ACCRETION DISK", ""),
            max(12, int(total_sc * 0.88)): ("motion_spacetime", "CURVATURA DO ESPAÇO-TEMPO" if lang.startswith("pt") else "SPACETIME CURVATURE", ""),
        }

    act_count = 0
    roman = ["I", "II", "III", "IV", "V"]
    ping_times: List[float] = []

    for idx, scene in enumerate(scenes):
        narration = scene["narration"].strip()
        visual_query = scene.get("visual_query", "deep space nebula galaxy")

        # Title Card Cinematográfico de Ato em tela cheia (v5.5 nativo Python/FFmpeg, até 4 atos)
        ch_raw = (scene.get("chapter") or "").strip()
        prev_ch = (scenes[idx - 1].get("chapter") or "").strip() if idx > 0 else ""
        if (not is_short) and idx >= 2 and ch_raw and ch_raw != prev_ch and act_count < 4:
            try:
                act_prefix = f"ATO {roman[act_count]}" if lang.startswith("pt") else f"ACT {roman[act_count]}"
                card_mp4 = work_dir / f"act_card_{act_count + 1:02d}.mp4"
                render_act_title_card(
                    act_label=act_prefix,
                    title=ch_raw[:38],
                    output_mp4=card_mp4,
                    work_dir=work_dir / "cards",
                    duration=2.6,
                    fps=fps,
                )
                scene_clips.append(card_mp4)
                card_dur = get_audio_duration(card_mp4)
                scene_timings_meta.append({"chapter": ch_raw, "duration": card_dur, "start": elapsed})
                elapsed += card_dur
                act_count += 1
                print(f"  -> Title Card v5.5 inserido: {act_prefix} — {ch_raw}", flush=True)
            except Exception as exc:
                print(f"  -> Aviso Title Card: {exc}", flush=True)

        audio_path = work_dir / f"scene_{idx:02d}.mp3"
        duration, words = synthesize_scene(narration, audio_path, lang=lang)
        scene_timings_meta.append(
            {
                "chapter": ch_raw if idx == 0 else "",
                "duration": duration,
                "start": elapsed,
            }
        )

        for w in words:
            global_word_timings.append(
                {
                    "text": w["text"],
                    "start": elapsed + w["start"],
                    "end": elapsed + w["end"],
                }
            )
        elapsed += duration

        clip_path = work_dir / f"clip_{idx:02d}.mp4"
        m_type = (scene.get("motion_type") or "").strip()
        m_title = (scene.get("label") or ch_raw or "").strip()
        m_sub = ""
        if not m_type and idx in auto_motion_map:
            m_type, m_title, m_sub = auto_motion_map[idx]

        # Número Gigante Discovery a cada ~6 cenas + Audio-Visual Lock (sincronizado no segundo exato da palavra!)
        raw_lbl = (scene.get("label") or "").strip()
        callout_lbl = raw_lbl if ((not is_short) and (not m_type) and idx >= 3 and idx % 6 == 3 and 2 <= len(raw_lbl) <= 22) else ""
        c_start = 0.7
        if callout_lbl and words:
            lbl_tokens = [tok.lower() for tok in callout_lbl.split() if len(tok) >= 3]
            for w_obj in words:
                wt = (w_obj.get("text") or "").lower()
                if any(lt[:4] in wt for lt in lbl_tokens) or any(ch.isdigit() for ch in wt):
                    c_start = max(0.35, float(w_obj.get("start", 0.7)))
                    break
            ping_times.append(elapsed - duration + c_start)

        _, n_takes = _render_scene_multitake(
            visual_query=visual_query,
            audio_path=audio_path,
            duration=duration,
            output_clip=clip_path,
            work_dir=work_dir,
            width=width,
            height=height,
            fps=fps,
            scene_index=idx,
            orientation=orientation,
            used_urls=used_urls,
            chapter_title="",
            data_label=callout_lbl,
            progress_start=idx / total_sc,
            progress_end=(idx + 1) / total_sc,
            is_short=is_short,
            motion_type=m_type,
            motion_title=m_title,
            motion_subtitle=m_sub,
            callout_start=c_start,
            episode_cache_dir=episode_cache_dir,
            cache_prefix=cache_prefix,
            visual_layer=(scene.get("visual_layer") if bool(vcfg.get("v8_hybrid_enabled", False)) else None),
            primary_accent=str(vcfg.get("primary_accent", "#F5D58E")),
            secondary_accent=str(vcfg.get("secondary_accent", "#38BDF8")),
        )
        scene_clips.append(clip_path)
        tag_m = f" | motion:{m_type}" if m_type else ""
        print(f"  -> Cena {idx + 1}/{len(scenes)} concluída ({duration:.1f}s | {n_takes} takes curados{tag_m})", flush=True)

        # Insere Vinheta Cinematográfica de 2,8s do canal logo após a Cena 1 (Cold Open / Gancho)!
        if (not is_short) and idx == 0 and bool(vcfg.get("enable_channel_intro", True)):
            try:
                intro_mp4 = ensure_channel_intro(lang=lang, width=width, height=height, fps=fps)
                scene_clips.append(intro_mp4)
                intro_dur = get_audio_duration(intro_mp4)
                elapsed += intro_dur
                print(f"  -> Vinheta oficial inserida após o gancho ({intro_dur:.1f}s)", flush=True)
            except Exception as exc:
                print(f"  -> Aviso: vinheta não inserida ({exc})", flush=True)

    # 1. Concatenar cenas
    concat_txt = work_dir / "concat.txt"
    concat_lines = [f"file '{c.resolve().as_posix()}'\n" for c in scene_clips]
    concat_txt.write_text("".join(concat_lines), encoding="utf-8")

    raw_concat = work_dir / "raw_concat.mp4"
    _run_ffmpeg(
        [
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_txt),
            "-c",
            "copy",
            str(raw_concat),
        ]
    )

    # 2. Trilha Sonora Dinâmica v5.5 (usa trilhas reais de assets/music/real/ ou 3 humores mystery->tension->wonder)
    music_pack = ensure_music_pack()
    if (not is_short) and elapsed >= 45.0:
        d1 = elapsed * 0.34
        d2 = elapsed * 0.36
        d3 = max(10.0, elapsed - d1 - d2)
        bg_music = work_dir / "bgm_3moods.wav"
        _run_ffmpeg(
            [
                "-stream_loop", "-1", "-t", f"{d1:.2f}", "-i", str(music_pack["mystery"]),
                "-stream_loop", "-1", "-t", f"{d2:.2f}", "-i", str(music_pack["tension"]),
                "-stream_loop", "-1", "-t", f"{d3:.2f}", "-i", str(music_pack["wonder"]),
                "-filter_complex",
                (
                    f"[0:a]afade=t=in:st=0:d=2,afade=t=out:st={max(1.0, d1 - 2):.2f}:d=2[m0];"
                    f"[1:a]afade=t=in:st=0:d=2,afade=t=out:st={max(1.0, d2 - 2):.2f}:d=2[m1];"
                    f"[2:a]afade=t=in:st=0:d=2,afade=t=out:st={max(1.0, d3 - 2):.2f}:d=2[m2];"
                    "[m0][m1][m2]concat=n=3:v=0:a=1[bgmall]"
                ),
                "-map", "[bgmall]", "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2",
                str(bg_music),
            ]
        )
    else:
        bg_music = music_pack["mystery"]
    enable_sfx = bool(vcfg.get("enable_sfx", True))
    sfx_pack = ensure_sfx_pack() if enable_sfx else {}
    output_mp4.parent.mkdir(parents=True, exist_ok=True)

    video_filter = None
    if use_subs and global_word_timings:
        ass_path = build_dynamic_ass_subtitles(
            all_word_timings=global_word_timings,
            output_ass=work_dir / "subtitles.ass",
            width=width,
            height=height,
            words_per_chunk=3 if is_short else 6,
        )
        video_filter = f"ass='{_escape_ffmpeg_path(ass_path)}'"

    ffmpeg_args = [
        "-i",
        str(raw_concat),
        "-stream_loop",
        "-1",
        "-i",
        str(bg_music),
    ]

    # Sidechain Music Ducking real: a trilha sobe nas pausas dramáticas e recua limpa durante a narração!
    sfx_filter_parts = [
        "[0:a]asplit=2[voice][voice_sc]",
        f"[1:a]volume={bg_vol * 1.45:.3f}[bgm_raw]",
        "[bgm_raw][voice_sc]sidechaincompress=threshold=0.025:ratio=6:attack=40:release=450[bgm]",
    ]
    mix_inputs = ["[voice]", "[bgm]"]

    if enable_sfx and sfx_pack and len(scene_timings_meta) > 0:
        input_idx = 2
        for s_idx, sm in enumerate(scene_timings_meta[:12]):
            delay_ms = max(0, int(round(sm["start"] * 1000)))
            sfx_file = sfx_pack["boom"] if s_idx == 0 else sfx_pack["whoosh"]
            sfx_vol = 0.28 if s_idx == 0 else 0.20
            ffmpeg_args += ["-i", str(sfx_file)]
            lbl = f"sfx{s_idx}"
            sfx_filter_parts.append(f"[{input_idx}:a]volume={sfx_vol},adelay={delay_ms}|{delay_ms}[{lbl}]")
            mix_inputs.append(f"[{lbl}]")
            input_idx += 1
        # Data pings cristalinos sincronizados no milissegundo exato dos Números Gigantes Discovery!
        for p_idx, p_sec in enumerate(ping_times[:8]):
            d_ms = max(0, int(round(p_sec * 1000)))
            ffmpeg_args += ["-i", str(music_pack["data_ping"])]
            lbl = f"dping{p_idx}"
            sfx_filter_parts.append(f"[{input_idx}:a]volume=0.22,adelay={d_ms}|{d_ms}[{lbl}]")
            mix_inputs.append(f"[{lbl}]")
            input_idx += 1

    audio_filter = (
        ";".join(sfx_filter_parts)
        + f";{''.join(mix_inputs)}amix=inputs={len(mix_inputs)}:duration=first:dropout_transition=2:normalize=0,"
        + "loudnorm=I=-14:TP=-1.5:LRA=11[aout]"
    )

    ffmpeg_args += [
        "-filter_complex",
        audio_filter,
        "-map",
        "0:v:0",
        "-map",
        "[aout]",
    ]

    if video_filter:
        ffmpeg_args += ["-vf", video_filter, *_venc_args(20)]
    else:
        ffmpeg_args += ["-c:v", "copy"]

    ffmpeg_args += [
        "-c:a",
        "aac",
        "-ar",
        "48000",
        "-ac",
        "2",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        "-shortest",
        str(output_mp4),
    ]
    _run_ffmpeg(ffmpeg_args)
    return output_mp4, scene_timings_meta
