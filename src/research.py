import hashlib
import html
import re
from typing import List
import feedparser
import requests

from src.config import load_config
from src.db import save_topic

HIGH_INTEREST_KEYWORDS = {
    "black hole": 4.0,
    "james webb": 4.0,
    "jwst": 3.5,
    "mystery": 4.0,
    "mysterious": 4.0,
    "anomaly": 4.5,
    "exoplanet": 3.5,
    "alien": 4.0,
    "signal": 3.5,
    "mars": 3.0,
    "quantum": 3.5,
    "dark matter": 4.0,
    "dark energy": 4.0,
    "hidden": 3.0,
    "ancient": 3.0,
    "ocean": 2.5,
    "earth": 2.0,
    "sun": 2.5,
    "solar": 2.0,
    "galaxy": 3.0,
    "universe": 3.0,
    "discovery": 3.0,
    "impossible": 4.0,
    "strange": 3.5,
    "unexplained": 4.5,
    "asteroid": 3.0,
    "europa": 3.0,
    "titan": 3.0,
    "voyager": 3.5,
}


def _clean_html(text: str) -> str:
    if not text:
        return ""
    text = html.unescape(text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _fingerprint(title: str) -> str:
    norm = re.sub(r"[^a-z0-9]+", "", title.lower())
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()[:24]


def _score_topic(title: str, summary: str) -> float:
    blob = f"{title} {summary}".lower()
    score = 1.0
    for kw, weight in HIGH_INTEREST_KEYWORDS.items():
        if kw in blob:
            score += weight
    if "?" in title:
        score += 1.5
    if len(summary) > 120:
        score += 1.0
    return round(score, 2)


def fetch_new_topics(limit_per_feed: int = 8) -> List[dict]:
    cfg = load_config()
    feeds = cfg.get("research", {}).get("rss_feeds", [])
    headers = {"User-Agent": "CanalDarkResearchBot/1.0 (+https://example.local)"}
    saved: List[dict] = []

    for feed_info in feeds:
        source_name = feed_info["name"]
        url = feed_info["url"]
        try:
            resp = requests.get(url, headers=headers, timeout=15)
            resp.raise_for_status()
            parsed = feedparser.parse(resp.content)
        except Exception as exc:
            print(f"[research] Aviso: falha ao ler feed '{source_name}': {exc}")
            continue

        for entry in parsed.entries[:limit_per_feed]:
            title = _clean_html(entry.get("title", ""))
            summary = _clean_html(entry.get("summary", "") or entry.get("description", ""))
            link = entry.get("link", "")
            if not title or len(title) < 15:
                continue

            fp = _fingerprint(title)
            score = _score_topic(title, summary)
            topic_id = save_topic(
                fingerprint=fp,
                source=source_name,
                title=title,
                summary=summary[:1200],
                url=link,
                score=score,
            )
            if topic_id:
                saved.append(
                    {
                        "id": topic_id,
                        "source": source_name,
                        "title": title,
                        "score": score,
                        "url": link,
                    }
                )

    # Opcional: consulta arXiv apenas se research.enable_arxiv: true no config.yaml
    if bool((cfg.get("research") or {}).get("enable_arxiv", False)):
        saved.extend(fetch_arxiv_topics(limit=5))
    saved.sort(key=lambda x: x["score"], reverse=True)
    return saved


def fetch_arxiv_topics(limit: int = 5) -> List[dict]:
    """
    Consulta a API pública gratuita da arXiv (sem chave) para descobertas recentes em astrofísica.
    """
    saved: List[dict] = []
    try:
        resp = requests.get(
            "http://export.arxiv.org/api/query",
            params={
                "search_query": "cat:astro-ph.GA OR cat:astro-ph.EP OR cat:physics.pop-ph",
                "sortBy": "submittedDate",
                "sortOrder": "descending",
                "max_results": limit,
            },
            headers={"User-Agent": "CanalDarkResearchBot/1.0"},
            timeout=15,
        )
        resp.raise_for_status()
        parsed = feedparser.parse(resp.content)
        for entry in parsed.entries:
            title = _clean_html(entry.get("title", ""))
            summary = _clean_html(entry.get("summary", ""))
            link = entry.get("link", "")
            if not title or len(title) < 15:
                continue
            fp = _fingerprint(title)
            score = _score_topic(title, summary)
            topic_id = save_topic(
                fingerprint=fp,
                source="arXiv Astrophysics",
                title=title,
                summary=summary[:1200],
                url=link,
                score=score,
            )
            if topic_id:
                saved.append(
                    {
                        "id": topic_id,
                        "source": "arXiv Astrophysics",
                        "title": title,
                        "score": score,
                        "url": link,
                    }
                )
    except Exception as exc:
        print(f"[research] Aviso: falha ao consultar arXiv: {exc}")
    return saved


def enrich_topic_with_arxiv(topic: dict, max_papers: int = 3) -> str:
    """
    Busca artigos científicos reais publicados no arXiv (100% gratuito, sem chave)
    relacionados ao tema do episódio para enriquecer o Agente 1 (Pesquisador).
    """
    raw_q = re.sub(r"[^a-zA-Z0-9\s]", " ", topic.get("title", ""))
    words = [w for w in raw_q.split() if len(w) >= 4][:4]
    if not words:
        return ""
    query = " AND ".join(f"all:{w}" for w in words)
    try:
        resp = requests.get(
            "http://export.arxiv.org/api/query",
            params={"search_query": query, "sortBy": "relevance", "max_results": max_papers},
            headers={"User-Agent": "CanalDarkResearchBot/1.0"},
            timeout=12,
        )
        resp.raise_for_status()
        parsed = feedparser.parse(resp.content)
        lines = []
        for e in parsed.entries[:max_papers]:
            t = _clean_html(e.get("title", ""))
            yr = (e.get("published") or "")[:4]
            s = _clean_html(e.get("summary", ""))[:220]
            if t:
                lines.append(f"- [{yr}] {t}: {s}...")
        return "\n".join(lines)
    except Exception:
        return ""


def enrich_topic_with_wikipedia(topic: dict, lang: str = "en") -> str:
    """
    Consulta a Wikipedia REST API (grátis, sem chave) para anexar contexto factual verificado
    ao roteiro e reduzir risco de erro de datas/números.
    """
    query = topic.get("title", "").strip()
    if not query:
        return ""
    wiki_lang = "pt" if lang.startswith("pt") else "en"
    headers = {"User-Agent": "CanalDarkResearchBot/1.0 (https://example.local)"}
    try:
        search_resp = requests.get(
            f"https://{wiki_lang}.wikipedia.org/w/api.php",
            headers=headers,
            params={
                "action": "query",
                "list": "search",
                "srsearch": " ".join(query.split()[:6]),
                "srlimit": 1,
                "format": "json",
            },
            timeout=10,
        )
        search_resp.raise_for_status()
        hits = search_resp.json().get("query", {}).get("search", [])
        if not hits:
            return ""
        page_title = hits[0]["title"].replace(" ", "_")
        sum_resp = requests.get(
            f"https://{wiki_lang}.wikipedia.org/api/rest_v1/page/summary/{page_title}",
            headers=headers,
            timeout=10,
        )
        sum_resp.raise_for_status()
        data = sum_resp.json()
        extract = data.get("extract", "")
        page_url = data.get("content_urls", {}).get("desktop", {}).get("page", "")
        if extract:
            return f"Contexto Wikipedia ({hits[0]['title']} - {page_url}): {extract[:700]}"
    except Exception:
        pass
    return ""
