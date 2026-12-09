"""
Ferramentas de QA Editorial & Otimização para YouTube
Adaptadas do repositório MIT Jakeschincariol/youtube-agent-skill + regras dos PDFs (Nov/2026).
Suporta EN-US e PT-BR sem dependências externas.
"""

import csv
import json
import re
import statistics
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from src.config import BASE_DIR

FILLER_EN = {
    "basically", "actually", "literally", "just", "really", "very", "so",
    "guys", "hey", "welcome", "today", "video", "channel", "subscribe",
}
FILLER_PT = {
    "basicamente", "literalmente", "realmente", "galera", "pessoal", "olá",
    "ola", "oi", "hoje", "vídeo", "video", "canal", "inscreva", "bem-vindos",
}

VAGUE_EN = {
    "amazing", "incredible", "insane", "crazy", "huge", "massive", "ultimate",
    "best", "powerful", "secret", "revolutionary", "mindblowing", "epic", "everything",
}
VAGUE_PT = {
    "incrível", "incrivel", "insano", "louco", "enorme", "melhor", "segredo",
    "revolucionário", "revolucionario", "épico", "epico", "tudo", "chocante",
}

STOP_EN = {
    "the", "a", "an", "of", "for", "to", "in", "on", "and", "or", "is", "are",
    "with", "your", "you", "my", "this", "that", "it", "how", "what", "why",
}
STOP_PT = {
    "o", "a", "os", "as", "um", "uma", "de", "do", "da", "dos", "das", "para",
    "pra", "em", "no", "na", "e", "ou", "é", "com", "seu", "sua", "que", "como", "por",
}


def load_hook_formulas() -> List[dict]:
    path = BASE_DIR / "templates" / "hooks.json"
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data.get("hooks", [])
    except Exception:
        return []


def load_voice_guide() -> str:
    path = BASE_DIR / "templates" / "voice.md"
    if path.exists():
        return path.read_text(encoding="utf-8")
    return ""


def _words(text: str) -> List[str]:
    return re.findall(r"[a-zA-ZÀ-ÿ0-9']+", text.lower())


def score_hook(hook: str, lang: str = "pt-BR") -> dict:
    """
    Pontua um gancho de 0 a 100 em 5 propriedades (60% média + 40% elo mais fraco),
    seguindo a metodologia do hookscore.py do youtube-agent-skill.
    """
    h = hook.strip()
    ws = _words(h)
    n = len(ws)
    fillers = FILLER_PT if lang.startswith("pt") else FILLER_EN

    # 1. Brevidade / Ritmo (ideal: 10 a 26 palavras nos primeiros segundos)
    if 10 <= n <= 26:
        brevity = 95
    elif 6 <= n < 10 or 26 < n <= 35:
        brevity = 75
    else:
        brevity = 45

    # 2. Especificidade (números, anos, nomes próprios ou termos concretos)
    has_num = bool(re.search(r"\d+", h))
    caps_mid = len(re.findall(r"(?<!^)\b[A-ZÀ-Ý][a-zà-ÿ]{2,}\b", h))
    specificity = min(100, 45 + (30 if has_num else 0) + min(25, caps_mid * 12))

    # 3. Abertura limpa (sem "olá pessoal", "no vídeo de hoje", "hey guys")
    first_five = set(ws[:6])
    filler_hits = len(first_five & fillers)
    clean_open = max(10, 100 - filler_hits * 35)

    # 4. Tensão / Contradição / Curiosidade
    tension_markers = (
        ["mas", "porém", "nunca", "impossível", "errado", "ninguém", "escondido", "desafia", "não deveria", "?"]
        if lang.startswith("pt")
        else ["but", "yet", "never", "impossible", "wrong", "nobody", "hidden", "breaks", "shouldn't", "should not", "?"]
    )
    h_low = h.lower()
    tension_hits = sum(1 for m in tension_markers if m in h_low)
    tension = min(100, 40 + tension_hits * 25)

    # 5. Clareza (sentença direta, sem excesso de pontuação confusa)
    sentences = [s for s in re.split(r"[.!?]+", h) if s.strip()]
    clarity = 90 if 1 <= len(sentences) <= 2 else 65

    props = {
        "brevity": brevity,
        "specificity": specificity,
        "clean_open": clean_open,
        "tension": tension,
        "clarity": clarity,
    }
    vals = list(props.values())
    mean_v = sum(vals) / len(vals)
    weakest = min(vals)
    final_score = round(0.6 * mean_v + 0.4 * weakest, 1)

    return {
        "hook": h,
        "score": final_score,
        "weakest": min(props, key=props.get),
        "properties": props,
    }


def pick_best_hook(candidates: List[str], lang: str = "pt-BR") -> dict:
    scored = [score_hook(c, lang=lang) for c in candidates if c and c.strip()]
    if not scored:
        return {"hook": "", "score": 0.0, "weakest": "empty", "properties": {}}
    scored.sort(key=lambda x: x["score"], reverse=True)
    return scored[0]


def lint_title_thumb(title: str, thumb_text: str, lang: str = "pt-BR") -> dict:
    """
    Valida Título + Thumbnail como um único par de clique (title.py adaptado p/ PT-BR e EN-US):
    - Checa truncamento Mobile (40 chars) e Desktop (60 chars)
    - Checa duplicação de palavras entre Título e Thumbnail
    - Checa excesso de palavras na Thumbnail (ideal <= 4 palavras)
    - Checa palavras vagas/clickbait vazio
    """
    t = title.strip()
    th = (thumb_text or "").strip()
    stop = STOP_PT if lang.startswith("pt") else STOP_EN
    vague = VAGUE_PT if lang.startswith("pt") else VAGUE_EN

    t_words = set(_words(t)) - stop
    th_words = set(_words(th)) - stop
    overlap = sorted(t_words & th_words)

    warnings = []
    if len(t) > 100:
        warnings.append(f"Título excede o limite do YouTube (100 chars): {len(t)}")
    elif len(t) > 65:
        warnings.append(f"Título pode truncar no desktop (>60 chars): {len(t)}")
    if len(_words(th)) > 4:
        warnings.append(f"Texto da thumbnail tem {len(_words(th))} palavras (recomendado: 2 a 4).")
    if overlap:
        warnings.append(f"Título e thumbnail repetem palavras ({', '.join(overlap)}) — ideal complementar.")
    vague_hits = sorted(t_words & vague)
    if vague_hits:
        warnings.append(f"Palavras vagas no título ({', '.join(vague_hits)}) — prefira fatos concretos.")

    score = max(0, 100 - len(warnings) * 18)
    return {
        "title": t,
        "title_length": len(t),
        "mobile_safe_prefix": t[:40],
        "thumb_text": th,
        "overlap_words": overlap,
        "warnings": warnings,
        "score": score,
    }


def sanitize_for_tts(text: str) -> str:
    """
    Limpa o texto antes da narração por IA (regra dos PDFs 1 e 5):
    - Remove rótulos entre colchetes [CENA 1], [TEXTO NA TELA], [CONFERIR]
    - Remove URLs e markdown
    - Converte palavras inteiras em MAIÚSCULAS (>4 letras) para minúsculas para o TTS não soletrar
    """
    clean = re.sub(r"\[[^\]]+\]", " ", text)
    clean = re.sub(r"https?://\S+", "", clean)
    clean = re.sub(r"[*_`#]", "", clean)

    # Dicionário fonético PT-BR / científico para blindar dicção do TTS (evita "aranha céu", siglas soletradas, etc.)
    phonetic_fixes = [
        (r"\barranha-céus\b", "prédios gigantes"),
        (r"\barranha-céu\b", "prédio gigante"),
        (r"\banos-luz\b", "anos luz"),
        (r"\bano-luz\b", "ano luz"),
        (r"\bburaco-negro\b", "buraco negro"),
        (r"\bburacos-negros\b", "buracos negros"),
        (r"\bJWST\b", "telescópio James Webb"),
        (r"\bNASA\b", "Nasa"),
        (r"\bESA\b", "Agência Espacial Europeia"),
        (r"\bkm/s\b", "quilômetros por segundo"),
        (r"\b°C\b", "graus Celsius"),
    ]
    for pat, repl in phonetic_fixes:
        clean = re.sub(pat, repl, clean, flags=re.IGNORECASE)

    def _lower_long_caps(match: re.Match) -> str:
        word = match.group(0)
        # Mantém siglas espaciais conhecidas de até 4 letras (NASA, JWST, ESA, DNA)
        if len(word) <= 4:
            return word
        return word.capitalize()

    clean = re.sub(r"\b[A-ZÀ-Ý]{5,}\b", _lower_long_caps, clean)
    clean = re.sub(r"\s+", " ", clean).strip()
    return clean


def _fmt_chapter_ts(seconds: float) -> str:
    total = int(round(max(0.0, seconds)))
    h = total // 3600
    m = (total % 3600) // 60
    s = total % 60
    if h > 0:
        return f"{h}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


def build_validated_chapters(scene_metadata: List[dict]) -> str:
    """
    Gera bloco de capítulos validado nas regras reais do YouTube (chapters.py):
    - Começa obrigatoriamente em 00:00
    - Mínimo de 3 capítulos
    - Cada capítulo com duração >= 10 segundos
    Retorna string vazia se o vídeo for curto demais para capítulos válidos.
    """
    chapters: List[Tuple[float, str]] = []
    elapsed = 0.0

    for idx, sc in enumerate(scene_metadata):
        dur = float(sc.get("duration", 0.0))
        label = (sc.get("chapter") or "").strip()
        if idx == 0:
            chapters.append((0.0, label or "Introdução"))
        elif label:
            # Garante mínimo de 10s desde o capítulo anterior
            if elapsed - chapters[-1][0] >= 10.0:
                chapters.append((elapsed, label))
        elapsed += dur

    # Remove último capítulo se ficar com menos de 10s até o final do vídeo
    while len(chapters) > 1 and (elapsed - chapters[-1][0]) < 10.0:
        chapters.pop()

    if len(chapters) < 3:
        return ""

    lines = ["Capítulos / Chapters:"]
    for ts, title in chapters:
        lines.append(f"{_fmt_chapter_ts(ts)} {title}")
    return "\n".join(lines)


def calculate_outliers(videos: List[dict], min_score: float = 2.0) -> List[dict]:
    """
    Calcula Outlier Score usando MEDIANA do próprio canal (nunca média),
    separando vídeos longos e Shorts (conforme PDF 4 e swipe.py).
    Cada item deve conter: channel, title, views, format ('long'|'short').
    """
    grouped: Dict[Tuple[str, str], List[int]] = {}
    for v in videos:
        key = (v.get("channel", "default"), v.get("format", "long"))
        grouped.setdefault(key, []).append(int(v.get("views", 0)))

    medians = {k: max(statistics.median(vals), 1) for k, vals in grouped.items()}
    results = []
    for v in videos:
        key = (v.get("channel", "default"), v.get("format", "long"))
        med = medians[key]
        score = round(int(v.get("views", 0)) / med, 2)
        if score >= min_score:
            enriched = dict(v)
            enriched["channel_median"] = med
            enriched["outlier_score"] = score
            results.append(enriched)

    results.sort(key=lambda x: x["outlier_score"], reverse=True)
    return results


def analyze_retention_csv(csv_path: Path) -> dict:
    """
    Lê exportação CSV de retenção do YouTube Studio e identifica o gancho (30s)
    e os maiores pontos de queda (cliffs) para realimentar os próximos roteiros.
    """
    if not csv_path.exists():
        raise FileNotFoundError(f"Arquivo CSV não encontrado: {csv_path}")

    rows = []
    with open(csv_path, "r", encoding="utf-8-sig", errors="replace") as f:
        reader = csv.reader(f)
        header = next(reader, None)
        for r in reader:
            if len(r) >= 2:
                try:
                    t = float(re.sub(r"[^0-9.]", "", r[0]))
                    pct = float(re.sub(r"[^0-9.]", "", r[1]))
                    rows.append((t, pct))
                except ValueError:
                    continue

    if len(rows) < 3:
        return {"status": "insufficient_data", "rows": len(rows)}

    drops = []
    for i in range(1, len(rows)):
        delta = rows[i][1] - rows[i - 1][1]
        if delta < -2.5:
            drops.append({"position": rows[i][0], "drop_pct": round(delta, 2), "remaining_pct": rows[i][1]})

    drops.sort(key=lambda x: x["drop_pct"])
    return {
        "points_read": len(rows),
        "start_pct": rows[0][1],
        "end_pct": rows[-1][1],
        "top_cliffs": drops[:5],
    }
