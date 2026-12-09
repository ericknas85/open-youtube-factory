"""
Agendador Automático em Lote via YouTube Data API v3 (PT-BR e EN-US):
- Lê todos os episódios concluídos em output/<data>_<slug>/<lang>/ (com metadata.json + *_long.mp4)
- Deduplica automaticamente (sempre usa a versão mais recente de cada slug) e ignora trailers
- Agenda Vídeos Longos em Seg / Qua / Sex (18h BRT no PT-BR | 14h BRT no EN-US)
- Agenda 2 Shorts por episódio (1 Short por dia, 12h BRT no PT-BR | 11h BRT no EN-US)
- Salva log permanente em data/upload_schedule_log.json (100% idempotente: nunca sobe duplicado!)

Exemplos:
  python -m src.batch_uploader --dry-run
  python -m src.batch_uploader --langs pt-BR --limit 1
  python -m src.batch_uploader --langs pt-BR en-US --start-date 2026-12-09
"""

import argparse
import json
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional

from src.config import BASE_DIR
from src.youtube_uploader import upload_video

LOG_FILE = BASE_DIR / "data" / "upload_schedule_log.json"

# Horários em UTC (BRT = UTC-3)
LONG_TIME_UTC = {
    "pt-BR": "21:00:00Z",  # 18:00 BRT
    "en-US": "17:00:00Z",  # 14:00 BRT / 12:00 EST
}
SHORT_TIME_UTC = {
    "pt-BR": "15:00:00Z",  # 12:00 BRT
    "en-US": "14:00:00Z",  # 11:00 BRT / 09:00 EST
}
LONG_WEEKDAYS = {0, 2, 4}  # Segunda (0), Quarta (2), Sexta (4)


def _load_log() -> dict:
    if LOG_FILE.exists():
        try:
            return json.loads(LOG_FILE.read_text(encoding="utf-8"))
        except Exception:
            return {"uploaded": {}}
    return {"uploaded": {}}


def _save_log(log_data: dict) -> None:
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    LOG_FILE.write_text(json.dumps(log_data, ensure_ascii=False, indent=2), encoding="utf-8")


def discover_ready_episodes(langs: List[str], min_date_prefix: str = "2026-12-08") -> Dict[str, List[dict]]:
    """
    Descobre pacotes completos em output/ (padrão v7.0+ a partir de min_date_prefix),
    deduplicando pelo slug mais recente de cada idioma e ignorando trailers.
    """
    out_root = BASE_DIR / "output"
    by_lang_slug: Dict[str, Dict[str, dict]] = {lg: {} for lg in langs}

    if not out_root.exists():
        return {lg: [] for lg in langs}

    folders = sorted([p for p in out_root.iterdir() if p.is_dir()], key=lambda p: p.name)
    for folder in folders:
        if "trailer" in folder.name.lower():
            continue
        if min_date_prefix and folder.name < min_date_prefix:
            continue

        for lg in langs:
            ldir = folder / lg
            meta_file = ldir / "metadata.json"
            if not meta_file.exists():
                continue
            try:
                meta = json.loads(meta_file.read_text(encoding="utf-8"))
            except Exception:
                continue

            slug = meta.get("slug") or folder.name
            long_mp4 = ldir / f"{slug}_long.mp4"
            if not long_mp4.exists() or long_mp4.stat().st_size < 10_000_000:
                continue

            thumb_jpg = ldir / f"{slug}_thumbnail.jpg"
            shorts_list = []
            for idx, s_meta in enumerate(meta.get("shorts", []), start=1):
                s_mp4 = ldir / f"{slug}_short_{idx}.mp4"
                if s_mp4.exists() and s_mp4.stat().st_size > 500_000:
                    shorts_list.append({
                        "index": idx,
                        "mp4": s_mp4,
                        "title": s_meta.get("title", f"Short #{idx} #shorts"),
                        "description": s_meta.get("description", "#shorts"),
                        "tags": s_meta.get("tags", ["shorts", "space", "science"]),
                    })

            by_lang_slug[lg][slug] = {
                "folder": folder.name,
                "lang": lg,
                "slug": slug,
                "long_mp4": long_mp4,
                "thumb_jpg": thumb_jpg if thumb_jpg.exists() else None,
                "long_title": meta["long_video"]["title"],
                "long_description": meta["long_video"]["description"],
                "long_tags": meta["long_video"].get("tags", []),
                "shorts": shorts_list,
            }

    return {lg: list(by_lang_slug[lg].values()) for lg in langs}


def _next_long_date(cur: date, used_long_dates: set) -> date:
    d = cur
    while d.weekday() not in LONG_WEEKDAYS or d in used_long_dates:
        d += timedelta(days=1)
    return d


def _next_short_date(cur: date, used_short_dates: set) -> date:
    d = cur
    while d in used_short_dates:
        d += timedelta(days=1)
    return d


def build_schedule_plan(
    episodes_by_lang: Dict[str, List[dict]],
    start_date: date,
    include_shorts: bool = True,
    uploaded_map: Optional[Dict[str, dict]] = None,
) -> List[dict]:
    uploaded_map = uploaded_map or {}
    uploaded_keys = set(uploaded_map.keys())
    plan: List[dict] = []

    for lg, eps in episodes_by_lang.items():
        # Pré-carrega TODAS as datas já agendadas no log para nunca colidir no mesmo dia
        used_long: set = set()
        used_short: set = set()
        for entry in uploaded_map.values():
            if entry.get("lang") != lg:
                continue
            iso = entry.get("publish_at_iso", "")
            if len(iso) >= 10:
                try:
                    dt = datetime.strptime(iso[:10], "%Y-%m-%d").date()
                    if entry.get("kind") == "short":
                        used_short.add(dt)
                    else:
                        used_long.add(dt)
                except Exception:
                    pass

        cursor_long = max(start_date, max(used_long) + timedelta(days=1)) if used_long else start_date
        cursor_short_floor = max(start_date, max(used_short) + timedelta(days=1)) if used_short else start_date

        for ep in eps:
            long_key = f"{lg}::{ep['slug']}::long"
            if long_key in uploaded_keys:
                # Episódio já tem vídeo longo agendado; recupera a data dele só para ancorar shorts pendentes
                prev_iso = uploaded_map[long_key].get("publish_at_iso", "")
                try:
                    long_day = datetime.strptime(prev_iso[:10], "%Y-%m-%d").date()
                except Exception:
                    long_day = cursor_long
            else:
                long_day = _next_long_date(cursor_long, used_long)
                used_long.add(long_day)
                cursor_long = long_day + timedelta(days=1)
                plan.append({
                    "key": long_key,
                    "kind": "long",
                    "lang": lg,
                    "slug": ep["slug"],
                    "mp4": ep["long_mp4"],
                    "thumb": ep["thumb_jpg"],
                    "title": ep["long_title"],
                    "description": ep["long_description"],
                    "tags": ep["long_tags"],
                    "publish_at_iso": f"{long_day.isoformat()}T{LONG_TIME_UTC[lg]}",
                    "local_label": f"{long_day.strftime('%d/%m (%a)')} {'18:00' if lg == 'pt-BR' else '14:00'} BRT",
                })

            if include_shorts:
                s_cursor = max(long_day + timedelta(days=1), cursor_short_floor)
                for sh in ep["shorts"]:
                    s_key = f"{lg}::{ep['slug']}::short_{sh['index']}"
                    if s_key in uploaded_keys:
                        continue
                    s_day = _next_short_date(s_cursor, used_short)
                    used_short.add(s_day)
                    s_cursor = s_day + timedelta(days=1)
                    cursor_short_floor = max(cursor_short_floor, s_cursor)
                    plan.append({
                        "key": s_key,
                        "kind": "short",
                        "lang": lg,
                        "slug": ep["slug"],
                        "mp4": sh["mp4"],
                        "thumb": None,
                        "title": sh["title"],
                        "description": sh["description"],
                        "tags": sh["tags"],
                        "publish_at_iso": f"{s_day.isoformat()}T{SHORT_TIME_UTC[lg]}",
                        "local_label": f"{s_day.strftime('%d/%m (%a)')} {'12:00' if lg == 'pt-BR' else '11:00'} BRT",
                    })

    return plan


def main():
    parser = argparse.ArgumentParser(description="Agendador Automático YouTube Data API v3 (PT-BR e EN-US)")
    parser.add_argument("--langs", nargs="+", default=["pt-BR", "en-US"], choices=["pt-BR", "en-US"])
    parser.add_argument("--start-date", type=str, default=None, help="Data inicial YYYY-MM-DD (padrão: amanhã)")
    parser.add_argument("--min-folder-date", type=str, default="2026-12-08", help="Ignora pastas anteriores a esta data")
    parser.add_argument("--only-long", action="store_true", help="Agendar apenas vídeos longos")
    parser.add_argument("--limit", type=int, default=0, help="Limitar a N vídeos (ex: --limit 1 para teste)")
    parser.add_argument("--dry-run", action="store_true", help="Apenas mostra a grade sem fazer upload")
    args = parser.parse_args()

    start_dt = (
        datetime.strptime(args.start_date, "%Y-%m-%d").date()
        if args.start_date
        else (date.today() + timedelta(days=1))
    )

    log_data = _load_log()
    uploaded_map = log_data.get("uploaded", {})

    eps = discover_ready_episodes(langs=args.langs, min_date_prefix=args.min_folder_date)
    plan = build_schedule_plan(
        episodes_by_lang=eps,
        start_date=start_dt,
        include_shorts=(not args.only_long),
        uploaded_map=uploaded_map,
    )

    if args.limit > 0:
        plan = plan[: args.limit]

    print(f"\n=== GRADE AUTOMÁTICA DE PUBLICAÇÃO ({len(plan)} vídeos pendentes) ===")
    for i, item in enumerate(plan, 1):
        print(
            f"{i:02d}. [{item['lang']}] [{item['kind'].upper():5s}] {item['local_label']} ({item['publish_at_iso']}) | {item['title']}"
        )

    if args.dry_run or not plan:
        if not plan:
            print("\nNenhum vídeo novo pendente para agendar.")
        else:
            print("\n[DRY-RUN] Nenhum upload foi enviado. Remova --dry-run para agendar via YouTube API.")
        return

    print("\nIniciando uploads agendados via YouTube Data API v3...")
    for i, item in enumerate(plan, 1):
        print(f"\n[{i}/{len(plan)}] Enviando [{item['lang']}] {item['title']} -> agendado p/ {item['publish_at_iso']}...")
        try:
            vid_id = upload_video(
                video_path=item["mp4"],
                title=item["title"],
                description=item["description"],
                tags=item["tags"],
                lang=item["lang"],
                thumbnail_path=item["thumb"],
                privacy_status="private",
                publish_at_iso=item["publish_at_iso"],
            )
            log_data.setdefault("uploaded", {})[item["key"]] = {
                "video_id": vid_id,
                "lang": item["lang"],
                "kind": item["kind"],
                "title": item["title"],
                "publish_at_iso": item["publish_at_iso"],
                "studio_url": f"https://studio.youtube.com/video/{vid_id}/edit",
                "uploaded_at": datetime.now().isoformat(),
            }
            _save_log(log_data)
        except Exception as exc:
            print(f"[ERRO] Falha ao enviar {item['key']}: {exc}", flush=True)


if __name__ == "__main__":
    main()
