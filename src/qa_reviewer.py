"""
Auto-Auditoria Pós-Render (Self-Review inspirado no OpenMontage).
Valida tecnicamente um vídeo MP4 via ffprobe (duração, resolução, presença de áudio)
e gera uma folha de contato visual (`qa_contact_sheet.jpg`) com 6 frames amostrados
(10%, 25%, 45%, 65%, 80%, 92%) para validação visual em 5 segundos antes do upload.
"""
from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict, List

from PIL import Image, ImageDraw, ImageFont


def probe_video(video_path: Path) -> Dict[str, Any]:
    """Extrai metadados técnicos via ffprobe."""
    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration:stream=codec_type,width,height",
        "-of", "json", str(video_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=30)
    data = json.loads(res.stdout)
    streams = data.get("streams", [])
    v_stream = next((s for s in streams if s.get("codec_type") == "video"), {})
    a_stream = next((s for s in streams if s.get("codec_type") == "audio"), {})
    return {
        "duration": float(data.get("format", {}).get("duration", 0.0)),
        "width": int(v_stream.get("width", 0)),
        "height": int(v_stream.get("height", 0)),
        "has_audio": bool(a_stream),
    }


def generate_contact_sheet(video_path: Path, out_jpg: Path, samples: List[float] | None = None) -> Path:
    """Gera uma folha de contato 3x2 com 6 frames distribuídos ao longo do vídeo."""
    meta = probe_video(video_path)
    dur = max(meta["duration"], 1.0)
    fracs = samples or [0.10, 0.25, 0.45, 0.65, 0.80, 0.92]

    tw, th = 640, 360
    sheet = Image.new("RGB", (tw * 3, th * 2), (14, 16, 20))
    draw = ImageDraw.Draw(sheet)

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        for idx, frac in enumerate(fracs[:6]):
            ts = max(0.1, min(dur - 0.1, dur * frac))
            frame_png = tmp / f"f_{idx}.png"
            subprocess.run([
                "ffmpeg", "-y", "-v", "error",
                "-ss", f"{ts:.2f}", "-i", str(video_path),
                "-frames:v", "1", "-vf", f"scale={tw}:{th}:force_original_aspect_ratio=decrease,pad={tw}:{th}:(ow-iw)/2:(oh-ih)/2",
                str(frame_png),
            ], check=True, timeout=30)
            if frame_png.exists():
                im = Image.open(frame_png).convert("RGB")
                col, row = idx % 3, idx // 3
                sheet.paste(im, (col * tw, row * th))
                draw.rectangle((col * tw + 8, row * th + 8, col * tw + 130, row * th + 38), fill=(0, 0, 0))
                draw.text((col * tw + 16, row * th + 15), f"{int(frac*100)}% ({ts:.1f}s)", fill=(255, 255, 255))

    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_jpg, quality=90)
    return out_jpg


def review_video(video_path: Path, is_short: bool = False) -> Dict[str, Any]:
    """Executa revisão técnica completa + gera folha de contato visual ao lado do MP4."""
    meta = probe_video(video_path)
    issues: List[str] = []
    if not meta["has_audio"]:
        issues.append("Vídeo sem faixa de áudio!")
    if is_short:
        if meta["duration"] < 45.0:
            issues.append(f"Short curto ({meta['duration']:.1f}s < 45s)")
    else:
        if meta["duration"] < 480.0:
            issues.append(f"Vídeo longo abaixo de 8 min ({meta['duration']:.1f}s)")
    if meta["width"] < 720 or meta["height"] < 720:
        issues.append(f"Resolução abaixo de HD ({meta['width']}x{meta['height']})")

    sheet_path = video_path.with_name(f"{video_path.stem}_qa_contact_sheet.jpg")
    generate_contact_sheet(video_path, sheet_path)
    return {"ok": len(issues) == 0, "meta": meta, "issues": issues, "contact_sheet": str(sheet_path)}
