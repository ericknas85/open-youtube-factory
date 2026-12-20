<div align="center">

# Open YouTube Factory

**Your complete automated YouTube channel factory (Long-form 16:9 + Shorts 9:16, 1 or 2 languages) for ANY niche, running 100% at $0/month - from niche research to automated scheduling and weekly retention reports.** Everything runs locally on your PC using your own free API keys.

[![MIT License](https://img.shields.io/badge/License-MIT-34d399?style=flat-square)](LICENSE)
[![Cost](https://img.shields.io/badge/Cost-%240%2Fmonth-brightgreen?style=flat-square)](#100-free-apis-used)
[![Tested on Windows](https://img.shields.io/badge/Tested%20on-Windows%2011%20%2F%20PowerShell-1e293b?style=flat-square)](#compatibility--real-world-performance)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?style=flat-square)](#manual-installation)
[![Language](https://img.shields.io/badge/Docs-EN%20%7C%20PT--BR-a78bfa?style=flat-square)](README.pt-BR.md)

<p align="center">
  <img src="assets/youtube-factory-demo.gif" alt="Animated pipeline from research to scheduling and analytics" width="760" />
</p>

**[English](README.md) | [Português (Brasil)](README.pt-BR.md)**

</div>

---

Works for **any niche** (Psychology, History, Finance, Health, Business, Science, Tech, Pop Culture, Education, and more): researches outlier viral videos in your niche via `yt-dlp`, writes cinematic scripts using a **3-Model Free Writers' Room** (OpenRouter `:free` + Gemini 3.5 Flash + Groq), generates exclusive scenes with **free Cloudflare FLUX** (reusing 100% of images across languages), masters narration with **Spotify Pedalboard**, renders on a regular CPU (no expensive GPU required), **auto-schedules** via YouTube Data API v3, and pulls **retention reports** via YouTube Analytics API.

---

## Transparency, Policies & Security

> **All credentials are 100% yours and stay strictly on your local machine.** No API key, token, or video is ever shared with anyone.

- **YouTube AI Disclosure Compliance:** Every uploaded video automatically sets `containsSyntheticMedia: true` (*Altered or synthetic content*) and `selfDeclaredMadeForKids: false`.
- **Hard Anti-Cost Guard on OpenRouter:** The code explicitly rejects any model that does not end in `:free`, making it impossible to spend a single cent even without a spending cap.
- **100% Independent Quotas:** Each user runs on their own free-tier accounts (YouTube API + 10,000 Cloudflare neurons/day).

---

## Install with One Prompt (Recommended - 100% Beginner-Friendly)

Even if you have **never written a line of code**, open an empty folder in **Google Antigravity**, **Claude Code**, or **Cursor**, paste the prompt below, and send:

```text
Install and configure Open YouTube Factory following the guide at
https://raw.githubusercontent.com/ericknas85/open-youtube-factory/main/INSTALL.md
Read the entire guide before running any command, tell me what you will do,
explain everything step by step in plain language, and guide me one stage at a time
using multiple-choice questions.
```

The interactive assistant will check your PC, help you pick and validate a niche with real YouTube data, walk you through creating each free API key click by click, verify everything with `verificar_ambiente.py`, produce your episodes, and leave the overnight PowerShell command ready!

Once configured (one time only), daily production runs **straight from PowerShell**, without even opening an AI agent.

> Prefer manual setup? Jump to [Manual Installation](#manual-installation).

---

## What's Inside

| Component | What It Is | What It Does |
|---|---|---|
| **Interactive Guide + Agent Skill** ([`INSTALL.md`](INSTALL.md) + [`.agents/skills/youtube-channel-factory/`](.agents/skills/youtube-channel-factory/SKILL.md)) | 8-step beginner-friendly assistant | Validates your niche on YouTube, adapts the engine to any topic, tests all free keys, and sets up publishing + analytics |
| **1-Click Environment Check** ([`verificar_ambiente.py`](verificar_ambiente.py)) | Automatic local diagnostics | Checks Python, FFmpeg, packages, `.env`, `config.yaml`, and free API connectivity |
| **Writers' Room v2.0** ([`src/scriptwriter.py`](src/scriptwriter.py) + [`src/research.py`](src/research.py)) | 3 free AI agents in sequence | **Agent 1** (OpenRouter 550B `:free`) builds the factual dossier -> **Agent 2** (Gemini 3.5 Flash) writes a cliché-free script -> **Agent 3** (Groq) sharpens the first 90s for maximum retention |
| **Visual Engine + Bilingual Cache** ([`src/media_fetcher.py`](src/media_fetcher.py) + [`src/native_motion.py`](src/native_motion.py)) | Free AI scenes + 3D Parallax + Title Cards on CPU | Generates scenes via free Cloudflare FLUX matching your niche (`video.style_bible`), **reuses 100% of images across languages**, and mixes HD B-Roll (Pixabay/Wikimedia) |
| **Audio Studio** ([`src/tts.py`](src/tts.py) + [`src/audio_master.py`](src/audio_master.py) + [`src/music_director.py`](src/music_director.py)) | Neural TTS + Spotify Pedalboard mastering | Free neural voices (Edge-TTS), studio EQ/compression, music with *Sidechain Ducking*, CC0 SFX, and `-14 LUFS` 48kHz stereo normalization |
| **Publishing & Analytics** ([`src/batch_uploader.py`](src/batch_uploader.py) + [`src/channel_analytics.py`](src/channel_analytics.py)) | YouTube API v3 scheduler + metrics extractor | Schedules long-form (e.g., Mon/Wed/Fri) + daily Shorts with zero date collisions and generates reports with views, retention %, watch hours, and traffic sources |
| **Overnight Batch Runner** ([`rodar_lote_noite.ps1`](rodar_lote_noite.ps1)) | Single PowerShell script to run while you sleep | Produces the selected batch, schedules everything on YouTube, and auto-cleans temporary `_work` folders |

---

## Core Commands

### 1. Research & Plan
| Action | Command | Cost |
|---|---|---|
| Research viral competitor outliers in your niche | `.\.venv\Scripts\python.exe -u -m src.viral_research` | $0 |
| Validate hook scores (`>= 90/100`) and thumbnails (`100/100`) | `.\.venv\Scripts\python.exe -u -m src.editorial_pack` | $0 |
| Verify Python, FFmpeg, and all free API keys | `.\.venv\Scripts\python.exe -u verificar_ambiente.py` | $0 |

### 2. Produce Videos (16:9 Long-form + 9:16 Shorts + 1080p Thumbnails)
| Action | Command | Cost |
|---|---|---|
| Generate official channel trailer | `.\.venv\Scripts\python.exe -u -m src.trailer_builder --langs en` | $0 |
| Produce Episode #01 (Long + 2 Shorts + Thumbnail) | `.\.venv\Scripts\python.exe -u run_pipeline.py --editorial-id 1 --langs en` | $0 |
| **Overnight batch:** produce + schedule + clean temp files | `.\rodar_lote_noite.ps1 1 2` | $0 |

### 3. Schedule & Analyze
| Action | Command | Cost |
|---|---|---|
| Dry-run the publishing schedule before uploading | `.\.venv\Scripts\python.exe -u -m src.batch_uploader --dry-run` | $0 |
| Upload and schedule all ready videos automatically | `.\.venv\Scripts\python.exe -u -m src.batch_uploader --langs en` | $0 |
| Generate views, retention %, and watch-hour report | `.\.venv\Scripts\python.exe -u -m src.channel_analytics --langs en --days 28` | $0 |

---

## Architecture Under the Hood

```mermaid
flowchart LR
    A["yt-dlp Outliers + Wikipedia + Sources"] --> B["Writers Room v2.0<br/>OpenRouter :free 550B -> Gemini 3.5 Flash -> Groq Free"]
    B --> C["QA Gates<br/>Hook >= 90/100 + Thumb 100/100"]
    C --> D["Visual Engine<br/>Free Cloudflare FLUX + Bilingual Cache + HD B-Roll + 3D Parallax"]
    C --> E["Audio Studio<br/>Edge-TTS + Pedalboard + Sidechain Ducking + CC0 SFX (-14 LUFS)"]
    D --> F["FFmpeg CPU Render<br/>10-12m Long + 2 Shorts + 1080p Thumb"]
    E --> F
    F --> G["YouTube Data API v3<br/>Collision-Free Fixed Schedule"]
    G --> H["YouTube Analytics API<br/>Weekly Retention Report"]
```

---

## 100% Free APIs Used

| Service | Role in Pipeline | Free Tier Limit | Get Your Key |
|---|---|---|---|
| **Google Gemini API** | Lead Scriptwriter (`gemini-3.5-flash`) + AI Vision Gate | Free Tier | [aistudio.google.com/apikey](https://aistudio.google.com/apikey) |
| **Cloudflare Workers AI** | Exclusive scene generation (`flux-1-schnell`) | **10,000 neurons/day** (~150 images/day) | [dash.cloudflare.com](https://dash.cloudflare.com) |
| **Groq** | Retention Editor-in-Chief (`qwen/qwen3.8-27b`) | Free Tier | [console.groq.com/keys](https://console.groq.com/keys) |
| **OpenRouter (`:free`)** | Factual Researcher (`nemotron-3-ultra-550b:free`) | **$0** *(strict `:free` code lock)* | [openrouter.ai/keys](https://openrouter.ai/keys) |
| **Pixabay** | Watermark-free HD B-Roll | Free | [pixabay.com/api/docs](https://pixabay.com/api/docs/) |
| **Freesound (optional)** | CC0 sound effects (whoosh, boom, riser) | Free | [freesound.org/apiv2/apply](https://freesound.org/apiv2/apply/) |
| **YouTube Data + Analytics API** | Auto-scheduling + retention metrics | Free | [console.cloud.google.com](https://console.cloud.google.com) |

---

## Manual Installation

### Prerequisites
- **Python 3.12+**
- **FFmpeg** on your PATH (Windows PowerShell: `winget install Gyan.FFmpeg`)

### Setup
```powershell
git clone https://github.com/ericknas85/open-youtube-factory.git
cd open-youtube-factory

python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

copy .env.example .env
copy config.example.yaml config.yaml
```

1. Open `.env` and paste your free API keys.
2. Open `config.yaml` and set your channel name, niche, voice, and visual style (`video.style_bible`).
3. Run `.\.venv\Scripts\python.exe -u verificar_ambiente.py` to confirm every check passes `[OK]`.
4. Drop 6 to 9 tracks from the YouTube Audio Library into `assets\music\real\`.

---

## Compatibility & Real-World Performance

- **Tested on:** Windows 11 / PowerShell 5.1, Intel Core i7-7500U, 20 GB RAM (**100% CPU, no dedicated GPU needed**).
- **Average render time:** ~1h30m per 10-12 min episode + 2 Shorts (~2h45m for a bilingual pair with visual cache reuse).
- **Free daily capacity:** **2 full bilingual episodes per night** (4 long-form + 8 Shorts = **12 videos/day at $0**).

---

## Related Open-Source Packs by Erick Nascimento

- [`ops-agent-skills`](https://github.com/ericknas85/ops-agent-skills) - Agent Skills for Business Operations, Process Mapping, Make.com, SOPs, ROI, LGPD & Human Copy
- [`whatsapp-ai-ops-skills`](https://github.com/ericknas85/whatsapp-ai-ops-skills) - Vendor-agnostic Agent Skills & templates for production WhatsApp AI operations
- [`shopify-ai-ops-skills`](https://github.com/ericknas85/shopify-ai-ops-skills) - Agent Skills & templates for Shopify GraphQL AI cataloging, SEO/GEO, CRO & Unit Economics

- Portfolio: [ericknascimento.com](https://ericknascimento.com) | LinkedIn: [linkedin.com/in/enascimento85](https://www.linkedin.com/in/enascimento85/)

---

## Contributing & License

Contributions are welcome! See [CONTRIBUTING.md](CONTRIBUTING.md). Distributed under the [MIT License](LICENSE).
