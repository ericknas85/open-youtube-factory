from pathlib import Path
from typing import List, Optional
import requests
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

from src.config import BASE_DIR, get_env, load_config

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def get_youtube_service(lang: str = "pt-BR"):
    cfg = load_config()
    ch_cfg = cfg["youtube"]["channels"][lang]
    secrets_path = BASE_DIR / ch_cfg["client_secrets"]
    token_path = BASE_DIR / ch_cfg["token_file"]

    if not secrets_path.exists():
        raise FileNotFoundError(
            f"Arquivo OAuth não encontrado em {secrets_path}. "
            "Baixe o client_secret.json no Google Cloud Console (YouTube Data API v3) conforme o README.md."
        )

    creds = None
    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(str(secrets_path), SCOPES)
            creds = flow.run_local_server(port=0)
        token_path.parent.mkdir(parents=True, exist_ok=True)
        token_path.write_text(creds.to_json(), encoding="utf-8")

    return build("youtube", "v3", credentials=creds)


def upload_video(
    video_path: Path,
    title: str,
    description: str,
    tags: List[str],
    lang: str = "pt-BR",
    thumbnail_path: Optional[Path] = None,
    privacy_status: Optional[str] = None,
    publish_at_iso: Optional[str] = None,
) -> str:
    """
    Faz upload do vídeo para o YouTube via YouTube Data API v3.
    Por padrão sobe como 'private' (rascunho para revisão rápida em 1 clique no YouTube Studio).
    """
    cfg = load_config()
    yt_cfg = cfg["youtube"]
    privacy = privacy_status or yt_cfg.get("default_privacy", "private")

    service = get_youtube_service(lang=lang)
    body = {
        "snippet": {
            "title": title.replace("<", "").replace(">", "")[:100],
            "description": description.replace("<", "").replace(">", "")[:4900],
            "tags": tags[:15],
            "categoryId": str(yt_cfg.get("category_id", "28")),
            "defaultLanguage": lang,
        },
        "status": {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": bool(yt_cfg.get("made_for_kids", False)),
            "containsSyntheticMedia": bool(yt_cfg.get("contains_synthetic_media", True)),
        },
    }
    if publish_at_iso and privacy == "private":
        body["status"]["publishAt"] = publish_at_iso

    media = MediaFileUpload(str(video_path), chunksize=4 * 1024 * 1024, resumable=True)
    request = service.videos().insert(part="snippet,status", body=body, media_body=media)

    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"[youtube] Upload {video_path.name}: {int(status.progress() * 100)}%")

    video_id = response["id"]
    print(f"[youtube] Upload concluído! https://studio.youtube.com/video/{video_id}/edit")

    if thumbnail_path and thumbnail_path.exists():
        try:
            service.thumbnails().set(
                videoId=video_id,
                media_body=MediaFileUpload(str(thumbnail_path)),
            ).execute()
            print(f"[youtube] Thumbnail enviada para {video_id}")
        except Exception as exc:
            print(f"[youtube] Aviso: não foi possível enviar thumbnail (conta precisa estar verificada): {exc}")

    return video_id


def notify_telegram(message: str) -> None:
    """Envia alerta opcional no Telegram quando um novo pacote estiver pronto para revisão."""
    token = get_env("TELEGRAM_BOT_TOKEN")
    chat_id = get_env("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        return
    try:
        requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json={"chat_id": chat_id, "text": message},
            timeout=10,
        )
    except Exception as exc:
        print(f"[telegram] Falha ao notificar: {exc}")
