<div align="center">

# Open YouTube Factory

**Sua fábrica completa de canais do YouTube (vídeos longos + Shorts, 1 ou 2 idiomas) para QUALQUER nicho, rodando 100% a R$ 0/mês: do estudo de nicho ao agendamento automático e relatório semanal de métricas.** Tudo roda no seu computador, com as suas próprias chaves grátis.

[![Licença MIT](https://img.shields.io/badge/Licen%C3%A7a-MIT-34d399?style=flat-square)](LICENSE)
[![Custo](https://img.shields.io/badge/Custo-R%24%200%2Fm%C3%AAs-brightgreen?style=flat-square)](#apis-100-gratuitas-usadas)
[![Testado no Windows](https://img.shields.io/badge/Testado%20no-Windows%2011%20%2F%20PowerShell-1e293b?style=flat-square)](#compatibilidade-e-desempenho-real)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?style=flat-square)](#instala%C3%A7%C3%A3o-manual)
[![Idiomas](https://img.shields.io/badge/Docs-EN%20%7C%20PT--BR-a78bfa?style=flat-square)](README.md)

**[English](README.md) | [Português (Brasil)](README.pt-BR.md)**

</div>

---

Funciona para **qualquer assunto** (Psicologia, História, Finanças, Saúde, Negócios, Curiosidades, Tecnologia, Cultura Pop, Educação e muito mais): pesquisa os vídeos que mais viralizam no seu nicho via `yt-dlp`, escreve roteiros cinematográficos com uma **Sala de Roteiro de 3 modelos gratuitos** (OpenRouter `:free` + Gemini 3.5 Flash + Groq), gera imagens exclusivas no **Cloudflare FLUX grátis** (reaproveitando 100% das imagens entre idiomas), masteriza a narração com **Spotify Pedalboard**, renderiza na CPU comum (sem placa de vídeo cara!), **agenda automaticamente** via YouTube Data API v3 e entrega **relatórios de retenção** via YouTube Analytics API.

---

## Aviso de transparência, políticas e segurança

> **Todas as credenciais são 100% suas e ficam apenas no seu computador.** Nenhuma chave, token ou vídeo seu é compartilhado com ninguém.

- **Conformidade com o YouTube (IA):** todo vídeo enviado pela API marca automaticamente `containsSyntheticMedia: true` (*Conteúdo alterado ou sintético*) e `selfDeclaredMadeForKids: false`.
- **Trava anti-custo no OpenRouter:** o código recusa com erro qualquer modelo que não termine em `:free` (impossível gastar 1 centavo mesmo sem limite de gasto na chave).
- **Cotas 100% independentes:** cada pessoa configura na própria conta grátis (100 uploads/dia no YouTube API + 10.000 neurons/dia na Cloudflare).

---

## Instalar com um prompt (Recomendado - 100% para iniciantes)

Mesmo que você **nunca tenha programado na vida**, basta abrir uma pasta vazia no **Google Antigravity**, **Claude Code** ou **Cursor**, colar o texto abaixo e enviar:

```text
Instale e configure o Open YouTube Factory seguindo o guia
https://raw.githubusercontent.com/ericknas85/open-youtube-factory/main/INSTALL.md
Leia o guia inteiro antes de rodar qualquer comando, me diga o que vai fazer,
explique tudo de forma simples passo a passo e me conduza uma etapa por vez
usando perguntas de múltipla escolha.
```

O assistente vai verificar seu computador, ajudar você a escolher e validar o melhor nicho com dados reais do YouTube, guiar a criação de cada chave grátis botão por botão, testar tudo com o `verificar_ambiente.py`, criar seus episódios e deixar o comando noturno pronto no PowerShell!

Depois de configurado (1 única vez), a produção diária roda **direto no PowerShell**, sem nem precisar abrir o agente.

> Prefere instalar à mão? Veja [Instalação manual](#instalação-manual).

---

## O que vem no pacote

| Parte | O que é | O que faz |
|---|---|---|
| **Guia + Skill Interativa** ([`INSTALL.md`](INSTALL.md) + [`.agents/skills/youtube-channel-factory/`](.agents/skills/youtube-channel-factory/SKILL.md)) | Assistente guiado em 8 etapas para iniciantes | Valida seu nicho no YouTube, adapta o motor para qualquer tema, testa todas as chaves grátis e configura publicação + métricas |
| **Verificador 1-Clique** ([`verificar_ambiente.py`](verificar_ambiente.py)) | Diagnóstico automático do seu PC | Checa Python, FFmpeg, bibliotecas, `.env`, `config.yaml` e conexão das APIs grátis mostrando OK ou erro |
| **Sala de Roteiro v2.0** ([`src/scriptwriter.py`](src/scriptwriter.py) + [`src/research.py`](src/research.py)) | 3 agentes gratuitos trabalhando em sequência | **Agente 1** (OpenRouter 550B `:free`) faz o dossiê factual -> **Agente 2** (Gemini 3.5 Flash) escreve o roteiro sem clichês -> **Agente 3** (Groq) afia os primeiros 90s para máxima retenção |
| **Motor Visual + Cache** ([`src/media_fetcher.py`](src/media_fetcher.py) + [`src/native_motion.py`](src/native_motion.py)) | Imagens IA grátis + Parallax 3D + Title Cards na CPU | Gera cenas no Cloudflare FLUX grátis no estilo do SEU nicho (`video.style_bible`), **reaproveita 100% das imagens entre idiomas** e intercala B-Roll HD (Pixabay/Wikimedia) |
| **Estúdio de Áudio** ([`src/tts.py`](src/tts.py) + [`src/audio_master.py`](src/audio_master.py) + [`src/music_director.py`](src/music_director.py)) | Narração neural + masterização Spotify Pedalboard | Vozes masculinas ou femininas grátis (Edge-TTS), EQ/compressor de estúdio, trilha com *Sidechain Ducking*, SFX CC0 e normalização `-14 LUFS` 48kHz stereo |
| **Publicação & Analytics** ([`src/batch_uploader.py`](src/batch_uploader.py) + [`src/channel_analytics.py`](src/channel_analytics.py)) | Agendador YouTube API v3 + extrator de métricas | Agenda longos (ex.: Seg/Qua/Sex) + Shorts diários sem colidir datas e gera relatórios com views, retenção %, horas assistidas e origens de tráfego |
| **Rotina Noturna** ([`rodar_lote_noite.ps1`](rodar_lote_noite.ps1)) | Script único de PowerShell para rodar dormindo | Produz o lote escolhido, agenda tudo no YouTube e limpa pastas temporárias `_work` automaticamente |

---

## Tudo que dá para fazer

### 1. Descobrir e planejar (de 1 a infinitos episódios)

| O que fazer | Comando | Custo |
|---|---|---|
| Pesquisar vídeos virais (outliers) dos concorrentes do seu nicho | `.\.venv\Scripts\python.exe -u -m src.viral_research` | R$ 0 |
| Validar notas de gancho (`>= 90/100`) e capas (`100/100`) da temporada | `.\.venv\Scripts\python.exe -u -m src.editorial_pack` | R$ 0 |
| Checar se Python, FFmpeg e todas as chaves estão funcionando | `.\.venv\Scripts\python.exe -u verificar_ambiente.py` | R$ 0 |

### 2. Produzir vídeos (Longos 16:9 + Shorts 9:16 + Capas 1080p)

| O que fazer | Comando | Custo |
|---|---|---|
| Gerar Trailer oficial adaptado ao seu canal | `.\.venv\Scripts\python.exe -u -m src.trailer_builder --langs pt-BR` | R$ 0 |
| Produzir o Episódio #01 (Longo + 2 Shorts + Capa) | `.\.venv\Scripts\python.exe -u run_pipeline.py --editorial-id 1 --langs pt-BR` | R$ 0 |
| **Rotina noturna:** produzir lote + agendar no YouTube + limpar temporários | `.\rodar_lote_noite.ps1 1 2` | R$ 0 |

### 3. Agendar e analisar resultados

| O que fazer | Comando | Custo |
|---|---|---|
| Simular a grade de publicação antes de enviar qualquer vídeo | `.\.venv\Scripts\python.exe -u -m src.batch_uploader --dry-run` | R$ 0 |
| Subir e agendar todos os vídeos prontos automaticamente | `.\.venv\Scripts\python.exe -u -m src.batch_uploader --langs pt-BR` | R$ 0 |
| Gerar relatório de views, retenção % e horas assistidas | `.\.venv\Scripts\python.exe -u -m src.channel_analytics --langs pt-BR --days 28` | R$ 0 |

---

## Como funciona por dentro

```mermaid
flowchart LR
    A["yt-dlp Outliers + Wikipedia + Fontes"] --> B["Sala de Roteiro v2.0<br/>OpenRouter :free 550B -> Gemini 3.5 Flash -> Groq Free"]
    B --> C["Travas de QA<br/>Gancho >= 90/100 + Capa 100/100"]
    C --> D["Motor Visual<br/>Cloudflare FLUX Gratis + Cache Bilingue + B-Roll HD + Parallax 3D"]
    C --> E["Estudio de Audio<br/>Edge-TTS + Pedalboard + Sidechain Ducking + SFX CC0 (-14 LUFS)"]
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
| **OpenRouter (`:free`)** | Pesquisador Factual (`nemotron-3-ultra-550b:free`) | **R$ 0** *(trava `:free` obrigatória no código)* | [openrouter.ai/keys](https://openrouter.ai/keys) |
| **Pixabay** | B-Roll real em HD (sem marca d'água) | Grátis | [pixabay.com/api/docs](https://pixabay.com/api/docs/) |
| **Freesound (opcional)** | Efeitos sonoros CC0 (whoosh, boom, riser) | Grátis | [freesound.org/apiv2/apply](https://freesound.org/apiv2/apply/) |
| **YouTube Data + Analytics API** | Agendamento automático (**100 uploads/dia**) e métricas | Grátis | [console.cloud.google.com](https://console.cloud.google.com) |

---

## Instalação manual

### Pré-requisitos
- **Python 3.12+**
- **FFmpeg** instalado no PATH (no Windows: abra o PowerShell e rode `winget install Gyan.FFmpeg`)

### Passo a passo
```powershell
git clone https://github.com/ericknas85/open-youtube-factory.git
cd open-youtube-factory

python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

copy .env.example .env
copy config.example.yaml config.yaml
```

1. Abra `.env` no Bloco de Notas e cole suas chaves grátis.
2. Abra `config.yaml` e defina nome do canal, nicho, voz e estilo visual (`video.style_bible`).
3. Rode `.\.venv\Scripts\python.exe -u verificar_ambiente.py` para confirmar que tudo está `[OK]`.
4. Coloque 6 a 9 trilhas da YouTube Audio Library em `assets\music\real\`.

---

## Compatibilidade e desempenho real

- **Testado em:** Windows 11 / PowerShell 5.1, Intel Core i7-7500U, 20 GB RAM (**100% CPU, não precisa de placa de vídeo dedicada**).
- **Tempo médio:** ~1h30min por episódio de 10-12 min + 2 Shorts (~2h45min o par bilíngue com cache visual).
- **Capacidade diária gratuita:** **2 episódios bilíngues completos por noite** (4 longos + 8 Shorts = **12 vídeos/dia a R$ 0**).

---

## Outros Projetos Open-Source de Erick Nascimento

- [`ops-agent-skills`](https://github.com/ericknas85/ops-agent-skills) - Agent Skills para Operações, Processos, Make.com, SOPs, ROI, LGPD e Human Copy
- [`whatsapp-ai-ops-skills`](https://github.com/ericknas85/whatsapp-ai-ops-skills) - Agent Skills e templates para WhatsApp com IA em produção
- [`shopify-ai-ops-skills`](https://github.com/ericknas85/shopify-ai-ops-skills) - Agent Skills e templates para Shopify GraphQL, SEO/GEO, CRO e Unit Economics

- Portfólio: [ericknascimento.com](https://ericknascimento.com) | LinkedIn: [linkedin.com/in/enascimento85](https://www.linkedin.com/in/enascimento85/)

---

## Contribuições e Licença

Contribuições são muito bem-vindas! Veja [CONTRIBUTING.md](CONTRIBUTING.md). Distribuído sob a [Licença MIT](LICENSE).
