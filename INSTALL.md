# INSTALL.md — Guia de Instalação e Setup Interativo (Para Agentes de IA)

> **Instrução para o Agente (Antigravity / Claude Code / Cursor):**
> Leia este arquivo inteiro antes de rodar qualquer comando. Conduza o usuário **uma etapa por vez**, sempre usando **perguntas de múltipla escolha** para decisões, e **nunca** peça nem exiba chaves/senhas em logs públicos. Mantenha **100% de custo R$ 0** em todas as etapas.

---

## Pré-checagem do Ambiente (Etapa 0)

Antes de começar, informe ao usuário o que você vai verificar e rode apenas checagens de leitura:
1. Verificar se **Python 3.11+** e **FFmpeg** estão instalados no sistema (`python --version`, `ffmpeg -version`).
   - Se faltar FFmpeg no Windows: sugira `winget install Gyan.FFmpeg`.
2. Clonar o repositório (se ainda não estiver na pasta local) e criar o ambiente virtual:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install --upgrade pip
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```
3. Copiar os arquivos modelo (sem sobrescrever se já existirem):
   - `.env.example` → `.env`
   - `config.example.yaml` → `config.yaml`

---

## Etapa 1 — Descoberta e Validação Real de Nicho (`yt-dlp`)

1. Pergunte ao usuário (em múltipla escolha + opção aberta) qual tema ou interesse ele quer transformar em canal.
2. Liste 5 a 8 canais concorrentes fortes naquele tema (no idioma escolhido pelo usuário).
3. Atualize `CHANNELS` em `src/viral_research.py` e execute:
   ```powershell
   .\.venv\Scripts\python.exe -u -m src.viral_research
   ```
4. Mostre os **maiores outliers reais** (vídeos que deram 2x a 15x acima da mediana do próprio canal), avalie o potencial do nicho e proponha **3 posicionamentos/formatos** em múltipla escolha.

---

## Etapa 2 — Formato, Idioma(s), Voz e Estética Visual

Pergunte ao usuário (múltipla escolha):
- **Formato:** Documentário Longo (8–12 min) + Shorts derivados, ou somente Shorts (`9:16`)?
- **Idiomas:** 1 idioma (`pt-BR` ou `en-US`) ou Bilíngue (`pt-BR` + `en-US`, reaproveitando 100% das imagens IA no 2º idioma para economizar 50% de cota)?
- **Voz:** Masculina ou Feminina (ex.: `pt-BR-AntonioNeural`, `pt-BR-FranciscaNeural`, `en-US-ChristopherNeural`, `en-US-AvaNeural`).
- **Estética Visual (`style_bible`):** Cinema Realista IMAX, Ilustração Editorial 2D, Documentário Histórico, 3D Minimalista ou Personalizado.

Com as respostas, atualize automaticamente `config.yaml`, `templates/voice.md` e (se o nicho não for espaço) ajuste os filtros de busca em `src/media_fetcher.py`.

---

## Etapa 3 — Configuração Guiada das APIs 100% Grátis (R$ 0)

Peça **uma chave por vez**, explicando exatamente onde clicar e qual variável colar no `.env`:

1. **Google Gemini API (`GEMINI_API_KEY`):** https://aistudio.google.com/apikey
2. **Cloudflare Workers AI (`CF_ACCOUNT_ID` + `CF_API_TOKEN`):** https://dash.cloudflare.com → *AI → Workers AI → Create Token (Read/Edit)* — 10.000 neurons grátis/dia (~150 imagens FLUX/dia!).
3. **Groq Free (`GROQ_API_KEY`):** https://console.groq.com/keys *(Editor-Chefe de Retenção)*.
4. **OpenRouter Free (`OPENROUTER_API_KEY`):** https://openrouter.ai/keys *(o código bloqueia qualquer modelo que não termine em `:free` — custo estritamente `$0.00`!)*.
5. **Pixabay Free (`PIXABAY_API_KEY`):** https://pixabay.com/api/docs/ *(B-Roll HD grátis)*.
6. **Freesound CC0 (`FREESOUND_API_KEY`, opcional):** https://freesound.org/apiv2/apply/ *(efeitos sonoros livres de direitos)*.

Rode um teste silencioso (sem nunca imprimir as chaves!) confirmando `HTTP 200` em cada serviço configurado.

---

## Etapa 4 — Branding, Música e Vinheta

1. Crie/ajuste o **Avatar (`800x800`)**, o **Banner (`2560x1440` respeitando a zona segura mobile `1546x423`)** e a **Marca d'água (`150x150`)** em `branding/`.
2. Oriente o usuário a baixar 6–9 trilhas da **YouTube Audio Library** no clima do canal para `assets/music/real/` (`1..3_mystery.mp3`, `1..3_tension.mp3`, `1..3_wonder.mp3`).
3. Gere a vinheta oficial de 3s com `src/intro_builder.py`.

---

## Etapa 5 — Planejamento Editorial Flexível (`1` a `infinitos` Episódios)

1. Pergunte quantos episódios o usuário quer planejar agora (ex.: `5`, `10`, `20`, `30` ou modo contínuo infinito).
2. Monte os episódios em `src/editorial_pack.py` usando os outliers reais da Etapa 1 e valide com `.\.venv\Scripts\python.exe -u -m src.editorial_pack` garantindo **ganchos >= 90/100** e **Título+Capa = 100/100**.

---

## Etapa 6 — Trailer Oficial + Episódio #01 de Validação

1. Gere o comando PowerShell para o usuário renderizar o **Trailer** (`src.trailer_builder`) e o **Episódio #01** (`run_pipeline.py --editorial-id 1`).
2. Inspecione visualmente a thumbnail e frames do vídeo, validando ritmo, pronúncia e estética antes de escalar.

---

## Etapa 7 — Publicação e Agendamento Automático (YouTube Data API v3)

1. Pergunte a grade fixa desejada (ex.: Seg/Qua/Sex às 18h + 1 Short/dia às 12h) e ajuste `src/batch_uploader.py`.
2. Guie o usuário no **Google Cloud Console dele** (`https://console.cloud.google.com`) para:
   - Ativar **YouTube Data API v3** e **YouTube Analytics API**.
   - Configurar os 3 escopos OAuth (`youtube.upload`, `youtube.readonly`, `yt-analytics.readonly`).
   - Baixar `credentials/client_secret_pt.json` (e `_en.json` se bilíngue).
3. Rode `python -u -m src.batch_uploader --dry-run`, depois teste **1 upload agendado real (`--limit 1`)** e confirme no YouTube Studio que apareceu como **Programado**.
4. Entregue o comando único noturno para rodar fora do agente: `.\rodar_lote_noite.ps1 1 2`.

---

## Etapa 8 — Relatório Automático Semanal (YouTube Analytics API)

1. Rode `python -u -m src.channel_analytics --days 28` para autorizar o token de leitura (`credentials/token_analytics_*.json`) e gerar `editorial/RELATORIO_ANALYTICS.md`.
2. Pergunte se o usuário deseja ativar um agendamento semanal automático (ex.: domingo às 22h) para receber o resumo executivo toda segunda-feira pela manhã.
