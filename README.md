# Open YouTube Factory

**Sua fábrica completa de canais do YouTube (longos + Shorts, 1 ou 2 idiomas) rodando 100% a R$ 0/mês — do estudo de nicho ao agendamento automático e relatório de métricas.** Nada é publicado sem a sua configuração, tudo roda na sua máquina e com as suas próprias chaves grátis.

[![Licença MIT](https://img.shields.io/badge/licença-MIT-blue)](LICENSE)
[![Custo](https://img.shields.io/badge/custo-R$%200%2Fmês-brightgreen)](#apis-100-gratuitas-usadas)
[![Testado no Windows](https://img.shields.io/badge/testado%20no-Windows%2011%20%2F%20PowerShell-lightgrey)](#compatibilidade)
[![Python 3.12](https://img.shields.io/badge/python-3.12%2B-3776AB)](#instalação-manual)

Pesquisa outliers virais reais no YouTube com `yt-dlp`, escreve roteiros cinematográficos com uma **Sala de Roteiro de 3 modelos gratuitos** (arXiv + OpenRouter `:free` + Gemini 3.5 Flash + Groq), gera visuais exclusivos com **Cloudflare FLUX grátis** (com cache bilíngue que corta o consumo pela metade), renderiza **Motion Graphics 3D nativos em CPU** (sem GPU cara e sem navegador headless), masteriza a narração com **Spotify Pedalboard**, **agenda automaticamente** na YouTube Data API v3 e entrega **relatórios semanais** pela YouTube Analytics API.

---

## Aviso de transparência, políticas e segurança

> **Todas as credenciais são 100% suas e ficam apenas no seu computador.** Nenhuma chave, token OAuth ou vídeo sai da sua máquina para terceiros.

- **Conformidade com o YouTube (IA):** todo vídeo enviado pela API marca automaticamente `containsSyntheticMedia: true` (*Conteúdo alterado ou sintético*) e `selfDeclaredMadeForKids: false`.
- **Trava anti-custo no OpenRouter:** o código recusa com erro qualquer modelo do OpenRouter que não tenha sufixo `:free` — **matematicamente impossível gastar 1 centavo** mesmo sem limite de gasto na chave.
- **Originalidade real:** os roteiros são construídos a partir de artigos científicos/fontes reais + estrutura narrativa autoral (*Open Loops*, analogias visuais e trava de gancho `>= 90/100`), não cópias de outros canais.
- **Cotas 100% independentes:** cada pessoa usa as próprias contas grátis (100 uploads/dia no YouTube API + 10.000 neurons/dia na Cloudflare).

---

## Instalar com um prompt (Recomendado)

Se você usa **Google Antigravity**, **Claude Code** ou **Cursor**, abra uma pasta vazia no seu computador, cole o texto abaixo e envie:

```text
Instale e configure o Open YouTube Factory seguindo o guia
https://raw.githubusercontent.com/ericknas85/open-youtube-factory/main/INSTALL.md
Leia o guia inteiro antes de rodar qualquer comando, me diga o que vai fazer
e me conduza etapa por etapa fazendo perguntas de múltipla escolha.
```

O agente vai clonar o projeto, instalar as dependências, **validar o seu nicho com dados reais do YouTube**, ajudar você a gerar cada chave grátis passo a passo, adaptar o visual e a voz para o seu tema e deixar o comando noturno pronto no PowerShell.

Depois de configurado (1 única vez), a produção diária roda **direto no PowerShell**, sem nem precisar abrir o agente!

> Prefere instalar à mão? Veja [Instalação manual](#instalação-manual).

---

## O que vem no pacote

| Parte | O que é | O que faz |
|---|---|---|
| **Skill Interativa** ([`.agents/skills/youtube-channel-factory/`](.agents/skills/youtube-channel-factory/SKILL.md)) | Assistente guiado em 8 etapas para Antigravity / agentes | Valida nicho com `yt-dlp`, adapta o motor para qualquer tema, testa suas chaves grátis, configura agendamento e analytics |
| **Sala de Roteiro v2.0** ([`src/scriptwriter.py`](src/scriptwriter.py) + [`src/research.py`](src/research.py)) | Pipeline de 3 agentes de IA em sequência | **Agente 1** (arXiv + OpenRouter 550B `:free`) levanta fatos reais → **Agente 2** (Gemini 3.5 Flash) escreve 10–12 min sem clichês → **Agente 3** (Groq) afia a retenção dos primeiros 90s |
| **Motor Visual IMAX + Cache** ([`src/media_fetcher.py`](src/media_fetcher.py) + [`src/native_motion.py`](src/native_motion.py)) | Gerador visual + 6 animações 3D nativas em Python/FFmpeg | Gera cenas exclusivas no Cloudflare FLUX grátis, **reaproveita 100% das imagens entre idiomas**, intercala B-Roll HD (Pixabay/NASA) e renderiza Parallax 3D + Title Cards de Ato na CPU |
| **Estúdio de Áudio** ([`src/tts.py`](src/tts.py) + [`src/audio_master.py`](src/audio_master.py) + [`src/music_director.py`](src/music_director.py)) | Narração neural + masterização Spotify Pedalboard | Vozes neurais grátis (Edge-TTS), EQ/compressor de estúdio, trilha real com *Sidechain Ducking*, SFX CC0 e normalização `-14 LUFS` 48kHz stereo |
| **Publicação & Analytics** ([`src/batch_uploader.py`](src/batch_uploader.py) + [`src/channel_analytics.py`](src/channel_analytics.py)) | Agendador YouTube API v3 + extrator de métricas | Agenda longos (ex.: Seg/Qua/Sex) + Shorts diários com controle anti-colisão e gera relatórios em Markdown com views, retenção %, horas assistidas e origens de tráfego |
| **Rotina Noturna** ([`rodar_lote_noite.ps1`](rodar_lote_noite.ps1)) | Script único de PowerShell para rodar dormindo | Produz o lote de episódios (PT + EN), agenda tudo no YouTube e limpa pastas temporárias `_work` automaticamente |

---

## Tudo que dá para fazer

Depois de configurado, você controla tudo por comandos simples ou pedindo em português ao seu agente:

### Pesquisa e planejamento (de 1 a infinitos episódios)

| Peça assim (ou rode no terminal) | O que o sistema faz | Custo |
|---|---|---|
| *"Pesquise os vídeos virais no nicho de psicologia / história / finanças"* (`python -m src.viral_research`) | Varre os últimos 35 vídeos dos concorrentes via `yt-dlp` e calcula o **multiplicador de outlier** (`views / mediana`) | R$ 0 |
| *"Planeje 20 episódios calibrados com ganchos acima de 90/100"* (`python -m src.editorial_pack`) | Cria a temporada (de `1` a quantos episódios quiser) validando automaticamente nota de gancho (`>= 90/100`) e par Título+Capa (`100/100`) | R$ 0 |

### Produção de vídeos (Longos 16:9 + Shorts 9:16 + Thumbnails)

| Peça assim (ou rode no terminal) | O que o sistema faz | Custo |
|---|---|---|
| `python -u -m src.trailer_builder --langs pt-BR en-US` | Gera os trailers oficiais de 45s nos dois idiomas com vinheta, capa e texto pronto para o Studio | R$ 0 |
| `python -u run_pipeline.py --editorial-id 1 --langs pt-BR en-US` | Produz o Episódio #01 completo: 2 vídeos longos (10–12 min) + 4 Shorts + 2 Thumbnails 1920×1080 (com cache visual PT→EN) | R$ 0 |
| `.\rodar_lote_noite.ps1 6 7` | **Rotina noturna completa:** produz os EPs #06 e #07 (PT + EN), agenda tudo no YouTube e limpa temporários enquanto você dorme | R$ 0 |

### Publicação automática e análise de resultados

| Peça assim (ou rode no terminal) | O que o sistema faz | Custo |
|---|---|---|
| `python -u -m src.batch_uploader --dry-run` | Simula a grade completa (Seg/Qua/Sex + 1 Short/dia) antes de enviar qualquer vídeo | R$ 0 |
| `python -u -m src.batch_uploader --langs pt-BR en-US` | Sobe vídeos, capas, capítulos e tags e **agenda automaticamente** sem nunca duplicar nem colidir datas | R$ 0 |
| `python -u -m src.channel_analytics --langs pt-BR en-US --days 28` | Puxa métricas reais dos canais (inscritos, views, horas assistidas, retenção %, origens de tráfego) e salva em `editorial/RELATORIO_ANALYTICS.md` | R$ 0 |

---

## Como funciona por dentro

```mermaid
flowchart LR
    A["yt-dlp Outliers + arXiv + Wikipedia"] --> B["Sala de Roteiro v2.0<br/>OpenRouter :free 550B -> Gemini 3.5 Flash -> Groq Free"]
    B --> C["Travas de QA<br/>Gancho >= 90/100 + Capa 100/100"]
    C --> D["Visual Engine<br/>Cloudflare FLUX Gratis + Cache PT->EN + B-Roll HD + Motion 3D"]
    C --> E["Audio Engine<br/>Edge-TTS + Pedalboard + Sidechain Ducking + SFX CC0 (-14 LUFS)"]
    D --> F["Render FFmpeg CPU<br/>Longo 10-12m + 2 Shorts + Thumb 1080p"]
    E --> F
    F --> G["YouTube Data API v3<br/>Agendamento Fixo Anti-Colisao"]
    G --> H["YouTube Analytics API<br/>Relatorio Semanal Automatico"]
```

---

## APIs 100% gratuitas usadas

| Serviço | Papel no sistema | Limite gratuito | Onde criar a chave |
|---|---|---|---|
| **Google Gemini API** | Roteirista principal (`gemini-3.5-flash`) + Portão de Visão IA | Free Tier | [aistudio.google.com/apikey](https://aistudio.google.com/apikey) |
| **Cloudflare Workers AI** | Geração de cenas exclusivas (`flux-1-schnell`) | **10.000 neurons/dia** (~150 imagens/dia, renova às 21h BRT) | [dash.cloudflare.com](https://dash.cloudflare.com) |
| **Groq** | Editor-Chefe de Retenção (`qwen/qwen3.8-27b`) | Free Tier | [console.groq.com/keys](https://console.groq.com/keys) |
| **OpenRouter (`:free`)** | Pesquisador Científico (`nemotron-3-ultra-550b:free`) | **R$ 0** *(trava `:free` obrigatória no código)* | [openrouter.ai/keys](https://openrouter.ai/keys) |
| **Pixabay + NASA** | B-Roll real em HD/4K (sem marca d'água) | Grátis | [pixabay.com/api/docs](https://pixabay.com/api/docs/) |
| **Freesound (opcional)** | Efeitos sonoros CC0 (whoosh, boom, riser) | Grátis | [freesound.org/apiv2/apply](https://freesound.org/apiv2/apply/) |
| **YouTube Data + Analytics API** | Upload/agendamento automático (**100 uploads/dia**) e métricas | Grátis | [console.cloud.google.com](https://console.cloud.google.com) |

---

## Instalação manual

### Pré-requisitos
- **Python 3.12+**
- **FFmpeg** no PATH (no Windows: `winget install Gyan.FFmpeg`)

### Passo a passo
```powershell
git clone https://github.com/ericknas85/open-youtube-factory.git
cd open-youtube-factory

python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt

copy .env.example .env
copy config.example.yaml config.yaml
```

1. Cole suas chaves grátis no `.env`.
2. Ajuste o nome do canal, nicho, voz e `video.style_bible` no `config.yaml`.
3. Coloque 6–9 trilhas da YouTube Audio Library em `assets/music/real/` (`1..3_mystery.mp3`, `1..3_tension.mp3`, `1..3_wonder.mp3`).
4. Rode o teste do primeiro episódio:
   ```powershell
   .\.venv\Scripts\python.exe -u run_pipeline.py --editorial-id 1 --langs pt-BR
   ```

---

## Compatibilidade e desempenho real

- **Testado em:** Windows 11 / PowerShell 5.1, Intel Core i7-7500U, 20 GB RAM (**100% CPU, não precisa de placa de vídeo dedicada!**).
- **Tempo médio de render:** ~1h30min por vídeo longo de 12 min + 2 Shorts (~2h45min o par bilíngue PT + EN com cache visual).
- **Capacidade diária gratuita:** **2 episódios bilíngues completos por noite** (4 vídeos longos + 8 Shorts = **12 vídeos/dia a R$ 0**, com folga dentro dos 10.000 neurons/dia da Cloudflare).

---

## Perguntas frequentes (FAQ)

- **Funciona para outros nichos além de espaço/ciência?**
  Sim! Basta alterar `project.niche`, `voices`, `video.style_bible` no `config.yaml`, ajustar o tom em `templates/voice.md` e apontar `src/viral_research.py` para os concorrentes do seu nicho *(a Skill interativa faz tudo isso automaticamente com você!)*.
- **O OpenRouter pode cobrar meu cartão se eu esquecer de pôr limite?**
  Não. A função `_call_openrouter_free` em `src/scriptwriter.py` tem uma trava rígida que bloqueia qualquer chamada sem o sufixo `:free`.
- **Preciso passar por auditoria do YouTube para agendar vídeos via API?**
  Não mais — o YouTube Data API v3 já libera **100 uploads/dia por padrão** e permite agendar diretamente com `publishAt` na sua própria conta Google Cloud.
- **Onde ficam os arquivos prontos caso eu prefira subir manualmente?**
  Cada episódio gera a pasta `output/<data>_<slug>/<idioma>/` contendo o MP4 longo, os 2 Shorts MP4, a Thumbnail 1080p e o arquivo `COPIAR_E_COLAR_STUDIO.txt` pronto para copiar e colar.

---

## Licença

Distribuído sob a [Licença MIT](LICENSE). Use, adapte para o seu nicho e contribua com melhorias!
