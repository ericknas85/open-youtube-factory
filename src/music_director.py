"""
Diretor Musical v5.0 (Discovery / History Channel):
Gera e faz cache de 3 humores musicais espaciais distintos + pulso cristalino de dado (48kHz stereo),
100% harmônicos e sem ruído rosa (pink noise), para acabar com a monotonia de 1 drone único.
"""

import random
import subprocess
from pathlib import Path
from typing import Dict

from src.config import BASE_DIR


def _run_ff(args: list) -> None:
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"] + args,
        check=True,
        timeout=90,
    )


def ensure_music_pack() -> Dict[str, Path]:
    music_dir = BASE_DIR / "assets" / "music" / "v5"
    real_dir = BASE_DIR / "assets" / "music" / "real"
    music_dir.mkdir(parents=True, exist_ok=True)
    real_dir.mkdir(parents=True, exist_ok=True)

    readme = real_dir / "COLOQUE_SUAS_TRILHAS_AQUI.txt"
    if not readme.exists():
        readme.write_text(
            "Coloque aqui de 1 a 3 arquivos .mp3 de trilhas espaciais suaves livres de direitos autorais\n"
            "(por exemplo, baixadas da Biblioteca de Áudio do YouTube Studio -> Gênero: Ambiente / Cinematográfico).\n"
            "O motor v5.5 detecta e usa automaticamente essas músicas reais com Sidechain Ducking!\n",
            encoding="utf-8",
        )

    pack = {
        "mystery": music_dir / "mood_mystery.mp3",
        "tension": music_dir / "mood_tension.mp3",
        "wonder": music_dir / "mood_wonder.mp3",
        "data_ping": music_dir / "data_ping.mp3",
    }

    # 1. MYSTERY (45s loop): sub-grave D2 + quinta A2 + pulso suave etéreo em F3 (Ré menor cinematográfico)
    if not pack["mystery"].exists():
        dur = 45
        _run_ff([
            "-f", "lavfi", "-i", f"sine=frequency=73.42:duration={dur}",   # D2
            "-f", "lavfi", "-i", f"sine=frequency=110.00:duration={dur}",  # A2
            "-f", "lavfi", "-i", f"sine=frequency=174.61:duration={dur}",  # F3 (menor misterioso)
            "-f", "lavfi", "-i", f"sine=frequency=293.66:duration={dur}",  # D4 shimmer
            "-filter_complex",
            (
                "[0:a]volume=0.35[a0];"
                "[1:a]volume=0.22,tremolo=f=0.25:d=0.4[a1];"
                "[2:a]volume=0.14,tremolo=f=0.18:d=0.6[a2];"
                "[3:a]volume=0.07,tremolo=f=0.40:d=0.7[a3];"
                "[a0][a1][a2][a3]amix=inputs=4:normalize=0,lowpass=f=900,"
                "aecho=0.8:0.85:120|240:0.4|0.25,afade=t=in:st=0:d=2,afade=t=out:st=43:d=2,"
                "loudnorm=I=-18:TP=-2.0:LRA=9[out]"
            ),
            "-map", "[out]", "-c:a", "libmp3lame", "-ar", "48000", "-ac", "2", "-b:a", "192k",
            str(pack["mystery"]),
        ])

    # 2. TENSION (45s loop): batimento rítmico estilo Interstellar (1.2 Hz pulse) + tensão E2/B2/C3
    if not pack["tension"].exists():
        dur = 45
        _run_ff([
            "-f", "lavfi", "-i", f"sine=frequency=65.41:duration={dur}",   # C2 sub
            "-f", "lavfi", "-i", f"sine=frequency=98.00:duration={dur}",   # G2 pulse
            "-f", "lavfi", "-i", f"sine=frequency=155.56:duration={dur}",  # Eb3 tensão
            "-f", "lavfi", "-i", f"sine=frequency=261.63:duration={dur}",  # C4 tick harmônico
            "-filter_complex",
            (
                "[0:a]volume=0.36,tremolo=f=1.15:d=0.55[a0];"
                "[1:a]volume=0.24,tremolo=f=2.30:d=0.45[a1];"
                "[2:a]volume=0.15,tremolo=f=0.35:d=0.5[a2];"
                "[3:a]volume=0.08,tremolo=f=1.15:d=0.75[a3];"
                "[a0][a1][a2][a3]amix=inputs=4:normalize=0,lowpass=f=1200,"
                "aecho=0.75:0.8:90|180:0.35|0.2,afade=t=in:st=0:d=1.5,afade=t=out:st=43.5:d=1.5,"
                "loudnorm=I=-17:TP=-2.0:LRA=9[out]"
            ),
            "-map", "[out]", "-c:a", "libmp3lame", "-ar", "48000", "-ac", "2", "-b:a", "192k",
            str(pack["tension"]),
        ])

    # 3. WONDER (45s loop): grandiosidade cósmica luminosa Dsus2 / A / E4 / F#4
    if not pack["wonder"].exists():
        dur = 45
        _run_ff([
            "-f", "lavfi", "-i", f"sine=frequency=73.42:duration={dur}",   # D2
            "-f", "lavfi", "-i", f"sine=frequency=146.83:duration={dur}",  # D3
            "-f", "lavfi", "-i", f"sine=frequency=220.00:duration={dur}",  # A3
            "-f", "lavfi", "-i", f"sine=frequency=329.63:duration={dur}",  # E4
            "-f", "lavfi", "-i", f"sine=frequency=369.99:duration={dur}",  # F#4 (luminosidade)
            "-filter_complex",
            (
                "[0:a]volume=0.34[a0];"
                "[1:a]volume=0.22[a1];"
                "[2:a]volume=0.18,tremolo=f=0.20:d=0.35[a2];"
                "[3:a]volume=0.12,tremolo=f=0.30:d=0.5[a3];"
                "[4:a]volume=0.09,tremolo=f=0.15:d=0.6[a4];"
                "[a0][a1][a2][a3][a4]amix=inputs=5:normalize=0,lowpass=f=1800,"
                "aecho=0.85:0.88:110|220:0.45|0.3,afade=t=in:st=0:d=2,afade=t=out:st=43:d=2,"
                "loudnorm=I=-17:TP=-2.0:LRA=9[out]"
            ),
            "-map", "[out]", "-c:a", "libmp3lame", "-ar", "48000", "-ac", "2", "-b:a", "192k",
            str(pack["wonder"]),
        ])

    # 4. DATA PING (0.9s): pulso cristalino elegante para entrada de números gigantes Discovery/History
    if not pack["data_ping"].exists():
        _run_ff([
            "-f", "lavfi", "-i", "sine=frequency=587.33:duration=0.9",  # D5
            "-f", "lavfi", "-i", "sine=frequency=880.00:duration=0.9",  # A5
            "-filter_complex",
            (
                "[0:a]volume=0.24,afade=t=in:st=0:d=0.02,afade=t=out:st=0.08:d=0.75[a0];"
                "[1:a]volume=0.14,afade=t=in:st=0.04:d=0.02,afade=t=out:st=0.12:d=0.72[a1];"
                "[a0][a1]amix=inputs=2:normalize=0,aecho=0.75:0.75:60|120:0.35|0.2,"
                "loudnorm=I=-16:TP=-2.0:LRA=11[out]"
            ),
            "-map", "[out]", "-c:a", "libmp3lame", "-ar", "48000", "-ac", "2", "-b:a", "192k",
            str(pack["data_ping"]),
        ])

    # Rotaciona automaticamente suas trilhas reais (*_mystery.mp3, *_tension.mp3, *_wonder.mp3) em assets/music/real/!
    real_tracks = sorted(real_dir.glob("*.mp3"))
    if real_tracks:
        for mood in ("mystery", "tension", "wonder"):
            matched = [p for p in real_tracks if mood in p.stem.lower()]
            pack[mood] = random.choice(matched) if matched else random.choice(real_tracks)
        print(
            f"[music] Trilhas reais sorteadas: mystery={pack['mystery'].name} | "
            f"tension={pack['tension'].name} | wonder={pack['wonder'].name}",
            flush=True,
        )

    return pack
