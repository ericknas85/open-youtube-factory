---
name: youtube-channel-factory
description: Interactive 8-stage setup wizard to design, validate, configure, brand, and automate a 100% zero-cost ($0) YouTube documentary or Shorts channel (single-language or bilingual) in ANY niche using Open YouTube Factory. Trigger when the user asks to create a new YouTube channel, configure this repository for a new niche/topic, set up the API keys, or automate publishing and analytics.
---

# YouTube Channel Factory — Interactive 8-Stage Setup Skill

Guide the user **one stage at a time**, asking concise **multiple-choice questions** at every decision point. Never dump all 8 stages at once. Always keep everything **100% zero-cost ($0)** unless the user explicitly asks for a paid tier.

---

## Stage 1 — Niche Discovery & Real Viral Validation (`yt-dlp`)
1. Ask the user for 1–3 topic ideas or broad interests (e.g., Space/Science, History, Psychology, Personal Finance, Health, True Crime, Tech, Curiosities).
2. Identify 5–8 top-performing competitor channels on YouTube in that niche (in the user's target language(s)).
3. Update `CHANNELS` in `src/viral_research.py` and run `.\.venv\Scripts\python.exe -u -m src.viral_research` to compute real **Outlier Multipliers** (`views / channel_median`).
4. Present a concise Niche Verdict (demand, saturation, top outlier formulas, estimated RPM tier) and propose **3 distinct channel positioning angles** as multiple-choice options.

## Stage 2 — Format, Languages, Voice & Visual Style Bible
Ask the user (multiple-choice):
- **Format:** Long-form (8–12 min) + derived Shorts, or Shorts-only (`9:16`)?
- **Languages:** Single language (e.g., `pt-BR` or `en-US`) or Bilingual (`pt-BR` + `en-US` with shared visual cache cutting AI image generation by 50%)?
- **Narrator Voice:** Male or Female Edge-TTS neural voice (e.g., `pt-BR-AntonioNeural` / `pt-BR-FranciscaNeural`, `en-US-ChristopherNeural` / `en-US-AvaNeural`).
- **Visual Aesthetic (Style Bible):** e.g., *70mm IMAX Photorealistic Cinema*, *Editorial 2D Vector/Illustration*, *Historical Oil-Painting Documentary*, *Minimalist 3D Pastel*, or *Custom*.

Then automatically generate/update:
- `config.yaml` (copied from `config.example.yaml` with the user's channel name, niche, voices, `video.style_bible`, and category ID).
- `templates/voice.md` (custom editorial tone & anti-cliché rules for the chosen niche).
- Adapt `src/media_fetcher.py` (remove space-specific search anchors if the niche is not space; keep AI Art Director vision gate aligned with the chosen niche).

## Stage 3 — Guided Zero-Cost ($0) API Keys Setup & Live Verification
Walk the user through copying `.env.example` to `.env` and creating **free, no-credit-card** keys on their own accounts:
1. **Google Gemini API (`GEMINI_API_KEY`)** — `https://aistudio.google.com/apikey`
2. **Cloudflare Workers AI (`CF_ACCOUNT_ID` + `CF_API_TOKEN`)** — `https://dash.cloudflare.com` (10,000 free neurons/day ≈ 150 FLUX images/day!)
3. **Groq Free Tier (`GROQ_API_KEY`)** — `https://console.groq.com/keys` (Agent 3 Retention Editor)
4. **OpenRouter Free Tier (`OPENROUTER_API_KEY`)** — `https://openrouter.ai/keys` *(strictly `:free` models enforced in code — `$0.00` guaranteed!)*
5. **Pixabay API (`PIXABAY_API_KEY`)** — `https://pixabay.com/api/docs/` (free HD B-Roll)
6. **Freesound API (`FREESOUND_API_KEY`, optional)** — `https://freesound.org/apiv2/apply/` (CC0 cinema SFX)

After the user pastes the keys into `.env`, run a **live non-printing smoke test** (NEVER echo API keys!) confirming each provider returns `HTTP 200`.

## Stage 4 — Branding & Royalty-Free Music
1. Help the user create/generate their **Avatar (`800x800`)**, **Banner (`2560x1440` with verified `1546x423` mobile safe zone)**, and **Watermark (`150x150`)** in `branding/`.
2. Instruct the user to download 6–9 royalty-free tracks from **YouTube Audio Library** matching their niche mood into `assets/music/real/` (`1..3_mystery.mp3`, `1..3_tension.mp3`, `1..3_wonder.mp3`).
3. Render the official 3-second channel bumper (`src/intro_builder.py`).

## Stage 5 — Flexible Editorial Season Planning (`1` to `∞` Episodes)
1. Ask the user how many episodes they want to plan now (e.g., `5`, `10`, `20`, `30`, or continuous auto-discovery mode).
2. Using the real `yt-dlp` outlier data from Stage 1, generate the episode list in `src/editorial_pack.py` and run `python -m src.editorial_pack` until **100% of hooks score >= 90/100** and **100% of Title+Thumbnail pairs score 100/100**.

## Stage 6 — Channel Trailer + Episode #01 Visual QA
1. Give the user the PowerShell/terminal command to render the **Channel Trailer** (`src/trailer_builder.py`) and **Episode #01** (`run_pipeline.py --editorial-id 1`).
2. Visually inspect the generated thumbnails and sample video frames; refine voice speed, style bible, or pacing until the user approves.

## Stage 7 — 100% Automated YouTube Publishing & Scheduling
1. Guide the user to create their own free Google Cloud project (`https://console.cloud.google.com`), enable **YouTube Data API v3** and **YouTube Analytics API**, configure OAuth scopes (`youtube.upload`, `youtube.readonly`, `yt-analytics.readonly`), and download `credentials/client_secret_*.json`.
2. Ask the user for their fixed weekly publishing schedule (e.g., Mon/Wed/Fri at 18:00 local + 1 Short/day) and configure `src/batch_uploader.py`.
3. Run `python -m src.batch_uploader --dry-run`, then test **1 real scheduled upload (`--limit 1`)** and confirm it appears as **Scheduled** in YouTube Studio.
4. Provide the 1-line nightly batch command (`.\rodar_lote_noite.ps1 1 2`) so daily production runs outside Antigravity at `$0`.

## Stage 8 — Automated Weekly YouTube Analytics
1. Run `python -m src.channel_analytics --days 28` to authorize the separate read-only analytics token (`credentials/token_analytics_*.json`) and generate `editorial/RELATORIO_ANALYTICS.md`.
2. Offer to set up a recurring weekly schedule (e.g., Sunday 22:00) so the user receives a fresh retention, watch-time, and traffic-source report every Monday morning.
