"""
Efeitos Sonoros (SFX) cinematográficos 100% livres de direitos (v2 — SEM ruído de "sopro/bufo"!):
1. Baixa SFX CC0 reais via Freesound API (se FREESOUND_API_KEY estiver no .env)
2. Fallback automático: sintetiza tons harmônicos musicais espaciais com reverb via FFmpeg em assets/sfx/
"""

import subprocess
from pathlib import Path
from typing import Dict
import requests

from src.config import BASE_DIR, get_env


def _download_freesound_cc0(query: str, dest: Path) -> bool:
    api_key = get_env("FREESOUND_API_KEY")
    if not api_key:
        return False
    try:
        resp = requests.get(
            "https://freesound.org/apiv2/search/text/",
            params={
                "query": query,
                "filter": 'license:"Creative Commons 0" duration:[0.3 TO 2.5]',
                "fields": "id,name,previews",
                "page_size": 5,
                "token": api_key,
            },
            timeout=15,
        )
        resp.raise_for_status()
        for item in resp.json().get("results", []):
            url = item.get("previews", {}).get("preview-hq-mp3")
            if url:
                r = requests.get(url, timeout=15)
                r.raise_for_status()
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(r.content)
                if dest.stat().st_size > 2000:
                    return True
    except Exception as exc:
        print(f"[sfx] Freesound falhou para '{query}': {exc}")
    return False


def _synth_cinematic_pulse(dest: Path) -> None:
    """Pulso harmônico sutil para transições de cena (acorde cristalino suave, zero ruído de sopro)."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", "sine=frequency=220:duration=0.7",
            "-f", "lavfi", "-i", "sine=frequency=329.63:duration=0.7",
            "-f", "lavfi", "-i", "sine=frequency=440:duration=0.7",
            "-filter_complex",
            (
                "[0:a]volume=0.22[a0];[1:a]volume=0.16[a1];[2:a]volume=0.10[a2];"
                "[a0][a1][a2]amix=inputs=3:normalize=0,"
                "afade=t=in:st=0:d=0.12,afade=t=out:st=0.22:d=0.48,"
                "aecho=0.8:0.7:45:0.35[out]"
            ),
            "-map", "[out]", "-c:a", "libmp3lame", "-b:a", "128k",
            str(dest),
        ],
        check=True,
    )


def _synth_cinematic_boom(dest: Path) -> None:
    """Impacto grave musical limpo (D2 + A2 com cauda reverberante de cinema)."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", "sine=frequency=73.42:duration=1.4",
            "-f", "lavfi", "-i", "sine=frequency=110.00:duration=1.4",
            "-f", "lavfi", "-i", "sine=frequency=146.83:duration=1.4",
            "-filter_complex",
            (
                "[0:a]volume=0.45[a0];[1:a]volume=0.24[a1];[2:a]volume=0.15[a2];"
                "[a0][a1][a2]amix=inputs=3:normalize=0,"
                "lowpass=f=240,afade=t=in:st=0:d=0.06,afade=t=out:st=0.25:d=1.15,"
                "aecho=0.8:0.8:80:0.4[out]"
            ),
            "-map", "[out]", "-c:a", "libmp3lame", "-b:a", "128k",
            str(dest),
        ],
        check=True,
    )


def ensure_sfx_pack(force_rebuild: bool = False) -> Dict[str, Path]:
    sfx_dir = BASE_DIR / "assets" / "sfx"
    sfx_dir.mkdir(parents=True, exist_ok=True)

    whoosh = sfx_dir / "whoosh.mp3"
    boom = sfx_dir / "boom.mp3"

    if force_rebuild or not whoosh.exists():
        if not _download_freesound_cc0("cinematic synth transition chime", whoosh):
            _synth_cinematic_pulse(whoosh)

    if force_rebuild or not boom.exists():
        if not _download_freesound_cc0("cinematic sub bass impact", boom):
            _synth_cinematic_boom(boom)

    return {"whoosh": whoosh, "boom": boom}
