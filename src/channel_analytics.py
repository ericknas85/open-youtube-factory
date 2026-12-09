"""
Painel Automático de Métricas — YouTube Data API v3 + YouTube Analytics API (PT-BR e EN-US).
Usa tokens OAuth de LEITURA separados (credentials/token_analytics_pt.json e _en.json)
para nunca interferir nos tokens de upload (token_pt.json / token_en.json).

Uso:
  python -m src.channel_analytics --langs pt-BR en-US --days 28
"""

import argparse
import json
from datetime import date, timedelta
from pathlib import Path
from typing import Dict, List

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from src.config import BASE_DIR, load_config

ANALYTICS_SCOPES = [
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
]


def _get_analytics_credentials(lang: str) -> Credentials:
    cfg = load_config()
    ch_cfg = cfg["youtube"]["channels"][lang]
    secrets_path = BASE_DIR / ch_cfg["client_secrets"]
    suffix = "pt" if lang.startswith("pt") else "en"
    token_path = BASE_DIR / "credentials" / f"token_analytics_{suffix}.json"

    if not secrets_path.exists():
        raise FileNotFoundError(f"Arquivo OAuth não encontrado: {secrets_path}")

    creds = None
    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), ANALYTICS_SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            print(f"\n[analytics][{lang}] Abrindo navegador para autorizar leitura de métricas do canal ({lang})...", flush=True)
            flow = InstalledAppFlow.from_client_secrets_file(str(secrets_path), ANALYTICS_SCOPES)
            creds = flow.run_local_server(port=0)
        token_path.parent.mkdir(parents=True, exist_ok=True)
        token_path.write_text(creds.to_json(), encoding="utf-8")

    return creds


def fetch_channel_report(lang: str, days: int = 28) -> dict:
    creds = _get_analytics_credentials(lang)
    yt = build("youtube", "v3", credentials=creds)
    yta = build("youtubeAnalytics", "v2", credentials=creds)

    # 1. Resumo atual do canal
    ch_resp = yt.channels().list(part="snippet,statistics", mine=True).execute()
    items = ch_resp.get("items") or []
    if not items:
        return {"lang": lang, "error": "Nenhum canal encontrado para esta conta."}

    ch = items[0]
    stats = ch.get("statistics", {})
    ch_info = {
        "channel_id": ch["id"],
        "title": ch["snippet"]["title"],
        "subscribers": int(stats.get("subscriberCount", 0)),
        "total_views": int(stats.get("viewCount", 0)),
        "video_count": int(stats.get("videoCount", 0)),
    }

    end_dt = date.today()
    start_dt = end_dt - timedelta(days=days)

    # 2. Métricas agregadas no período (views, watch time, retenção média, inscritos ganhos)
    agg = {}
    try:
        q_agg = yta.reports().query(
            ids="channel==MINE",
            startDate=start_dt.isoformat(),
            endDate=end_dt.isoformat(),
            metrics="views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained,subscribersLost,likes,comments",
        ).execute()
        rows = q_agg.get("rows") or []
        if rows:
            r = rows[0]
            agg = {
                "views": int(r[0]),
                "watch_minutes": round(float(r[1]), 1),
                "watch_hours": round(float(r[1]) / 60.0, 2),
                "avg_view_duration_sec": round(float(r[2]), 1),
                "avg_view_pct": round(float(r[3]), 1),
                "subs_gained": int(r[4]),
                "subs_lost": int(r[5]),
                "likes": int(r[6]),
                "comments": int(r[7]),
            }
    except Exception as exc:
        agg = {"error": str(exc)}

    # 3. Performance por vídeo (Top 15 do período)
    top_videos: List[dict] = []
    try:
        q_vid = yta.reports().query(
            ids="channel==MINE",
            startDate=start_dt.isoformat(),
            endDate=end_dt.isoformat(),
            dimensions="video",
            metrics="views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,likes,subscribersGained",
            sort="-views",
            maxResults=15,
        ).execute()
        vrows = q_vid.get("rows") or []
        vid_ids = [vr[0] for vr in vrows]
        titles_map: Dict[str, str] = {}
        if vid_ids:
            vmeta = yt.videos().list(part="snippet", id=",".join(vid_ids)).execute()
            for vm in vmeta.get("items", []):
                titles_map[vm["id"]] = vm["snippet"]["title"]

        for vr in vrows:
            vid = vr[0]
            top_videos.append({
                "video_id": vid,
                "title": titles_map.get(vid, vid),
                "views": int(vr[1]),
                "watch_minutes": round(float(vr[2]), 1),
                "avg_duration_sec": round(float(vr[3]), 1),
                "avg_view_pct": round(float(vr[4]), 1),
                "likes": int(vr[5]),
                "subs_gained": int(vr[6]),
            })
    except Exception as exc:
        top_videos = [{"error": str(exc)}]

    # 4. Origens de tráfego
    traffic: List[dict] = []
    try:
        q_tr = yta.reports().query(
            ids="channel==MINE",
            startDate=start_dt.isoformat(),
            endDate=end_dt.isoformat(),
            dimensions="insightTrafficSourceType",
            metrics="views,estimatedMinutesWatched",
            sort="-views",
            maxResults=8,
        ).execute()
        for tr in q_tr.get("rows") or []:
            traffic.append({"source": tr[0], "views": int(tr[1]), "watch_minutes": round(float(tr[2]), 1)})
    except Exception:
        pass

    return {
        "lang": lang,
        "period": f"{start_dt.isoformat()} -> {end_dt.isoformat()}",
        "channel": ch_info,
        "summary": agg,
        "top_videos": top_videos,
        "traffic_sources": traffic,
    }


def write_markdown_report(reports: List[dict]) -> Path:
    lines = [
        f"# Relatório Automático de Métricas — YouTube Analytics ({date.today().strftime('%d/%m/%Y')})",
        "",
    ]
    for rep in reports:
        ch = rep.get("channel", {})
        sm = rep.get("summary", {})
        lines += [
            f"## {ch.get('title', rep['lang'])} (`{rep['lang']}`)",
            f"- **Período:** {rep.get('period')} | **Inscritos totais:** {ch.get('subscribers', 0):,} | **Views totais:** {ch.get('total_views', 0):,} | **Vídeos:** {ch.get('video_count', 0)}",
        ]
        if sm and "error" not in sm:
            lines.append(
                f"- **No período:** **{sm.get('views', 0):,} views** · **{sm.get('watch_hours', 0)}h assistidas** · **Retenção média: {sm.get('avg_view_pct', 0)}%** ({sm.get('avg_view_duration_sec', 0)}s) · **+{sm.get('subs_gained', 0)} inscritos**"
            )
        elif sm.get("error"):
            lines.append(f"- *Aviso Analytics:* {sm['error']}")

        vids = [v for v in rep.get("top_videos", []) if "video_id" in v]
        if vids:
            lines += [
                "",
                "| Vídeo | Views | Retenção % | Duração Média | Watch (min) | Likes | +Inscritos |",
                "| :--- | :-: | :-: | :-: | :-: | :-: | :-: |",
            ]
            for v in vids:
                lines.append(
                    f"| {v['title'][:52]} | {v['views']:,} | **{v['avg_view_pct']}%** | {v['avg_duration_sec']}s | {v['watch_minutes']} | {v['likes']} | +{v['subs_gained']} |"
                )

        tr = rep.get("traffic_sources", [])
        if tr:
            lines += ["", "**Origens de Tráfego:** " + " · ".join(f"`{t['source']}` ({t['views']} views)" for t in tr)]
        lines += ["", "---", ""]

    out_md = BASE_DIR / "editorial" / "RELATORIO_ANALYTICS.md"
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text("\n".join(lines), encoding="utf-8")

    out_json = BASE_DIR / "data" / "analytics_latest.json"
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(reports, ensure_ascii=False, indent=2), encoding="utf-8")
    return out_md


def main():
    parser = argparse.ArgumentParser(description="Extrai métricas reais dos canais via YouTube Analytics API")
    parser.add_argument("--langs", nargs="+", default=["pt-BR", "en-US"], choices=["pt-BR", "en-US"])
    parser.add_argument("--days", type=int, default=28, help="Janela em dias (padrão: 28)")
    args = parser.parse_args()

    reports = []
    for lg in args.langs:
        print(f"\n[analytics] Coletando métricas de {lg} (últimos {args.days} dias)...", flush=True)
        reports.append(fetch_channel_report(lg, days=args.days))

    out_md = write_markdown_report(reports)
    print(f"\n[analytics] Relatório salvo em: {out_md}")
    print(out_md.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
