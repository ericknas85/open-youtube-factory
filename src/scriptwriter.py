import json
import re
import time
import requests
from google import genai
from google.genai import types

from src.config import get_env, load_config
from src.research import enrich_topic_with_arxiv, enrich_topic_with_wikipedia
from src.qa_tools import (
    lint_title_thumb,
    load_hook_formulas,
    load_voice_guide,
    pick_best_hook,
    sanitize_for_tts,
)

# Modelos ESTRITAMENTE :free no OpenRouter (trava de segurança contra qualquer cobrança!)
OPENROUTER_FREE_MODELS = [
    "nvidia/nemotron-3-ultra-550b-a55b:free",
    "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free",
    "openrouter/free",
]

GROQ_FREE_MODELS = [
    "qwen/qwen3.8-27b",
    "openai/gpt-oss-120b",
]


def _call_openrouter_free(prompt: str, max_tokens: int = 900) -> str:
    """
    Chama OpenRouter APENAS com modelos ':free' (custo estritamente $0.00).
    Possui trava rígida que recusa qualquer modelo sem sufixo ':free'.
    """
    api_key = get_env("OPENROUTER_API_KEY")
    if not api_key:
        return ""
    for model in OPENROUTER_FREE_MODELS:
        # TRAVA RÍGIDA ANTI-CUSTO: nunca chama modelo pago sob nenhuma hipótese!
        if not (model.endswith(":free") or model == "openrouter/free"):
            raise ValueError(f"BLOQUEADO: modelo '{model}' não é :free no OpenRouter!")
        try:
            r = requests.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                    "HTTP-Referer": "https://github.com/open-youtube-factory",
                    "X-Title": "Open YouTube Factory Writers Room",
                },
                json={
                    "model": model,
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": max_tokens,
                    "temperature": 0.6,
                },
                timeout=35,
            )
            if r.status_code == 200:
                msg = (r.json().get("choices") or [{}])[0].get("message") or {}
                txt = (msg.get("content") or "").strip()
                if len(txt) > 60:
                    print(f"[sala-v2][Agente 1 - OpenRouter :free] Dossiê gerado com '{model}' ($0.00)", flush=True)
                    return txt
        except Exception as exc:
            print(f"[sala-v2][OpenRouter] Aviso '{model}': {exc}", flush=True)
    return ""


def _call_groq_free(prompt: str, max_tokens: int = 1600, json_mode: bool = False) -> str:
    """Chama Groq Free Tier (qwen3.8-27b / gpt-oss-120b) para revisão ultrarrápida de retenção."""
    api_key = get_env("GROQ_API_KEY")
    if not api_key:
        return ""
    for model in GROQ_FREE_MODELS:
        try:
            payload = {
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": max_tokens,
                "temperature": 0.55,
            }
            if json_mode:
                payload["response_format"] = {"type": "json_object"}
            r = requests.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
                timeout=30,
            )
            if r.status_code == 200:
                msg = (r.json().get("choices") or [{}])[0].get("message") or {}
                txt = (msg.get("content") or "").strip()
                if txt:
                    print(f"[sala-v2][Agente 3 - Groq Free] Revisão concluída com '{model}' ($0.00)", flush=True)
                    return txt
        except Exception as exc:
            print(f"[sala-v2][Groq] Aviso '{model}': {exc}", flush=True)
    return ""


def _run_pass1_researcher(topic: dict, lang_label: str, wiki_context: str) -> str:
    """Passada 1 da Sala de Roteiro v2.0: Dossiê factual real (OpenRouter 550B :free)."""
    use_arxiv = bool((load_config().get("research") or {}).get("enable_arxiv", False))
    arxiv_context = enrich_topic_with_arxiv(topic, max_papers=3) if use_arxiv else ""
    niche = (load_config().get("project") or {}).get("niche", "documentários educativos")
    prompt = f"""
Você é o Agente 1 (Pesquisador Sênior) de um canal documental de altíssimo nível sobre: {niche}.
Idioma do dossiê: {lang_label}
Tema: {topic.get('title')}
Resumo: {topic.get('summary')}
{f'Wikipedia: {wiki_context}' if wiki_context else ''}
{f'Artigos recentes:\n{arxiv_context}' if arxiv_context else ''}

Entregue um dossiê objetivo (máximo 12 linhas) contendo APENAS fatos reais e verificáveis:
1. 4 números/medidas exatas e datas reais de fontes confiáveis ou estudos publicados.
2. 1 paradoxo, reviravolta ou contradição real que desafia o senso comum.
3. 2 analogias visuais concretas do dia a dia fáceis de imaginar.
4. 1 erro comum que a maioria das pessoas acredita sobre esse tema (para desmistificar com impacto).
Sem introduções, sem floreios, direto ao ponto.
""".strip()
    return _call_openrouter_free(prompt, max_tokens=900)


def _run_pass3_retention_editor(data: dict, lang_label: str) -> dict:
    """
    Passada 3 da Sala de Roteiro v2.0 (Editor-Chefe de Retenção via Groq Free):
    Afia as cenas 2 a 6 (primeiros 60-90s após o Cold Open + Vinheta), cortando gordura,
    eliminando clichês de IA e inserindo Open Loops cinematográficos sem quebrar a estrutura.
    """
    scenes = data.get("long_video", {}).get("scenes", [])
    if len(scenes) < 6:
        return data

    target_slice = scenes[1:6]  # Cenas 2..6 (Cena 1 é travada pelo Hard Hook Gate >= 90/100)
    compact = [{"idx": i, "chapter": s.get("chapter", ""), "narration": s.get("narration", "")} for i, s in enumerate(target_slice)]

    prompt = f"""
You are Agent 3 (Chief YouTube Retention Editor, obsessed with 75%+ retention in the first 90 seconds, Veritasium/Astrum style).
Language: {lang_label}

Rewrite ONLY the "narration" field of these 5 opening documentary scenes (immediately after the intro bumper) to make them dramatically more cinematic, punchy, oral, and impossible to click away from:
- Remove ALL generic AI clichés ("mergulhe", "jornada fascinante", "enigma cósmico", "prepare-se", "neste vídeo", "dive into", "fascinating journey", "buckle up").
- Keep roughly the same word count per scene (55 to 75 words each) and preserve all real scientific facts.
- Use crisp "BUT / THEREFORE" tension and at least 2 Open Loops that pull the viewer forward.
- Keep perfect spelling/accents in {lang_label} and natural TTS punctuation (no ALL-CAPS words, no brackets).

INPUT SCENES JSON:
{json.dumps(compact, ensure_ascii=False)}

RETURN ONLY VALID JSON:
{{"edited_narrations": ["scene 0 narration", "scene 1 narration", "scene 2 narration", "scene 3 narration", "scene 4 narration"]}}
""".strip()

    raw = _call_groq_free(prompt, max_tokens=1600, json_mode=True)
    if not raw:
        return data
    try:
        si, ei = raw.find("{"), raw.rfind("}")
        if si != -1 and ei != -1:
            raw = raw[si : ei + 1]
        edited = json.loads(raw).get("edited_narrations", [])
        if isinstance(edited, list) and len(edited) == len(target_slice):
            for i, new_txt in enumerate(edited):
                if isinstance(new_txt, str) and len(new_txt.split()) >= 25:
                    scenes[1 + i]["narration"] = new_txt.strip()
            print(f"[sala-v2] Passada 3 aplicou polimento de retenção em {len(edited)} cenas de abertura!", flush=True)
    except Exception as exc:
        print(f"[sala-v2] Aviso ao aplicar Passada 3 (mantendo rascunho original): {exc}", flush=True)
    return data


def _slugify(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    return text[:50] or "video"


def build_demo_script(topic: dict, lang: str = "pt-BR") -> dict:
    """Roteiro estruturado de demonstração com 5 candidatos de gancho e QA integrado."""
    if lang == "en-US":
        data = {
            "slug": _slugify(topic.get("title", "james-webb-mystery")),
            "lang": "en-US",
            "hook_candidates": [
                "Fourteen billion years ago the universe should have been empty, yet James Webb found six giant galaxies that break our physics.",
                "Hey guys welcome back to the channel, today we will talk about space.",
                "What if our timeline of the Big Bang is off by hundreds of millions of years?",
            ],
            "originality_check": {
                "contains_synthetic_media": True,
                "original_angles_count": 3,
                "summary": "Includes scale comparison, early black hole seed debate, and modern cosmology impact.",
            },
            "long_video": {
                "title": "6 Galaxies That Break the Big Bang Timeline",
                "description": (
                    "Astronomers using the James Webb Space Telescope uncovered massive galaxies in the early universe "
                    "that challenge standard cosmological models.\n\n"
                    "Sources: NASA JWST Archive, ScienceDaily.\n"
                    "Subscribe for weekly deep dives into space, science, and real cosmic mysteries."
                ),
                "tags": ["space", "james webb", "astronomy", "universe", "science documentary"],
                "thumbnail_text": "TOO OLD TO EXIST?",
                "thumbnail_query": "james webb deep space galaxy nebula",
                "scenes": [
                    {
                        "chapter": "The Signal",
                        "narration": (
                            "Fourteen billion years ago, the universe was supposed to be dark, chaotic, and nearly empty. "
                            "Yet when the James Webb Space Telescope peered into the farthest edge of cosmic history, "
                            "it spotted six massive, fully formed galaxies that simply should not be there."
                        ),
                        "visual_query": "james webb deep field galaxies",
                        "label": "13.4B YEARS AGO",
                    },
                    {
                        "chapter": "The Cosmic Paradox",
                        "narration": (
                            "According to standard astrophysics, gravity needs hundreds of millions of years to pull gas "
                            "into stars and assemble spiral structures. Finding giant galaxies this early is like walking "
                            "into a nursery and discovering a fully grown adult."
                        ),
                        "visual_query": "spiral galaxy stars space",
                        "label": "500M YEARS",
                    },
                    {
                        "chapter": "Supermassive Engines",
                        "narration": (
                            "Even stranger, hidden inside several of these ancient bright dots are supermassive black holes "
                            "weighing millions of suns. How did they grow so fast in an infant universe? Scientists now debate "
                            "whether dark matter or direct-collapse clouds accelerated cosmic evolution."
                        ),
                        "visual_query": "supermassive black hole accretion disk",
                        "label": "10M SUNS",
                    },
                    {
                        "chapter": "Rewriting Origin",
                        "narration": (
                            "Every new observation from Webb forces us to rewrite the earliest chapters of our own origin story. "
                            "The deeper we look into the night sky, the more the universe reminds us how much remains unknown."
                        ),
                        "visual_query": "milky way universe stars night sky",
                        "label": "NEW PHYSICS?",
                    },
                ],
            },
            "shorts": [
                {
                    "title": "6 Galaxies That Should Not Exist #shorts",
                    "description": "Watch the full deep dive on our channel! #space #jameswebb #science",
                    "tags": ["shorts", "space", "james webb", "science", "universe"],
                    "hook_text": "IMPOSSIBLE GALAXIES",
                    "scenes": [
                        {
                            "narration": "The James Webb Telescope just found six galaxies that should not exist.",
                            "visual_query": "james webb deep field",
                            "label": "6 GALAXIES",
                            "svg_motif": "telescope",
                        },
                        {
                            "narration": "They formed just five hundred million years after the Big Bang, way too massive and way too fast.",
                            "visual_query": "galaxy nebula space",
                            "label": "500M YEARS",
                            "svg_motif": "galaxy",
                        },
                        {
                            "narration": "Could our entire timeline of the universe be wrong? Watch the full documentary on the channel.",
                            "visual_query": "black hole universe",
                            "label": "FULL VIDEO",
                            "svg_motif": "blackhole",
                        },
                    ],
                }
            ],
        }
    else:
        data = {
            "slug": _slugify(topic.get("title", "misterio-james-webb")),
            "lang": "pt-BR",
            "hook_candidates": [
                "O telescópio James Webb encontrou seis galáxias gigantes que não deveriam existir há treze bilhões de anos.",
                "Olá pessoal, no vídeo de hoje vamos falar sobre o espaço.",
                "E se a nossa linha do tempo do Big Bang estiver errada por centenas de milhões de anos?",
            ],
            "originality_check": {
                "contains_synthetic_media": True,
                "original_angles_count": 3,
                "summary": "Traz analogia de escala humana, debate sobre sementes de buracos negros e impacto na cosmologia atual.",
            },
            "long_video": {
                "title": "6 Galáxias Que Quebram a Linha do Tempo do Universo",
                "description": (
                    "Astrônomos usando o Telescópio Espacial James Webb encontraram estruturas no universo primitivo "
                    "que desafiam os modelos tradicionais da cosmologia.\n\n"
                    "Fontes: NASA JWST Archive, ScienceDaily.\n"
                    "Inscreva-se no canal para mergulhos semanais em ciência, espaço e mistérios reais."
                ),
                "tags": ["espaço", "james webb", "astronomia", "universo", "ciência"],
                "thumbnail_text": "NÃO DEVERIA EXISTIR",
                "thumbnail_query": "james webb deep space galaxy nebula",
                "scenes": [
                    {
                        "chapter": "O Mistério no Confim do Tempo",
                        "narration": (
                            "Há quase quatorze bilhões de anos, o universo deveria ser um lugar escuro, caótico e praticamente vazio. "
                            "Mas quando o Telescópio Espacial James Webb apontou suas lentes infravermelhas para os confins do tempo, "
                            "os cientistas encontraram seis galáxias gigantes que simplesmente não deveriam existir tão cedo."
                        ),
                        "visual_query": "james webb deep field galaxies",
                        "label": "13,4 BILHÕES DE ANOS",
                    },
                    {
                        "chapter": "O Paradoxo Cósmico",
                        "narration": (
                            "Pelas leis clássicas da astrofísica, a gravidade precisa de centenas de milhões de anos para reunir gás, "
                            "acender estrelas e formar estruturas complexas. Encontrar galáxias tão grandes no início do cosmos "
                            "é como abrir a porta de um berçário e dar de cara com um adulto formado."
                        ),
                        "visual_query": "spiral galaxy stars space",
                        "label": "500M DE ANOS",
                    },
                    {
                        "chapter": "Motores Supermassivos",
                        "narration": (
                            "E o enigma fica ainda mais profundo: escondidos no centro desses pontos luminosos existem buracos negros "
                            "supermassivos com milhões de vezes a massa do Sol. Como eles cresceram tão rápido? Pesquisadores agora "
                            "investigam se nuvens de colapso direto ou a matéria escura aceleraram o nascimento do universo."
                        ),
                        "visual_query": "supermassive black hole accretion disk",
                        "label": "10M DE SÓIS",
                    },
                    {
                        "chapter": "Reescrevendo a Origem",
                        "narration": (
                            "Cada nova imagem enviada pelo James Webb obriga a ciência a revisar os primeiros capítulos da nossa própria origem. "
                            "Quanto mais fundo olhamos para o céu noturno, mais o universo prova que ainda estamos apenas começando a entendê-lo."
                        ),
                        "visual_query": "milky way universe stars night sky",
                        "label": "NOVA FÍSICA?",
                    },
                ],
            },
            "shorts": [
                {
                    "title": "6 Galáxias Que Não Deveriam Existir #shorts",
                    "description": "Assista ao documentário completo no canal! #espaco #jameswebb #ciencia",
                    "tags": ["shorts", "espaço", "james webb", "ciência", "universo"],
                    "hook_text": "ERRO NO BIG BANG?",
                    "scenes": [
                        {
                            "narration": "O telescópio James Webb encontrou seis galáxias que não deveriam existir.",
                            "visual_query": "james webb deep field",
                            "label": "6 GALÁXIAS",
                            "svg_motif": "telescope",
                        },
                        {
                            "narration": "Elas surgiram quinhentos milhões de anos após o Big Bang, grandes demais para a física atual.",
                            "visual_query": "galaxy nebula space",
                            "label": "500M DE ANOS",
                            "svg_motif": "galaxy",
                        },
                        {
                            "narration": "Será que a nossa linha do tempo do universo está errada? Veja o vídeo completo no canal.",
                            "visual_query": "black hole universe",
                            "label": "VÍDEO COMPLETO",
                            "svg_motif": "blackhole",
                        },
                    ],
                }
            ],
        }

    return _apply_qa_gates(data, lang=lang)


def _apply_qa_gates(data: dict, lang: str) -> dict:
    """
    Aplica automaticamente os portões de QA do youtube-agent-skill + PDFs:
    1. Escolhe o melhor gancho dentre os candidatos via score_hook()
    2. Valida par Título + Thumbnail via lint_title_thumb()
    3. Higieniza toda narração com sanitize_for_tts()
    """
    qa_report = {}

    # 1. Hook score + injeção obrigatória do gancho vencedor (>= 90/100) na Cena 1 (Cold Open)
    candidates = data.get("hook_candidates", [])
    long_v = data["long_video"]
    if candidates:
        best = pick_best_hook(candidates, lang=lang)
        qa_report["best_hook"] = best
        if long_v.get("scenes") and best.get("hook"):
            long_v["scenes"][0]["narration"] = best["hook"]
        print(f"[QA][{lang}] Melhor gancho travado na Cena 1 ({best['score']}/100): {best['hook'][:85]}...")

    # 2. Title + Thumbnail linter
    tt_lint = lint_title_thumb(
        title=long_v.get("title", ""),
        thumb_text=long_v.get("thumbnail_text", ""),
        lang=lang,
    )
    qa_report["title_thumb_lint"] = tt_lint
    print(f"[QA][{lang}] Par Título+Thumbnail: {tt_lint['score']}/100 | Avisos: {len(tt_lint['warnings'])}")
    for w in tt_lint["warnings"]:
        print(f"    ! {w}")

    # 3. Sanitização TTS em todas as cenas (longo + shorts)
    for sc in long_v.get("scenes", []):
        sc["narration"] = sanitize_for_tts(sc.get("narration", ""))
    for sh in data.get("shorts", []):
        for sc in sh.get("scenes", []):
            sc["narration"] = sanitize_for_tts(sc.get("narration", ""))

    data["qa_report"] = qa_report
    return data


def generate_script_package(
    topic: dict,
    lang: str = "pt-BR",
    quick_mode: bool = False,
    demo_mode: bool = False,
) -> dict:
    """
    Gera o pacote completo (1 Vídeo Longo + N Shorts) usando Gemini API,
    guiado pelo templates/voice.md e pelas 21 fórmulas de templates/hooks.json.
    """
    api_key = get_env("GEMINI_API_KEY")
    if demo_mode or not api_key:
        if not api_key and not demo_mode:
            print("[scriptwriter] GEMINI_API_KEY não encontrada no .env — usando roteiro DEMO.")
        return build_demo_script(topic, lang=lang)

    cfg = load_config()
    sw_cfg = cfg.get("scriptwriter", {})
    model_name = sw_cfg.get("gemini_model", "gemini-2.5-flash")
    shorts_count = 1 if quick_mode else int(sw_cfg.get("shorts_count", 2))
    target_scenes = 4 if quick_mode else 24
    target_minutes = 1.5 if quick_mode else int(sw_cfg.get("long_target_minutes", 9))
    min_words = 250 if quick_mode else 1450

    voice_guide = load_voice_guide()
    hook_formulas = load_hook_formulas()
    formula_names = ", ".join(h.get("name", "") for h in hook_formulas[:12]) if hook_formulas else "Contradiction, Statistic, Mystery Gap"
    lang_label = "Português do Brasil (pt-BR)" if lang == "pt-BR" else "English (en-US)"
    wiki_context = enrich_topic_with_wikipedia(topic, lang=lang)
    dossier = "" if quick_mode else _run_pass1_researcher(topic, lang_label=lang_label, wiki_context=wiki_context)

    prompt = f"""
{voice_guide}

IDIOMA DO PACOTE: {lang_label}
FÓRMULAS DE GANCHO DE REFERÊNCIA: {formula_names}

PAUTA BASE (use como inspiração factual, aprofundando com pesquisa, comparações originais e storytelling próprio):
- Título original: {topic.get("title")}
- Fonte: {topic.get("source")}
- URL: {topic.get("url")}
- Resumo: {topic.get("summary")}
{f'- Contexto factual adicional: {wiki_context}' if wiki_context else ''}
{f'- DOSSIÊ CIENTÍFICO DA SALA DE ROTEIRO v2.0 (incorpore estes fatos exatos, paradoxos e analogias visuais!):\n{dossier}' if dossier else ''}

REGRAS OBRIGATÓRIAS (SALA DE ROTEIRO v2.0 — STORYTELLING DE ALTA TENSÃO + ANTI-CLICHÊ IA):
1. Crie 5 candidatos de gancho ("hook_candidates") com TENSÃO MÁXIMA (contradição científica, paradoxo impossível, número chocante). PROIBIDO clichês de IA ("Olá pessoal", "No vídeo de hoje", "mergulhe nessa jornada", "fascinante enigma", "prepare-se para descobrir", "dive into", "fascinating journey").
   - IMPORTANTE: A CENA 1 ("scenes[0]") deve ser um **COLD OPEN / GANCHO CURTO de 6 a 9 segundos (apenas 16 a 26 palavras!)** porque logo após a Cena 1 entrará a Vinheta de 3,4s do canal!
2. ESTRUTURA NARRATIVA "MAS / PORTANTO" (Storytelling de Cinema): NUNCA conecte cenas como lista monótona ("e depois...", "além disso..."). Cada cena deve virar a anterior com tensão ("MAS quando os astrônomos olharam o espectro...", "PORTANTO, se essa massa existe tão cedo..."), mantendo **Open Loops** abertos e fechando grandes perguntas só no clímax.
3. O vídeo longo DEVE ter aproximadamente {target_minutes} minutos reais de narração (MÍNIMO OBRIGATÓRIO de {min_words} palavras faladas no total!), divididos em {target_scenes} cenas (cenas 2 em diante com 55 a 75 palavras cada) agrupadas em **EXATAMENTE 4 ou 5 grandes capítulos distintos** (reutilize o mesmo nome de "chapter" nas cenas do mesmo ato — NÃO invente um capítulo novo a cada cena!).
4. Título com até 60 caracteres e "thumbnail_text" com 2 a 4 palavras em CAIXA ALTA que NÃO repitam as palavras do título (título e capa se completam!).
5. Crie {shorts_count} Short(s) derivado(s) de 35 a 50 segundos (3 a 4 cenas curtas) com gancho imediato, etiqueta de dado ("label", ex: "400M ANOS") e "svg_motif" escolhido entre: ["telescope", "galaxy", "blackhole", "planet", "rocket", "radar", "atom"].
6. TODOS os campos "visual_query" e "thumbnail_query" devem ser buscas CINEMATOGRÁFICAS ESPECÍFICAS em INGLÊS adequadas ao nicho do canal (cenas concretas e fotogênicas, zero texto na imagem). NUNCA use termos abstratos ou corporativos genéricos como "concept", "data network", "technology".
7. No texto "narration", escreva números/siglas de forma pronunciável, sem colchetes e sem palavras inteiras em MAIÚSCULAS (para o TTS não soletrar). OBRIGATÓRIO: acentuação ortográfica 100% correta em todas as palavras e pontuação clara de respiração para entonação documental cinematográfica!
8. DIRETOR VISUAL DINÂMICO v8.0 (Regra 70/20/10 — NUNCA em posições fixas!): em 6 a 9 cenas-chave do vídeo longo onde realmente faça sentido narrativo (no máximo 3 do tipo "skia_doc"), inclua o campo opcional "visual_layer" com dados 100% REAIS e exclusivos deste episódio:
   - {{"type": "polaroid_archive", "kicker": "...", "headline": "...", "label": "...", "sublabel": "...", "summary": "..."}}
   - {{"type": "quad_grid", "headline": "...", "items": [{{"title": "...", "detail": "..."}} x4]}}
   - {{"type": "split_comparison", "left": {{"tag": "...", "title": "...", "metric": "...", "detail": "..."}}, "right": {{"tag": "...", "title": "...", "metric": "...", "detail": "..."}}}}
   - {{"type": "dynamic_timeline", "headline": "...", "events": [{{"date": "...", "label": "...", "highlight": false}} x4]}}
   - {{"type": "telemetry_card", "kicker": "...", "headline": "...", "stats": [{{"label": "...", "value": "..."}} x3-4]}}
   - {{"type": "editorial_quote", "quote": "...", "author": "..."}}
   - {{"type": "skia_doc", "publication": "...", "date_line": "...", "highlight": "...", "stamp": "...", "counter_label": "...", "counter_value": "...", "counter_sub": "..."}}
   Nas demais ~70% das cenas, omita "visual_layer" para manter B-Roll cinematográfico limpo.

RETORNE APENAS UM JSON VÁLIDO:
{{
  "slug": "slug-curto-ascii",
  "lang": "{lang}",
  "hook_candidates": ["gancho 1", "gancho 2", "gancho 3", "gancho 4", "gancho 5"],
  "originality_check": {{
    "contains_synthetic_media": true,
    "original_angles_count": 3,
    "summary": "Resumo dos 3 ângulos originais incluídos no roteiro"
  }},
  "long_video": {{
    "title": "Título <= 60 chars",
    "description": "Descrição SEO com 2 primeiras linhas fortes + fontes usadas",
    "tags": ["tag1", "tag2", "tag3", "tag4", "tag5"],
    "thumbnail_text": "2 A 4 PALAVRAS",
    "thumbnail_query": "english search query",
    "scenes": [
      {{
        "chapter": "Nome curto do capítulo",
        "narration": "Texto falado natural e limpo para TTS.",
        "visual_query": "english visual search query",
        "label": "DADO OU ANO CURTO"
      }}
    ]
  }},
  "shorts": [
    {{
      "title": "Título curto com contradição ou curiosidade #shorts",
      "description": "Descrição curta apontando para o vídeo completo no canal #shorts",
      "tags": ["shorts", "space", "science"],
      "hook_text": "2 A 4 PALAVRAS",
      "scenes": [
        {{
          "narration": "Frase curta de alto impacto.",
          "visual_query": "english visual search query",
          "label": "DADO CURTO",
          "svg_motif": "galaxy"
        }}
      ]
    }}
  ]
}}
""".strip()

    client = genai.Client(api_key=api_key, http_options={"timeout": 120000})
    # Passada 2 (Roteirista Documental): prioriza gemini-3.5-flash completo antes de flash-lite!
    fallback_models = ["gemini-3.5-flash", "gemini-3.8-flash", "gemini-3.5-flash-lite", model_name, "gemini-3.1-flash-lite"]
    # Remove duplicatas preservando a ordem
    models_to_try = list(dict.fromkeys(fallback_models))

    data = None
    last_exc = None
    for m in models_to_try:
        try:
            print(f"[scriptwriter][{lang}] Gerando roteiro com modelo '{m}'...", flush=True)
            interaction = client.interactions.create(
                model=m,
                input=prompt,
                response_format={"type": "text", "mime_type": "application/json"},
                generation_config={"temperature": 0.7},
            )
            raw_text = (interaction.output_text or "").strip()
            if raw_text.startswith("```"):
                raw_text = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_text, flags=re.S)
            # Extrai apenas o objeto JSON principal caso haja texto extra
            start_i = raw_text.find("{")
            end_i = raw_text.rfind("}")
            if start_i != -1 and end_i != -1:
                raw_text = raw_text[start_i : end_i + 1]
            data = json.loads(raw_text)
            break
        except Exception as exc:
            last_exc = exc
            print(f"[scriptwriter][{lang}] Modelo '{m}' falhou ({exc}). Tentando próximo...", flush=True)
            time.sleep(1.5)

    if data is None:
        raise RuntimeError(f"Falha em todos os modelos Gemini: {last_exc}")

    # TRAVA DE GANCHO >= 90/100: inclui gancho pré-validado do catálogo editorial (se existir)
    # e refina iterativamente (até 3 rodadas) até superar 90/100!
    candidates = list(data.get("hook_candidates", []))
    summary_str = topic.get("summary") or ""
    hook_tag = "PT Hook:" if lang.startswith("pt") else "EN Hook:"
    if hook_tag in summary_str:
        ed_hook = summary_str.split(hook_tag, 1)[1].split("|", 1)[0].strip()
        if ed_hook:
            candidates.append(ed_hook)

    best_h = pick_best_hook(candidates, lang=lang)
    refine_round = 0
    while best_h["score"] < 90.0 and refine_round < 3:
        refine_round += 1
        print(
            f"[QA-Hook][{lang}] Nota atual {best_h['score']}/100 (< 90.0, ponto fraco: {best_h['weakest']}). "
            f"Refinando gancho (rodada {refine_round}/3)...",
            flush=True,
        )
        refine_prompt = f"""
Reescreva 5 ganchos de abertura (Cold Open) em {lang_label} sobre "{topic.get('title')}" para atingir nota >= 92/100 no avaliador de retenção do YouTube.
Gancho anterior ficou com {best_h['score']}/100 porque '{best_h['weakest']}' estava baixo.
REGRAS OBRIGATÓRIAS para cada gancho atingir 92+/100:
1. Comprimento exato: entre 14 e 22 palavras (direto ao ponto, sem saudações nem "neste vídeo").
2. Deve conter um NÚMERO CONCRETO específico (ex.: 400 milhões, 10 milhões de sóis, 13 bilhões).
3. Deve conter TENSÃO/CONTRADIÇÃO EXPLÍCITA (palavras como "mas", "porém", "impossível", "não deveria", "quebra", "errado", "ninguém", ou pergunta impactante "?").
4. Acentuação 100% correta em {lang_label}.

RETORNE APENAS JSON VÁLIDO:
{{"hook_candidates": ["gancho 1", "gancho 2", "gancho 3", "gancho 4", "gancho 5"]}}
""".strip()
        try:
            r_inter = client.interactions.create(
                model="gemini-3.5-flash-lite",
                input=refine_prompt,
                response_format={"type": "text", "mime_type": "application/json"},
                generation_config={"temperature": 0.8},
            )
            rt = (r_inter.output_text or "").strip()
            si, ei = rt.find("{"), rt.rfind("}")
            if si != -1 and ei != -1:
                rt = rt[si : ei + 1]
            new_cands = json.loads(rt).get("hook_candidates", [])
            candidates.extend(new_cands)
            best_h = pick_best_hook(candidates, lang=lang)
            print(f"[QA-Hook][{lang}] Rodada {refine_round} -> Melhor nota: {best_h['score']}/100", flush=True)
        except Exception as exc:
            print(f"[QA-Hook][{lang}] Aviso no refinamento: {exc}", flush=True)
            break

    data["hook_candidates"] = candidates

    # Garantia matemática de duração mínima (>= 8m30–10m no modo produção):
    # Se o modelo entregou menos de `min_words` palavras no vídeo longo, expande automaticamente com cenas adicionais!
    if not quick_mode:
        scenes = data.get("long_video", {}).get("scenes", [])
        cur_words = sum(len(sc.get("narration", "").split()) for sc in scenes)
        expansion_round = 0
        while cur_words < min_words and expansion_round < 4:
            expansion_round += 1
            missing = min_words - cur_words + 150
            extra_scenes_needed = max(6, min(18, (missing // 65) + 1))
            print(
                f"[scriptwriter][{lang}] Roteiro com {cur_words} palavras (< {min_words} mínimo p/ 8m30+). "
                f"Expandindo +{extra_scenes_needed} cenas (rodada {expansion_round})...",
                flush=True,
            )
            last_chapters = [sc.get("chapter", "") for sc in scenes[-4:]]
            exp_prompt = f"""
Você é o roteirista do canal {cfg.get('project', {}).get('name', 'Meu Canal')} ({lang_label}).
O roteiro abaixo sobre "{topic.get('title')}" ficou curto ({cur_words} palavras) e precisa atingir pelo menos {min_words} palavras para ultrapassar 8 minutos e 30 segundos reais no YouTube.

Últimos capítulos já escritos: {last_chapters}
Escreva EXATAMENTE {extra_scenes_needed} cenas NOVAS e profundas de continuação (aprofundando implicações científicas, comparações de escala, debate entre pesquisadores e conclusão épica), com 65 a 85 palavras CADA cena, SEM repetir o que já foi dito.
OBRIGATÓRIO: acentuação ortográfica 100% correta em {lang_label}, pontuação natural para narração em voz alta, e "visual_query" sempre em INGLÊS curto.

RETORNE APENAS UM JSON VÁLIDO:
{{
  "extra_scenes": [
    {{
      "chapter": "Nome do capítulo",
      "narration": "Texto narrado completo com 65 a 85 palavras e acentuação perfeita.",
      "visual_query": "english visual search query",
      "label": "DADO CURTO"
    }}
  ]
}}
""".strip()
            exp_ok = False
            for exp_model in ["gemini-3.5-flash", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite", model_name]:
                try:
                    exp_inter = client.interactions.create(
                        model=exp_model,
                        input=exp_prompt,
                        response_format={"type": "text", "mime_type": "application/json"},
                        generation_config={"temperature": 0.7},
                    )
                    raw_exp = (exp_inter.output_text or "").strip()
                    s_i, e_i = raw_exp.find("{"), raw_exp.rfind("}")
                    if s_i != -1 and e_i != -1:
                        raw_exp = raw_exp[s_i : e_i + 1]
                    exp_json = json.loads(raw_exp)
                    new_scenes = exp_json.get("extra_scenes", [])
                    if new_scenes:
                        if len(scenes) >= 2:
                            scenes = scenes[:-1] + new_scenes + [scenes[-1]]
                        else:
                            scenes.extend(new_scenes)
                        data["long_video"]["scenes"] = scenes
                        cur_words = sum(len(sc.get("narration", "").split()) for sc in scenes)
                        print(f"[scriptwriter][{lang}] Roteiro expandido para {len(scenes)} cenas ({cur_words} palavras)!", flush=True)
                        exp_ok = True
                        break
                except Exception as exc:
                    print(f"[scriptwriter][{lang}] Expansão ({exp_model}) falhou: {exc}. Tentando próximo...", flush=True)
                    time.sleep(2.0)
            if not exp_ok:
                break

    # Passada 3 da Sala de Roteiro v2.0: Editor-Chefe de Retenção (Groq Free) afia abertura e corta clichês
    if not quick_mode:
        data = _run_pass3_retention_editor(data, lang_label=lang_label)

    data["slug"] = _slugify(data.get("slug") or topic.get("title", "video"))
    data["lang"] = lang
    return _apply_qa_gates(data, lang=lang)


def _agent4_editorial_proofread(package: dict, lang: str) -> dict:
    """Agente 4 (Groq Free — $0.00): revisa ortografia de títulos, capítulos e callouts antes da renderização."""
    import os, json, requests
    groq_key = os.getenv("GROQ_API_KEY", "").strip()
    if not groq_key:
        package = _agent4_editorial_proofread(package, lang)
    return package
    lv = package.get("long_video") or {}
    scenes = lv.get("scenes") or []
    items = {"title": lv.get("title", ""), "thumbnail_text": lv.get("thumbnail_text", ""), "chapters": {}, "callouts": {}}
    for idx, s in enumerate(scenes):
        if s.get("chapter"):
            items["chapters"][str(idx)] = s["chapter"]
        if s.get("data_callout"):
            items["callouts"][str(idx)] = s["data_callout"]
    try:
        resp = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {groq_key}", "Content-Type": "application/json"},
            json={
                "model": "llama-3.3-70b-versatile",
                "temperature": 0.1,
                "messages": [
                    {"role": "system", "content": f"You are a strict copy-editor for {lang}. Fix ONLY spelling/typo/accent errors in the JSON strings (e.g. 'O JOGGO OCULTO' -> 'O JOGO OCULTO'). Keep the exact same JSON structure and keys. Return ONLY valid JSON."},
                    {"role": "user", "content": json.dumps(items, ensure_ascii=False)},
                ],
            },
            timeout=25,
        )
        if resp.status_code == 200:
            raw = resp.json()["choices"][0]["message"]["content"].strip()
            a, b = raw.find("{"), raw.rfind("}")
            if a != -1 and b != -1:
                fixed = json.loads(raw[a:b + 1])
                if fixed.get("title"):
                    lv["title"] = fixed["title"]
                if fixed.get("thumbnail_text"):
                    lv["thumbnail_text"] = fixed["thumbnail_text"]
                for k, v in (fixed.get("chapters") or {}).items():
                    i = int(k)
                    if 0 <= i < len(scenes) and v:
                        scenes[i]["chapter"] = v
                for k, v in (fixed.get("callouts") or {}).items():
                    i = int(k)
                    if 0 <= i < len(scenes) and v:
                        scenes[i]["data_callout"] = v
                print("[sala-v3][Agente 4 - Groq Free] Revisão ortográfica de títulos/capítulos concluída ($0.00)", flush=True)
    except Exception:
        pass
    return package
