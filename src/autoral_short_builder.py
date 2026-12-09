"""
Construtor de Shorts Autorais 100% Personalizados (Estilo 1 — Cinema IMAX / Interstellar):
- 1 imagem exclusiva gerada sob medida por cena via Pollinations Flux (Style Bible fixo)
- Cena 1 (Gancho + Capa) em flux.1.1-pro | Cenas 2..N em flux ($0.002/imagem)
- Movimento 2.5D cinematográfico (zoom/pan suave) + transições xfade=fade (0.35s)
- Narração masterizada com Spotify Pedalboard + Sidechain Music Ducking + SFX limpos
- Legendas limpas na zona segura (branco + champagne gold #F5D58E) + gancho de abertura
"""

import json
import textwrap
from datetime import datetime
from pathlib import Path
from typing import List, Tuple

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

from src.config import BASE_DIR, load_config
from src.media_fetcher import generate_pollinations_image
from src.sfx import ensure_sfx_pack
from src.tts import build_dynamic_ass_subtitles, get_audio_duration, synthesize_scene
from src.video_builder import _escape_ffmpeg_path, _run_ffmpeg, ensure_ambient_music


DEMO_AUTORAL_SHORT_PT = {
    "slug": "short-autoral-estrelas-buraco-negro",
    "title": "O objeto que não deveria existir no universo #shorts",
    "hook_line1": "ESTRELAS COM",
    "hook_line2": "BURACO NEGRO DENTRO",
    "description": (
        "O telescópio James Webb encontrou pontos vermelhos impossíveis apenas 400 milhões de anos após o Big Bang. "
        "A explicação pode ser o objeto mais extremo já previsto pela física: uma Estrela Buraco Negro.\n\n"
        "🔔 Inscreva-se no Horizonte Cósmico para documentários completos toda semana.\n\n"
        "#shorts #espaco #jameswebb #astronomia #ciencia"
    ),
    "tags": ["shorts", "espaço", "james webb", "buraco negro", "astronomia", "ciência"],
    "scenes": [
        {
            "narration": "O telescópio James Webb encontrou algo que não deveria existir no início do universo.",
            "image_prompt": "The golden hexagonal mirrors of the James Webb Space Telescope floating in deep dark cosmos, staring into a distant field of eerie glowing crimson-red ancient galaxies, vertical 9:16 composition",
            "model": "black-forest-labs/flux.1.1-pro",
        },
        {
            "narration": "Apenas quatrocentos milhões de anos após o Big Bang, surgiram pequenos pontos vermelhos brilhantes demais.",
            "image_prompt": "Deep space infrared telescope view revealing tiny mysterious glowing ruby-red luminous dots suspended in pitch-black primordial cosmos, subtle golden starlight diffraction spikes, vertical 9:16",
            "model": "flux",
        },
        {
            "narration": "No começo, os astrônomos acharam que eram galáxias gigantes cheias de bilhões de estrelas.",
            "image_prompt": "A massive dense primordial spiral galaxy glowing with billions of tightly packed golden and red stars swirling inside a cosmic dust cloud, vertical 9:16 epic scale",
            "model": "flux",
        },
        {
            "narration": "Mas havia um problema: o universo era jovem demais para construir galáxias desse tamanho.",
            "image_prompt": "Abstract realistic cosmic hourglass of glowing stardust and gravitational light bending across deep space, symbolizing cosmic time paradox, dramatic blue and champagne gold lighting, vertical 9:16",
            "model": "flux",
        },
        {
            "narration": "Então surgiu uma hipótese assustadora: e se não forem galáxias, mas um novo tipo de astro?",
            "image_prompt": "A colossal blazing crimson supergiant star larger than a solar system floating alone in dark primordial space, fiery plasma currents swirling on its surface, vertical 9:16",
            "model": "flux",
        },
        {
            "narration": "Uma estrela colossal, milhares de vezes maior que o Sol, alimentada por um buraco negro em seu núcleo.",
            "image_prompt": "Dramatic cross-section cosmic view of a colossal red supergiant star revealing a blazing black hole with a glowing golden accretion disk devouring matter right inside its core, vertical 9:16",
            "model": "flux",
        },
        {
            "narration": "Enquanto o buraco negro devora a própria estrela por dentro, a energia liberada cria um brilho vermelho extremo.",
            "image_prompt": "Intense relativistic golden and crimson energy jets erupting from inside a collapsing supermassive star surrounded by glowing hot ionized gas clouds, dramatic Interstellar lighting, vertical 9:16",
            "model": "flux",
        },
        {
            "narration": "Em poucos milhões de anos, o casulo estelar colapsa e deixa para trás um buraco negro supermassivo pronto.",
            "image_prompt": "A shattered glowing shell of stellar debris expanding outward in deep space, leaving behind a terrifyingly huge black hole with a razor-sharp golden photon ring, vertical 9:16",
            "model": "flux",
        },
        {
            "narration": "Se isso se confirmar, o James Webb acabou de flagrar o nascimento dos monstros que moldaram todas as galáxias.",
            "image_prompt": "Wide epic view of a newborn supermassive black hole anchoring the bright golden heart of a forming spiral galaxy across the deep dark universe, awe-inspiring finale, vertical 9:16",
            "model": "flux",
        },
    ],
}


def _render_25d_scene(
    img_path: Path,
    duration: float,
    output_mp4: Path,
    scene_idx: int,
    width: int = 1080,
    height: int = 1920,
    fps: int = 30,
) -> Path:
    """
    Aplica movimento 2.5D cinematográfico suave (zoom-in / zoom-out / pan lateral)
    com leve color grading e vinheta unificada sobre a ilustração exclusiva 9:16.
    """
    frames = max(1, int(round(duration * fps)))
    # Alterna movimentos suaves para dar sensação de câmera real de cinema
    mode = scene_idx % 4
    if mode == 0:
        # Zoom-in suave central (1.04 -> 1.15)
        zp = f"zoompan=z='1.04+0.11*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={width}x{height}:fps={fps}"
    elif mode == 1:
        # Zoom-out suave revelando escala (1.16 -> 1.04)
        zp = f"zoompan=z='1.16-0.12*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={width}x{height}:fps={fps}"
    elif mode == 2:
        # Pan horizontal lento esquerda -> direita com zoom 1.12
        zp = f"zoompan=z='1.12':x='(iw-iw/zoom)*(0.2+0.6*on/{frames})':y='ih/2-(ih/zoom/2)':d={frames}:s={width}x{height}:fps={fps}"
    else:
        # Pan vertical lento baixo -> cima revelando o objeto
        zp = f"zoompan=z='1.12':x='iw/2-(iw/zoom/2)':y='(ih-ih/zoom)*(0.75-0.5*on/{frames})':d={frames}:s={width}x{height}:fps={fps}"

    vf = (
        f"scale={int(width * 1.18)}:{int(height * 1.18)}:force_original_aspect_ratio=increase,"
        f"crop={int(width * 1.18)}:{int(height * 1.18)},"
        f"{zp},"
        f"eq=contrast=1.06:saturation=1.08:brightness=-0.02,"
        f"vignette=PI/5"
    )
    _run_ffmpeg(
        [
            "-loop", "1", "-i", str(img_path),
            "-t", f"{duration:.3f}",
            "-vf", vf,
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
            "-pix_fmt", "yuv420p", "-r", str(fps), "-an",
            str(output_mp4),
        ]
    )
    return output_mp4


def _build_short_cover_9x16(img_path: Path, line1: str, line2: str, output_jpg: Path) -> Path:
    W, H = 1080, 1920
    bg = Image.open(img_path).convert("RGB")
    bw, bh = bg.size
    sc = max(W / bw, H / bh)
    bg = bg.resize((int(bw * sc), int(bh * sc)), Image.Resampling.LANCZOS)
    left, top = (bg.width - W) // 2, (bg.height - H) // 2
    bg = bg.crop((left, top, left + W, top + H))
    bg = ImageEnhance.Contrast(bg).enhance(1.12)
    img = bg.convert("RGBA")

    # Gradiente sutil no terço superior/central para o texto de gancho saltar
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for y in range(720):
        a = int(195 * (1.0 - y / 720.0) ** 1.2)
        od.line([(0, y), (W, y)], fill=(4, 8, 20, a))
    img = Image.alpha_composite(img, ov)

    font_path = Path("C:/Windows/Fonts/bahnschrift.ttf")
    if not font_path.exists():
        font_path = Path("C:/Windows/Fonts/arialbd.ttf")
    f1 = ImageFont.truetype(str(font_path), 86)
    f2 = ImageFont.truetype(str(font_path), 76)

    for text, font, y, col in [
        (line1.upper(), f1, 230, (255, 255, 255, 255)),
        (line2.upper(), f2, 330, (245, 213, 142, 255)),
    ]:
        shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sd = ImageDraw.Draw(shadow)
        bbox = sd.textbbox((0, 0), text, font=font)
        tw = bbox[2] - bbox[0]
        tx = (W - tw) // 2
        sd.text((tx, y + 6), text, font=font, fill=(0, 0, 0, 235))
        shadow = shadow.filter(ImageFilter.GaussianBlur(radius=16))
        img = Image.alpha_composite(img, shadow)
        ImageDraw.Draw(img).text((tx, y), text, font=font, fill=col)

    output_jpg.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(output_jpg, "JPEG", quality=94)
    return output_jpg


def build_autoral_short(spec: dict = None, lang: str = "pt-BR") -> dict:
    spec = spec or DEMO_AUTORAL_SHORT_PT
    cfg = load_config()
    vcfg = cfg["video"]
    fps = int(vcfg.get("fps", 30))
    bg_vol = float(vcfg.get("bg_music_volume", 0.14))

    date_str = datetime.now().strftime("%Y-%m-%d_%H%M")
    out_dir = BASE_DIR / "output" / f"{date_str}_{spec['slug']}" / lang
    work_dir = out_dir / "_work"
    img_dir = work_dir / "images"
    work_dir.mkdir(parents=True, exist_ok=True)
    img_dir.mkdir(parents=True, exist_ok=True)

    scenes = spec["scenes"]
    xfade_dur = 0.35
    scene_videos: List[Path] = []
    scene_audios: List[Path] = []
    scene_durations: List[float] = []
    global_word_timings: List[dict] = []
    elapsed = 0.0
    cover_src_img = None

    print(f"\n================ [{lang}] SHORT AUTORAL 100% IA ({len(scenes)} CENAS IMAX) ================")
    for idx, sc in enumerate(scenes):
        # 1. Narração masterizada com Spotify Pedalboard
        aud_path = work_dir / f"voice_{idx:02d}.mp3"
        dur, words = synthesize_scene(sc["narration"], aud_path, lang=lang)
        # Pequeno respiro natural entre frases
        scene_dur = max(3.2, dur + 0.18)

        for w in words:
            global_word_timings.append(
                {"text": w["text"], "start": elapsed + w["start"], "end": elapsed + w["end"]}
            )

        # 2. Gera imagem 100% exclusiva sob medida via Pollinations (Style Bible IMAX)
        img_path = img_dir / f"scene_{idx:02d}.jpg"
        model_name = sc.get("model", "flux")
        gen = generate_pollinations_image(
            scene_prompt=sc["image_prompt"],
            dest_path=img_path,
            width=768,
            height=1344,
            model=model_name,
            seed=100 + idx * 17,
            use_style_bible=True,
        )
        if not gen:
            raise RuntimeError(f"Falha ao gerar imagem da cena {idx + 1}")
        if idx == 0:
            cover_src_img = img_path

        # 3. Movimento 2.5D cinematográfico (compensa overlap do xfade)
        extra = xfade_dur if idx < len(scenes) - 1 else 0.0
        vid_path = work_dir / f"vis_{idx:02d}.mp4"
        _render_25d_scene(img_path, scene_dur + extra, vid_path, scene_idx=idx, width=1080, height=1920, fps=fps)

        scene_videos.append(vid_path)
        scene_audios.append(aud_path)
        scene_durations.append(scene_dur)
        elapsed += scene_dur
        print(f"  -> Cena {idx + 1}/{len(scenes)} pronta ({scene_dur:.1f}s | modelo: {model_name})", flush=True)

    # 4. Junta vídeo com transições suaves xfade=fade (0.35s)
    vis_joined = work_dir / "vis_joined.mp4"
    ff_in = []
    for vp in scene_videos:
        ff_in += ["-i", str(vp)]
    fc_parts = []
    prev_lbl = "0:v"
    cur_offset = scene_durations[0]
    for i in range(1, len(scene_videos)):
        out_lbl = f"v{i}"
        fc_parts.append(
            f"[{prev_lbl}][{i}:v]xfade=transition=fade:duration={xfade_dur:.2f}:offset={max(0.2, cur_offset):.2f}[{out_lbl}]"
        )
        prev_lbl = out_lbl
        cur_offset += scene_durations[i]
    _run_ffmpeg(
        ff_in
        + [
            "-filter_complex", ";".join(fc_parts),
            "-map", f"[{prev_lbl}]",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
            "-pix_fmt", "yuv420p", "-r", str(fps), "-an",
            str(vis_joined),
        ]
    )

    # 5. Concatena áudios das cenas com pausa exata de 0.18s entre elas (sincronia perfeita!)
    aud_joined = work_dir / "voice_full.wav"
    a_in = []
    a_fc = []
    a_lbls = []
    for i, ap in enumerate(scene_audios):
        a_in += ["-i", str(ap)]
        a_fc.append(f"[{i}:a]apad=whole_dur={scene_durations[i]:.3f},aresample=48000,aformat=channel_layouts=stereo[a{i}]")
        a_lbls.append(f"[a{i}]")
    a_fc.append(f"{''.join(a_lbls)}concat=n={len(scene_audios)}:v=0:a=1[afull]")
    _run_ffmpeg(
        a_in
        + [
            "-filter_complex", ";".join(a_fc),
            "-map", "[afull]",
            "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2",
            str(aud_joined),
        ]
    )

    # 6. Legendas dinâmicas limpas na zona segura (branco + champagne gold #F5D58E)
    ass_path = build_dynamic_ass_subtitles(
        all_word_timings=global_word_timings,
        output_ass=work_dir / "subtitles.ass",
        width=1080,
        height=1920,
        words_per_chunk=3,
    )
    # Ajusta cor de destaque do .ASS para champagne gold (#F5D58E -> BGR &H008ED5F5&) e fonte Bahnschrift
    ass_txt = ass_path.read_text(encoding="utf-8")
    ass_txt = ass_txt.replace("Arial Black", "Bahnschrift").replace("&H00D4FF&", "&H008ED5F5&")
    ass_path.write_text(ass_txt, encoding="utf-8")

    # 7. Mixagem final: vídeo + legendas + voz Pedalboard + Sidechain Music Ducking + boom inicial
    bg_music = ensure_ambient_music()
    sfx_pack = ensure_sfx_pack()
    output_mp4 = out_dir / f"{spec['slug']}.mp4"

    audio_fc = (
        "[1:a]asplit=2[voice][voice_sc];"
        f"[2:a]volume={bg_vol * 1.5:.3f}[bgm_raw];"
        "[bgm_raw][voice_sc]sidechaincompress=threshold=0.025:ratio=6:attack=40:release=400[bgm];"
        "[3:a]volume=0.26[boom];"
        "[voice][bgm][boom]amix=inputs=3:duration=first:dropout_transition=2:normalize=0,"
        "loudnorm=I=-14:TP=-1.5:LRA=11[aout]"
    )

    _run_ffmpeg(
        [
            "-i", str(vis_joined),
            "-i", str(aud_joined),
            "-stream_loop", "-1", "-i", str(bg_music),
            "-i", str(sfx_pack["boom"]),
            "-filter_complex", audio_fc,
            "-vf", f"ass='{_escape_ffmpeg_path(ass_path)}'",
            "-map", "0:v:0",
            "-map", "[aout]",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
            "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k",
            "-movflags", "+faststart",
            "-shortest",
            str(output_mp4),
        ]
    )

    # 8. Capa 9:16 com texto de gancho
    cover_jpg = _build_short_cover_9x16(
        cover_src_img,
        spec["hook_line1"],
        spec["hook_line2"],
        out_dir / f"{spec['slug']}_cover_9x16.jpg",
    )

    meta = {
        "lang": lang,
        "title": spec["title"],
        "description": spec["description"],
        "tags": spec["tags"],
        "duration_seconds": round(elapsed, 2),
        "scenes_count": len(scenes),
        "video_path": str(output_mp4),
        "cover_path": str(cover_jpg),
    }
    (out_dir / "metadata.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n[OK] Short Autoral concluído ({elapsed:.1f}s): {output_mp4}")
    return meta


if __name__ == "__main__":
    res = build_autoral_short()
    print(json.dumps(res, ensure_ascii=False, indent=2))
