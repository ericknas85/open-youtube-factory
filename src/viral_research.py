"""
Radar Viral de Concorrentes (yt-dlp + Cálculo de Outliers reais):
Coleta os últimos 25 vídeos dos maiores canais de Espaço & Ciência (EN-US e PT-BR),
calcula o multiplicador de views sobre a mediana de cada canal (Outlier Score)
e salva o relatório em editorial/yt_dlp_viral_research.json.
"""

import json
import statistics
from pathlib import Path
import yt_dlp

from src.config import BASE_DIR


CHANNELS = [
    ("EN", "Astrum",           "https://www.youtube.com/@astrumspace/videos"),
    ("EN", "SEA",              "https://www.youtube.com/@SEA_space/videos"),
    ("EN", "Cool Worlds",      "https://www.youtube.com/@CoolWorldsLab/videos"),
    ("EN", "Kurzgesagt",       "https://www.youtube.com/@kurzgesagt/videos"),
    ("EN", "Veritasium",       "https://www.youtube.com/@veritasium/videos"),
    ("EN", "Epic Spaceman",    "https://www.youtube.com/@EpicSpaceman/videos"),
    ("EN", "Anton Petrov",     "https://www.youtube.com/@whatdamath/videos"),
    ("PT", "Ciencia Todo Dia", "https://www.youtube.com/@CienciaTodoDia/videos"),
    ("PT", "Space Today",      "https://www.youtube.com/@SpaceToday/videos"),
    ("PT", "Ponto em Comum",   "https://www.youtube.com/@PontoEmComum/videos"),
]


def run_viral_scan(playlist_end: int = 35) -> dict:
    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "extract_flat": True,
        "playlistend": playlist_end,
        "nocheckcertificate": True,
    }

    all_outliers = []
    channel_stats = []

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        for lang, name, url in CHANNELS:
            try:
                info = ydl.extract_info(url, download=False)
                entries = [e for e in (info.get("entries") or []) if e and e.get("view_count")]
                views = [int(e["view_count"]) for e in entries]
                if not views:
                    print(f"[AVISO] Sem views para {name}", flush=True)
                    continue
                med = statistics.median(views)
                channel_stats.append({
                    "lang": lang,
                    "channel": name,
                    "count": len(views),
                    "median_views": int(med),
                })
                for e in entries:
                    vc = int(e["view_count"])
                    ratio = round(vc / max(med, 1), 2)
                    if ratio >= 1.4:
                        all_outliers.append({
                            "lang": lang,
                            "channel": name,
                            "title": e.get("title", ""),
                            "views": vc,
                            "median": int(med),
                            "multiplier": ratio,
                            "duration": e.get("duration"),
                            "url": f"https://www.youtube.com/watch?v={e.get('id')}",
                        })
                print(f"[OK] {name} ({lang}): {len(views)} vídeos | Mediana: {int(med):,} views", flush=True)
            except Exception as exc:
                print(f"[ERRO] {name}: {exc}", flush=True)

    all_outliers.sort(key=lambda x: x["multiplier"], reverse=True)
    result = {
        "channels": channel_stats,
        "top_outliers": all_outliers[:50],
    }
    out_file = BASE_DIR / "editorial" / "yt_dlp_viral_research.json"
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"\n=== TOP 20 OUTLIERS REAIS ({len(all_outliers)} encontrados) ===")
    for idx, o in enumerate(all_outliers[:20], 1):
        print(f"{idx:02d}. [{o['lang']}] {o['multiplier']}x ({o['views']:,} views) | {o['channel']} | {o['title']}")

    return result


if __name__ == "__main__":
    run_viral_scan()
