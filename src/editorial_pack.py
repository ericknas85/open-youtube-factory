"""
Construtor de Temporada Editorial (Flexível: de 1 a infinitos episódios):
Gera:
  - editorial/20_episodios_prontos.json (lido por run_pipeline.py --editorial-id N)
  - editorial/PLANO_EPISODIOS.md (calendário editorial + QA automático de ganchos e capas)
  - Carrega os temas no banco SQLite (data/canal_dark.db)

Preencha a lista EPISODES abaixo com os temas do seu nicho (ou peça ao assistente na Etapa 5 do INSTALL.md).
"""

import hashlib
import json
from typing import List

from src.config import BASE_DIR
from src.db import init_db, save_topic
from src.qa_tools import lint_title_thumb, score_hook


EPISODES: List[dict] = [
    {
        "id": 1,
        "pillar": "Episódio Exemplo (Substitua pelo seu nicho na Etapa 5)",
        "viral_proof": "Modelo de estrutura validada",
        "sources": ["Fonte confiável 1", "Fonte confiável 2"],
        "visual_seed": "cinematic documentary scene editorial lighting",
        "pt": {
            "title": "Por Que 80% das Pessoas Erram Isso Todos os Dias",
            "thumb": "O ERRO INVISÍVEL",
            "hook": "Em 2025, um estudo com 10.000 pessoas revelou um hábito diário silencioso — mas por que quase ninguém percebe esse padrão?",
            "chapters": ["O Padrão Oculto", "O Que Os Dados Mostram", "Por Que Caímos Nisso", "O Experimento Real", "Como Virar o Jogo"],
            "angles": ["Comparação prática do dia a dia", "Dado estatístico real explicado de forma simples", "Aplicação imediata para o espectador"],
            "shorts": ["O hábito silencioso que 80% das pessoas repetem sem notar", "O que um estudo com 10 mil pessoas revelou sobre sua rotina"],
        },
        "en": {
            "title": "Why 80% of People Get This Wrong Every Single Day",
            "thumb": "THE HIDDEN MISTAKE",
            "hook": "In 2025, a study of 10,000 people uncovered a silent daily habit — yet why does almost nobody notice this pattern?",
            "chapters": ["The Hidden Pattern", "What the Data Shows", "Why We Fall for It", "The Real Experiment", "How to Flip It"],
            "angles": ["Everyday practical comparison", "Real statistical data made visual", "Immediate takeaway for the viewer"],
            "shorts": ["The silent habit 80% of people repeat without noticing", "What a 10,000-person study revealed about daily routines"],
        },
    },
]


def build_editorial_season() -> dict:
    init_db()
    ed_dir = BASE_DIR / "editorial"
    ed_dir.mkdir(parents=True, exist_ok=True)

    enriched = []
    md_lines = [
        "# Plano Editorial da Temporada (QA Automático)",
        "",
        "| # | Pilar | Título PT-BR | Capa PT-BR | Hook PT | TT PT | Título EN-US | Capa EN-US | Hook EN | TT EN |",
        "| :-: | :--- | :--- | :--- | :-: | :-: | :--- | :--- | :-: | :-: |",
    ]

    below_90 = []
    for ep in EPISODES:
        pt_hook = score_hook(ep["pt"]["hook"], lang="pt-BR")
        en_hook = score_hook(ep["en"]["hook"], lang="en-US")
        pt_lint = lint_title_thumb(ep["pt"]["title"], ep["pt"]["thumb"], lang="pt-BR")
        en_lint = lint_title_thumb(ep["en"]["title"], ep["en"]["thumb"], lang="en-US")

        if min(pt_hook["score"], en_hook["score"], pt_lint["score"], en_lint["score"]) < 90:
            below_90.append({
                "id": ep["id"],
                "pt_h": pt_hook["score"], "pt_tt": pt_lint["score"],
                "en_h": en_hook["score"], "en_tt": en_lint["score"],
            })

        item = dict(ep)
        item["qa"] = {
            "pt_hook_score": pt_hook["score"],
            "pt_title_thumb_score": pt_lint["score"],
            "pt_warnings": pt_lint["warnings"],
            "en_hook_score": en_hook["score"],
            "en_title_thumb_score": en_lint["score"],
            "en_warnings": en_lint["warnings"],
        }
        enriched.append(item)

        fp = hashlib.sha256(f"editorial_s1_{ep['id']}".encode()).hexdigest()[:24]
        summary_blob = (
            f"EP #{ep['id']} ({ep['pillar']}). "
            f"Hook EN: {ep['en']['hook']} | "
            f"Chapters: {', '.join(ep['en']['chapters'])} | "
            f"Angles: {' ; '.join(ep['en']['angles'])} | "
            f"Sources: {', '.join(ep['sources'])}"
        )
        save_topic(
            fingerprint=fp,
            source=f"Editorial #{ep['id']:02d}",
            title=ep["en"]["title"],
            summary=summary_blob,
            url="",
            score=round(110.0 - ep["id"] * 0.5, 2),
        )

        md_lines.append(
            f"| {ep['id']:02d} | {ep['pillar']} | {ep['pt']['title']} | `{ep['pt']['thumb']}` | **{pt_hook['score']}** | **{pt_lint['score']}** | {ep['en']['title']} | `{ep['en']['thumb']}` | **{en_hook['score']}** | **{en_lint['score']}** |"
        )

    json_path = ed_dir / "20_episodios_prontos.json"
    md_path = ed_dir / "PLANO_EPISODIOS.md"
    json_path.write_text(json.dumps(enriched, ensure_ascii=False, indent=2), encoding="utf-8")
    md_path.write_text("\n".join(md_lines), encoding="utf-8")

    return {
        "episodes_count": len(enriched),
        "below_90_count": len(below_90),
        "avg_hook_pt": round(sum(e["qa"]["pt_hook_score"] for e in enriched) / max(len(enriched), 1), 1),
        "avg_hook_en": round(sum(e["qa"]["en_hook_score"] for e in enriched) / max(len(enriched), 1), 1),
    }


if __name__ == "__main__":
    print(json.dumps(build_editorial_season(), ensure_ascii=False, indent=2))
