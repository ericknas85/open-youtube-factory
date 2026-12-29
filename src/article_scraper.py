"""
Leitor de Artigos Completos para o Agente Pesquisador (powered by D4Vinci/Scrapling).
Extrai o texto limpo de artigos de notícias, blogs científicos ou relatórios financeiros
para enriquecer o dossiê do roteirista além de apenas títulos de RSS.
"""
from __future__ import annotations

import re
from typing import Optional


def fetch_article_text(url: str, max_chars: int = 4500) -> Optional[str]:
    """Lê o conteúdo principal de uma URL usando Scrapling (com fallback simples)."""
    if not url or not url.startswith("http"):
        return None
    try:
        from scrapling import Fetcher
        page = Fetcher.get(url, stealthy_headers=True, timeout=15)
        paragraphs = [p.strip() for p in page.css("article p::text, main p::text, p::text").getall() if len(p.strip()) > 40]
        if paragraphs:
            text = "\n\n".join(paragraphs)
            text = re.sub(r"\s+", " ", text).strip()
            return text[:max_chars]
    except Exception:
        pass
    return None
