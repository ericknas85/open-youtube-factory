import argparse
import json
from datetime import datetime
from pathlib import Path
from typing import List

from src.config import BASE_DIR, load_config
from src.db import (
    create_production,
    get_next_topic,
    init_db,
    log_upload,
    update_production,
    update_topic_status,
)
from src.qa_tools import analyze_retention_csv, build_validated_chapters
from src.research import fetch_new_topics
from src.scriptwriter import generate_script_package
from src.svg_short_builder import build_svg_animated_short
from src.thumbnail import generate_thumbnail
from src.video_builder import build_video
from src.youtube_uploader import notify_telegram, upload_video


def run_for_language(
    topic: dict,
    lang: str,
    quick_mode: bool,
    demo_mode: bool,
    do_upload: bool,
    short_style: str,
    cache_key: str = "",
) -> dict:
    import hashlib
    print(f"\n================ [{lang}] INICIANDO PRODUÇÃO ================")
    package = generate_script_package(
        topic=topic,
        lang=lang,
        quick_mode=quick_mode,
        demo_mode=demo_mode,
    )

    date_str = datetime.now().strftime("%Y-%m-%d_%H%M")
    slug = package["slug"]
    out_dir = BASE_DIR / "output" / f"{date_str}_{slug}" / lang
    work_dir = out_dir / "_work"
    out_dir.mkdir(parents=True, exist_ok=True)

    # Cache visual compartilhado entre PT-BR e EN-US (corta 50% de geração IA e mantém identidade idêntica!)
    ck = cache_key or hashlib.sha1((topic.get("title") or slug).encode("utf-8")).hexdigest()[:12]
    episode_cache_dir = BASE_DIR / "assets" / "episode_cache" / ck
    episode_cache_dir.mkdir(parents=True, exist_ok=True)

    prod_id = create_production(
        topic_id=topic["id"],
        lang=lang,
        slug=slug,
        output_dir=str(out_dir),
    )

    used_urls = set()

    # 1. Vídeo Longo (16:9) + Capítulos validados automaticamente (00:00)
    long_data = package["long_video"]
    print(f"[{lang}] Renderizando Vídeo Longo: {long_data['title']}")
    long_mp4, scene_meta = build_video(
        scenes=long_data["scenes"],
        work_dir=work_dir / "long",
        output_mp4=out_dir / f"{slug}_long.mp4",
        lang=lang,
        is_short=False,
        used_urls=used_urls,
        episode_cache_dir=episode_cache_dir,
        cache_prefix="long",
    )
    chapters_block = build_validated_chapters(scene_meta)
    if chapters_block:
        long_data["description"] = f"{long_data['description'].strip()}\n\n{chapters_block}"
        print(f"[QA][{lang}] Capítulos automáticos validados e inseridos na descrição.")

    # 2. Thumbnail (1920x1080 cinematográfica)
    print(f"[{lang}] Gerando Thumbnail: {long_data.get('thumbnail_text')}")
    kicker_brand = (load_config().get("project", {}).get("channel_names", {}).get(lang) or load_config().get("project", {}).get("name", "MEU CANAL")).upper()
    thumb_jpg = generate_thumbnail(
        title_text=long_data.get("thumbnail_text", long_data["title"][:24]),
        visual_query=long_data.get("thumbnail_query", "cinematic documentary background"),
        output_jpg=out_dir / f"{slug}_thumbnail.jpg",
        work_dir=work_dir,
        kicker=kicker_brand,
        episode_cache_dir=episode_cache_dir,
    )

    # 3. Shorts (9:16 — modo 'video' NASA/Pexels, 'svg' Desenho Animado ou 'both')
    shorts_outputs: List[dict] = []
    for idx, short_data in enumerate(package.get("shorts", []), start=1):
        if short_style in ("video", "both"):
            print(f"[{lang}] Renderizando Short #{idx} (Vídeo NASA/Pexels): {short_data['title']}")
            short_mp4, _ = build_video(
                scenes=short_data["scenes"],
                work_dir=work_dir / f"short_{idx}_vid",
                output_mp4=out_dir / f"{slug}_short_{idx}.mp4",
                lang=lang,
                is_short=True,
                used_urls=used_urls,
                episode_cache_dir=episode_cache_dir,
                cache_prefix=f"short{idx}",
            )
            shorts_outputs.append(
                {
                    "style": "video",
                    "path": str(short_mp4),
                    "title": short_data["title"],
                    "description": short_data["description"],
                    "tags": short_data.get("tags", []),
                }
            )

        if short_style in ("svg", "both"):
            print(f"[{lang}] Renderizando Short #{idx} (Desenho Animado SVG/HTML): {short_data['title']}")
            svg_res = build_svg_animated_short(
                short_data=short_data,
                work_dir=work_dir / f"short_{idx}_svg",
                output_mp4=out_dir / f"{slug}_short_{idx}_svg.mp4",
                lang=lang,
            )
            shorts_outputs.append(
                {
                    "style": "svg",
                    "path": svg_res["mp4_path"] or svg_res["html_path"],
                    "html_path": svg_res["html_path"],
                    "cover_path": svg_res["cover_path"],
                    "title": short_data["title"],
                    "description": short_data["description"],
                    "tags": short_data.get("tags", []),
                }
            )

    # Salva metadata.json atualizado com QA report + capítulos finais
    (out_dir / "metadata.json").write_text(
        json.dumps(package, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # Gera guia pronto para Ctrl+C / Ctrl+V no YouTube Studio (sem bloqueio de API)
    studio_txt = [
        f"================ YOUTUBE STUDIO [{lang}] ================",
        "",
        "--- VÍDEO LONGO (16:9) ---",
        f"ARQUIVO: {long_mp4}",
        f"THUMBNAIL: {thumb_jpg}",
        f"TÍTULO: {long_data['title']}",
        "",
        "DESCRIÇÃO + CAPÍTULOS:",
        long_data["description"],
        "",
        "TAGS:",
        ", ".join(long_data.get("tags", [])),
        "",
    ]
    for idx_s, s in enumerate(shorts_outputs, start=1):
        studio_txt += [
            f"--- SHORT #{idx_s} (9:16) ---",
            f"ARQUIVO: {s['path']}",
            f"TÍTULO: {s['title']}",
            "DESCRIÇÃO:",
            s["description"],
            "TAGS:",
            ", ".join(s.get("tags", [])),
            "",
        ]
    (out_dir / "COPIAR_E_COLAR_STUDIO.txt").write_text("\n".join(studio_txt), encoding="utf-8")

    update_production(
        production_id=prod_id,
        long_video_path=str(long_mp4),
        thumbnail_path=str(thumb_jpg),
        shorts_json=json.dumps(shorts_outputs, ensure_ascii=False),
        status="rendered",
    )

    # 4. Upload opcional (YouTube Data API v3 como rascunho privado)
    uploaded_links = []
    if do_upload:
        long_id = upload_video(
            video_path=long_mp4,
            title=long_data["title"],
            description=long_data["description"],
            tags=long_data.get("tags", []),
            lang=lang,
            thumbnail_path=thumb_jpg,
        )
        log_upload(prod_id, "long", long_id, long_data["title"], "private")
        uploaded_links.append(f"Longo: https://studio.youtube.com/video/{long_id}/edit")

        for s in shorts_outputs:
            p = Path(s["path"])
            if p.suffix.lower() != ".mp4" or not p.exists():
                continue
            sid = upload_video(
                video_path=p,
                title=s["title"],
                description=s["description"],
                tags=s["tags"],
                lang=lang,
                thumbnail_path=Path(s["cover_path"]) if s.get("cover_path") else None,
            )
            log_upload(prod_id, "short", sid, s["title"], "private")
            uploaded_links.append(f"Short ({s['style']}): https://studio.youtube.com/video/{sid}/edit")

        update_production(production_id=prod_id, status="uploaded")

    msg = (
        f"Canal Dark [{lang}] pronto!\n"
        f"Título: {long_data['title']}\n"
        f"Pasta: {out_dir}\n"
        + ("\n".join(uploaded_links) if uploaded_links else "Modo local (sem upload automático).")
    )
    print(msg)
    notify_telegram(msg)

    return {
        "lang": lang,
        "output_dir": str(out_dir),
        "long_video": str(long_mp4),
        "thumbnail": str(thumb_jpg),
        "shorts": shorts_outputs,
        "qa_report": package.get("qa_report", {}),
    }


def main():
    parser = argparse.ArgumentParser(description="Motor Automático do Canal Dark (Longos + Shorts + QA)")
    parser.add_argument("--research-only", action="store_true", help="Apenas busca novas pautas e salva no SQLite")
    parser.add_argument("--langs", nargs="+", default=None, help="Idiomas a produzir (ex: pt-BR en-US)")
    parser.add_argument("--quick", action="store_true", help="Gera versão curta (~1-2 min) para validação rápida")
    parser.add_argument("--demo", action="store_true", help="Usa roteiro DEMO local sem precisar da GEMINI_API_KEY")
    parser.add_argument("--upload", action="store_true", help="Sobe os vídeos como Privado no YouTube via API")
    parser.add_argument("--short-style", choices=["video", "svg", "both"], default=None, help="Estilo dos Shorts")
    parser.add_argument("--topic", type=str, default=None, help="Força um tema manual em vez de puxar do radar")
    parser.add_argument("--editorial-id", type=int, default=None, help="Produz o episódio N (1..20) do catálogo editorial/20_episodios_prontos.json")
    parser.add_argument("--analyze-retention", type=str, default=None, help="Analisa CSV de retenção do YouTube Studio")
    args = parser.parse_args()

    if args.analyze_retention:
        report = analyze_retention_csv(Path(args.analyze_retention))
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return

    init_db()
    cfg = load_config()
    langs = args.langs or cfg["project"]["default_languages"]
    short_style = args.short_style or cfg.get("video", {}).get("default_short_style", "video")

    if not args.editorial_id and not args.topic:
        print(f"[pipeline] Buscando pautas recentes no nicho '{cfg.get('project', {}).get('niche', '')}'...", flush=True)
        new_topics = fetch_new_topics()
        print(f"[pipeline] {len(new_topics)} novas pautas adicionadas ao banco.", flush=True)
    else:
        new_topics = []

    if args.research_only:
        for t in new_topics[:10]:
            print(f"  - [{t['score']}] ({t['source']}) {t['title']}")
        return

    if args.editorial_id:
        ed_file = BASE_DIR / "editorial" / "20_episodios_prontos.json"
        if not ed_file.exists():
            raise FileNotFoundError("Catálogo editorial não encontrado. Rode: python -m src.editorial_pack")
        catalog = json.loads(ed_file.read_text(encoding="utf-8"))
        ep = next((e for e in catalog if e["id"] == args.editorial_id), None)
        if not ep:
            raise ValueError(f"Episódio #{args.editorial_id} não encontrado (use 1 a {len(catalog)}).")
        topic = {
            "id": 0,
            "source": f"Editorial S1 #{ep['id']:02d} ({ep['pillar']})",
            "title": ep["en"]["title"],
            "summary": (
                f"PT Title: {ep['pt']['title']} | PT Thumb: {ep['pt']['thumb']} | PT Hook: {ep['pt']['hook']} | "
                f"EN Title: {ep['en']['title']} | EN Thumb: {ep['en']['thumb']} | EN Hook: {ep['en']['hook']} | "
                f"Chapters PT: {', '.join(ep['pt']['chapters'])} | Chapters EN: {', '.join(ep['en']['chapters'])} | "
                f"Original Angles: {' ; '.join(ep['pt']['angles'])} | "
                f"Shorts Ideas PT: {' ; '.join(ep['pt']['shorts'])} | "
                f"Sources: {', '.join(ep['sources'])}"
            ),
            "url": "",
        }
    elif args.topic:
        topic = {
            "id": 0,
            "source": "Manual",
            "title": args.topic,
            "summary": args.topic,
            "url": "",
        }
    else:
        topic = get_next_topic()
        if not topic:
            if args.demo:
                topic = {
                    "id": 0,
                    "source": "Demo",
                    "title": "James Webb Discovers Impossible Early Galaxies",
                    "summary": "Astronomers found massive galaxies in the early universe.",
                    "url": "",
                }
            else:
                print("[pipeline] Nenhuma pauta nova encontrada. Tente novamente mais tarde.")
                return

    print(f"[pipeline] Pauta selecionada: {topic['title']} (Fonte: {topic['source']})")
    if topic["id"]:
        update_topic_status(topic["id"], "selected")

    cache_key = f"ep_{args.editorial_id:02d}" if args.editorial_id else ""
    results = []
    for lang in langs:
        res = run_for_language(
            topic=topic,
            lang=lang,
            quick_mode=args.quick,
            demo_mode=args.demo,
            do_upload=args.upload,
            short_style=short_style,
            cache_key=cache_key,
        )
        results.append(res)

    if topic["id"]:
        update_topic_status(topic["id"], "produced")

    print("\n================ CONCLUÍDO ================")
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
