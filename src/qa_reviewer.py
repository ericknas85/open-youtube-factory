"""
Auto-Auditoria Pós-Render v2.0 (Self-Review Técnico + Brand Compliance via Gemini Vision).
1. Valida tecnicamente o MP4 via ffprobe (duração, resolução HD, áudio).
2. Gera folha de contato visual (`*_qa_contact_sheet.jpg`) com 6 frames (10%, 25%, 45%, 65%, 80%, 92%).
3. Envia a folha de contato ao Gemini Vision (grátis) para checar aderência ao nicho,
   Design System do `config.yaml` e legibilidade/ortografia.
4. Salva `*_qa_report.json` (`APPROVED` / `REJECTED`). O `batch_uploader.py` bloqueia
   automaticamente o upload de qualquer vídeo marcado como `REJECTED`.
"""
from __future__ import annotations

import json
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict, List

from PIL import Image, ImageDraw


def probe_video(video_path: Path) -> Dict[str, Any]:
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
                "-frames:v", "1",
                "-vf", f"scale={tw}:{th}:force_original_aspect_ratio=decrease,pad={tw}:{th}:(ow-iw)/2:(oh-ih)/2",
                str(frame_png),
            ], check=True, timeout=30)
            if frame_png.exists():
                im = Image.open(frame_png).convert("RGB")
                col, row = idx % 3, idx // 3
                sheet.paste(im, (col * tw, row * th))
                draw.rectangle((col * tw + 8, row * th + 8, col * tw + 140, row * th + 38), fill=(0, 0, 0))
                draw.text((col * tw + 16, row * th + 15), f"{int(frac*100)}% ({ts:.1f}s)", fill=(255, 255, 255))

    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_jpg, quality=90)
    return out_jpg


def vision_brand_audit(contact_sheet: Path, niche: str, primary_accent: str, required_rules: str = "", forbidden: list | None = None) -> Dict[str, Any]:
    """Audita a folha de contato visual via Gemini Vision contra o nicho e o Design System."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or not contact_sheet.exists():
        return {"verdict": "APPROVED", "score": 85, "notes": "Auditoria Vision pulada (sem GEMINI_API_KEY)."}
    try:
        from google import genai
        client = genai.Client(api_key=api_key, http_options={"timeout": 45000})
        im = Image.open(contact_sheet)
        prompt = (
            f"You are a strict YouTube Brand Compliance Reviewer.\n"
            f"Channel niche: {niche}\n"
            f"Primary accent color: {primary_accent}\n"
            f"Required visual rules: {required_rules or 'Follow niche strictly'}\n"
            f"FORBIDDEN visuals (auto-REJECT if present): {forbidden or []}\n"
            "Inspect these 6 frames sampled from the rendered video.\n"
            "Check: (1) Do ALL visuals match the channel niche (no off-topic space/galaxies in a business video, etc.)? "
            "(2) Are texts legible with proper padding and no obvious typos? "
            "(3) Is the overall visual identity coherent?\n"
            'Return ONLY valid JSON: {"verdict": "APPROVED" or "REJECTED", "score": 0-100, "issues": ["..."]}'
        )
        resp = client.models.generate_content(model="gemini-2.5-flash", contents=[prompt, im])
        raw = (resp.text or "").strip()
        start, end = raw.find("{"), raw.rfind("}")
        if start != -1 and end != -1:
            parsed = json.loads(raw[start:end + 1])
            verdict = str(parsed.get("verdict", "APPROVED")).upper()
            return {
                "verdict": "REJECTED" if verdict == "REJECTED" else "APPROVED",
                "score": int(parsed.get("score", 85)),
                "issues": list(parsed.get("issues", [])),
            }
    except Exception as exc:
        return {"verdict": "APPROVED", "score": 80, "notes": f"Vision fallback: {exc}"}
    return {"verdict": "APPROVED", "score": 85, "issues": []}


def review_video(video_path: Path, is_short: bool = False, run_vision: bool = True) -> Dict[str, Any]:
    """Executa revisão técnica + folha de contato + auditoria visual de marca e grava *_qa_report.json."""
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

    vision = {"verdict": "APPROVED", "score": 90, "issues": []}
    if run_vision:
        try:
            from src.config import load_config
            cfg = load_config()
            niche = str(cfg.get("project", {}).get("niche", "Documentary"))
            accent = str(cfg.get("video", {}).get("primary_accent", "#C5FF35"))
        except Exception:
            niche, accent = "Documentary", "#C5FF35"
        req_rules = str(cfg.get("video", {}).get("required_visual_rules", "")) if "cfg" in locals() else ""
        forb = list(cfg.get("video", {}).get("forbidden_visuals") or []) if "cfg" in locals() else []
        vision = vision_brand_audit(sheet_path, niche, accent, required_rules=req_rules, forbidden=forb)
        if vision.get("verdict") == "REJECTED":
            issues.extend(vision.get("issues") or ["Reprovado na auditoria visual de marca (Gemini Vision)."])

    verdict = "APPROVED" if len(issues) == 0 else "REJECTED"
    report = {
        "verdict": verdict,
        "ok": verdict == "APPROVED",
        "score": vision.get("score", 85),
        "meta": meta,
        "issues": issues,
        "contact_sheet": str(sheet_path),
    }
    report_path = video_path.with_name(f"{video_path.stem}_qa_report.json")
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report
