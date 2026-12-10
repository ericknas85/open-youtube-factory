from pathlib import Path
import os
import yaml
from dotenv import load_dotenv

try:
    import truststore
    truststore.inject_into_ssl()
except Exception:
    pass

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def load_config() -> dict:
    config_path = BASE_DIR / "config.yaml"
    if not config_path.exists():
        fallback = BASE_DIR / "config.example.yaml"
        if fallback.exists():
            config_path = fallback
        else:
            raise FileNotFoundError(
                f"Arquivo config.yaml não encontrado em {BASE_DIR}. "
                "Copie config.example.yaml para config.yaml antes de rodar."
            )
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def get_channel_name(lang: str = "pt-BR") -> str:
    cfg = load_config()
    names = (cfg.get("project") or {}).get("channel_names") or {}
    return names.get(lang) or (cfg.get("project") or {}).get("name") or "Meu Canal"


def get_niche() -> str:
    cfg = load_config()
    return (cfg.get("project") or {}).get("niche") or "Documentários e Histórias Reais"


def get_env(key: str, default: str = "") -> str:
    return os.getenv(key, default).strip()
