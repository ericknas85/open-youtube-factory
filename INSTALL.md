# INSTALL.md — Guia Completo de Instalação Passo a Passo (100% Iniciantes)

> **REGRAS OBRIGATÓRIAS PARA O AGENTE DE IA (Antigravity / Claude Code / Cursor):**
> 1. **Leia este arquivo inteiro antes de rodar qualquer comando.**
> 2. **Assuma que o usuário é 100% leigo em programação.** Explique tudo em português simples, botão por botão, sem jargões técnicos sem explicação.
> 3. **Conduza UMA ETAPA POR VEZ**, sempre fazendo perguntas em formato de **múltipla escolha (A, B, C, D)** antes de avançar.
> 4. **REGRA ABSOLUTA DE CAMINHOS NO POWERSHELL:** Antes de mandar QUALQUER comando para o usuário colar no PowerShell, descubra o **caminho absoluto exato** da pasta do projeto no computador dele (ex.: `C:\Users\Maria\Desktop\open-youtube-factory`) e **SEMPRE** escreva o comando completo começando com `cd "<CAMINHO_EXATO>"; ...`. Nunca mande um comando relativo solto como `.\rodar_lote_noite.ps1` sem o `cd "<CAMINHO_EXATO>";` antes!
> 5. **Custo R$ 0 sempre:** jamais sugira planos pagos nem use modelos pagos no OpenRouter (o código bloqueia tudo que não termina em `:free`).
> 6. **Segurança:** nunca imprima ou ecoe chaves de API do `.env` na tela.

---

## Etapa 0 — Preparar o Computador (Leva ~5 minutos)

Explique ao usuário em linguagem simples o que você vai checar e rode as verificações de ambiente:

1. **Descobrir o caminho exato da pasta do projeto** no computador do usuário (guarde esse caminho completo como `<PASTA_DO_PROJETO>` para usar em TODOS os comandos daqui em diante!).
2. **Verificar Python 3.11+ e FFmpeg:**
   - Rode `python --version` e `ffmpeg -version`.
   - Se o **Python** não estiver instalado: oriente o usuário a instalar pela Microsoft Store ou pelo comando `winget install Python.Python.3.12` (explicando como abrir o PowerShell: *Menu Iniciar → digitar `PowerShell` → clicar em `Windows PowerShell`*).
   - Se o **FFmpeg** não estiver instalado: oriente a rodar `winget install Gyan.FFmpeg` e depois fechar e abrir um novo PowerShell.
3. **Baixar o projeto (se ainda não baixou) e instalar as bibliotecas:**
   - Se a pasta ainda não tiver os arquivos do projeto, rode `git clone https://github.com/ericknas85/open-youtube-factory.git` (ou oriente a baixar o ZIP clicando no botão verde **Code → Download ZIP** no GitHub e extrair numa pasta fácil, como `C:\MeuCanal\`).
   - Crie o ambiente virtual e instale tudo automaticamente:
     ```powershell
     cd "<PASTA_DO_PROJETO>"; python -m venv .venv; .\.venv\Scripts\python.exe -m pip install --upgrade pip; .\.venv\Scripts\python.exe -m pip install -r requirements.txt
     ```
4. **Criar os 2 arquivos de configuração iniciais** (sem sobrescrever se já existirem):
   - Copie `.env.example` para `.env`
   - Copie `config.example.yaml` para `config.yaml`

Só avance para a Etapa 1 quando `python`, `ffmpeg` e `.venv` estiverem 100% instalados!

---

## Etapa 1 — Escolher e Validar o Nicho com Dados Reais do YouTube

1. Pergunte ao usuário (em múltipla escolha + opção livre):
   - *"Sobre qual assunto você gostaria de criar o seu canal?"* (Ex.: Psicologia & Comportamento, História & Curiosidades, Finanças Pessoais, Saúde & Bem-Estar, Negócios & Produtividade, Cultura Pop, Outro).
2. Com base na resposta, identifique **5 a 8 canais concorrentes fortes** nesse assunto no YouTube (no idioma escolhido pelo usuário).
3. Preencha a lista `CHANNELS` em `src/viral_research.py` e rode a pesquisa real de outliers:
   ```powershell
   cd "<PASTA_DO_PROJETO>"; .\.venv\Scripts\python.exe -u -m src.viral_research
   ```
4. Apresente de forma simples e visual:
   - Quais temas realmente dão mais visualizações nesse nicho (os *outliers* de 2x a 10x acima da média)
   - Se o nicho é promissor ou muito saturado
   - **3 sugestões concretas de posicionamento + nomes de canal** em múltipla escolha para o usuário escolher!

---

## Etapa 2 — Formato, Idiomas, Voz e Estilo Visual

Pergunte ao usuário (uma pergunta de múltipla escolha por vez ou em bloco limpo):
1. **Formato e Quantidade (100% livre — NUNCA fixe em 20 episódios ou 2 Shorts!):** Pergunte ao usuário **quantos episódios longos** ele deseja planejar na temporada (ex.: 1, 5, 10, 12, 24 ou quantos quiser) e **quantos Shorts derivados por episódio** (`0`, `1`, `2`, `3` ou mais, gravando em `scriptwriter.shorts_count` no `config.yaml`).
2. **Idioma:** Só Português (`pt-BR`), só Inglês (`en-US`), ou Bilíngue (`pt-BR` + `en-US`, reaproveitando 100% das imagens entre os dois idiomas)?
3. **Voz do narrador:** Masculina ou Feminina? (Ex.: `pt-BR-AntonioNeural`, `pt-BR-FranciscaNeural`, `pt-BR-ThalitaNeural`, `en-US-ChristopherNeural`, `en-US-AvaNeural`).
4. **Estilo Visual das Imagens:**
   - **A)** Cinema Realista Fotográfico
   - **B)** Ilustração Editorial 2D Moderna
   - **C)** Estética Histórica / Pintura Cinematográfica
   - **D)** 3D Minimalista Limpo
   - **E)** Outro estilo personalizado

Com as respostas, **atualize automaticamente**:
- `config.yaml` (nome do canal, nicho, tagline, idiomas, voz, `video.style_bible`, `research.pixabay_category` e `youtube.category_id`).
- `templates/voice.md` (personalidade e tom do narrador para o nicho escolhido).

---

## Etapa 3 — Criar e Colar as Chaves Grátis no `.env` (Passo a Passo Botão por Botão)

Explique ao usuário: *"As chaves de API são como 'senhas grátis' para o programa conversar com as ferramentas de IA. Todas abaixo são 100% gratuitas e não exigem cartão de crédito."*

Explique como abrir o arquivo `.env` no **Bloco de Notas** (botão direito em `.env` → *Abrir com* → *Bloco de Notas*) e peça **UMA chave por vez** (ou em blocos curtos), dando o link exato e dizendo exatamente onde clicar:

1. **Google Gemini API (`GEMINI_API_KEY`) — Obrigatória (escreve os roteiros):**
   - Link: https://aistudio.google.com/apikey
   - Passo: Entrar com sua conta Google → clicar em **Create API Key** → copiar o código → colar depois do `=` em `GEMINI_API_KEY=` no `.env` → salvar (`Ctrl+S`).
2. **Cloudflare Workers AI (`CF_ACCOUNT_ID` e `CF_API_TOKEN`) — Recomendada (~150 imagens IA grátis por dia!):**
   - Link: https://dash.cloudflare.com
   - Passo: Criar conta grátis → menu esquerdo **AI → Workers AI** → copiar **Account ID** → clicar em **Manage API Tokens → Create Token → Workers AI (Read + Edit)** → copiar o token → colar no `.env`.
3. **Groq (`GROQ_API_KEY`) — Opcional, melhora muito o roteiro:**
   - Link: https://console.groq.com/keys → **Create API Key** → colar em `GROQ_API_KEY=`.
4. **OpenRouter (`OPENROUTER_API_KEY`) — Opcional, pesquisa factual grátis (`:free`):**
   - Link: https://openrouter.ai/keys → **Create Key** → colar em `OPENROUTER_API_KEY=` *(tranquilize o usuário: o código tem trava rígida que só usa modelos `:free`, custo R$ 0,00 garantido!)*.
5. **Pixabay (`PIXABAY_API_KEY`) — Opcional, vídeos HD reais grátis:**
   - Link: https://pixabay.com/api/docs/ → criar conta grátis → copiar a **API key** que aparece na página → colar em `PIXABAY_API_KEY=`.

Depois que o usuário salvar o `.env`, rode o verificador automático (sem nunca mostrar as chaves!):
```powershell
cd "<PASTA_DO_PROJETO>"; .\.venv\Scripts\python.exe -u verificar_ambiente.py
```
Só avance quando os itens obrigatórios estiverem `[OK]`!

---

## Etapa 4 — Identidade Visual, Marca Própria / Design System e Músicas Grátis

1. **Primeiro, pergunte ao usuário em múltipla escolha se ele já possui identidade visual:**
   - **A) Já tenho marca, logo, paleta de cores ou Design System de referência**
   - **B) Ainda não tenho marca — quero criar do zero junto com você**

2. **Se o usuário escolher A (Marca Própria / Design System):**
   - Oriente passo a passo a copiar todos os arquivos de referência (logo em PNG/SVG, manual de marca em PDF, códigos de cores HEX, fontes ou prints de referência) para a pasta:
     `"<PASTA_DO_PROJETO>\branding\referencias\"`
   - Assim que o usuário avisar que colocou os arquivos lá, **inspecione cada arquivo** e apresente um **Resumo do Design System** (cor de fundo, cor primária, cor de destaque HEX, estilo de tipografia, uso do logo e estética das imagens) para o usuário **validar e aprovar**.
   - **Após validado, siga rigorosamente esse Design System em TODO o projeto:**
     - Salve as diretrizes aprovadas em `branding\design_system.md`
     - Converta/ajuste o logo oficial para `branding\avatar_800x800.png` e `branding\watermark_150x150.png`
     - Crie o Banner (`2560x1440`, respeitando a zona segura mobile `1546x423`) seguindo exatamente a identidade aprovada e inspecione visualmente
     - Atualize `video.style_bible` no `config.yaml` refletindo a estética e paleta exatas da marca
     - Aplique a paleta HEX aprovada nas Thumbnails (`src/thumbnail.py`), Title Cards de Ato e Números Gigantes (`src/native_motion.py`) e na Vinheta (`src/intro_builder.py`)!

3. **Se o usuário escolher B (Criar do zero):**
   - Crie **Avatar (`800x800`)**, **Banner (`2560x1440` com texto centralizado na zona segura mobile `1546x423`)** e **Marca d'água (`150x150`)** na pasta `branding\` — e inspecione visualmente se não há texto cortado!

4. **Músicas Grátis & Vinheta:**
   - Explique como baixar **6 a 9 músicas grátis sem direitos autorais** no **YouTube Studio → Biblioteca de Áudio (Audio Library)** no clima do canal dele e salvar na pasta `"<PASTA_DO_PROJETO>\assets\music\real\"` com os nomes `1_mystery.mp3`, `2_mystery.mp3`, `1_tension.mp3`, `1_wonder.mp3`, etc.
   - Gere a vinheta de 3 segundos do canal automaticamente (`src/intro_builder.py`) seguindo o logo e cores validados.

---

## Etapa 5 — Planejar os Episódios (`1` até `infinitos` — Escolha do Usuário)

1. Pergunte em múltipla escolha quantos episódios o usuário quer planejar agora (ex.: `5`, `10`, `20`, `30` ou modo contínuo).
2. Usando os outliers reais encontrados na Etapa 1, atualize `src/editorial_pack.py` com os temas do nicho escolhido e rode:
   ```powershell
   cd "<PASTA_DO_PROJETO>"; .\.venv\Scripts\python.exe -u -m src.editorial_pack
   ```
3. Ajuste até **100% dos ganchos ficarem >= 90/100** e **100% das capas ficarem 100/100**.

---

## Etapa 6 — Gerar o Trailer + Episódio #01 de Teste

1. Entregue o comando PowerShell **com caminho completo** para gerar o Trailer e o Episódio #01:
   ```powershell
   cd "<PASTA_DO_PROJETO>"; .\.venv\Scripts\python.exe -u -m src.trailer_builder --langs pt-BR
   ```
   ```powershell
   cd "<PASTA_DO_PROJETO>"; .\.venv\Scripts\python.exe -u run_pipeline.py --editorial-id 1 --langs pt-BR
   ```
2. Peça para o usuário assistir e inspecione visualmente a capa gerada (`*_thumbnail.jpg`). Ajuste voz, ritmo ou estilo visual se precisar antes de produzir em lote!

---

## Etapa 7 — Publicação e Agendamento Automático no YouTube (Opcional, R$ 0)

1. Pergunte qual grade fixa o usuário quer (ex.: Seg/Qua/Sex às 18h + 1 Short/dia às 12h) e ajuste `src/batch_uploader.py`.
2. Guie o usuário passo a passo (com links diretos!) no **Google Cloud Console** (`https://console.cloud.google.com`) na conta Google **dele** para:
   - Criar 1 projeto grátis
   - Ativar **YouTube Data API v3** e **YouTube Analytics API**
   - Configurar Tela de Permissão OAuth com os 3 escopos (`youtube.upload`, `youtube.readonly`, `yt-analytics.readonly`)
   - **Dica essencial (evita token vencer em 7 dias):** na aba **Branding**, preencha um link de Página inicial/Privacidade + 1 domínio autorizado → Salvar → vá em **Público-alvo (Audience)** → clique em **"Publicar app" (Publish App)**. *(Os avisos da Central de Verificação podem ser ignorados para uso próprio; na 1ª autorização no navegador basta clicar em Avançado → Continuar.)*
   - Baixar o arquivo JSON de credenciais OAuth (tipo *App para computador*) e salvar como `credentials\client_secret_pt.json` (e `_en.json` se bilíngue).
3. Simule a grade (`--dry-run`) e teste **1 agendamento real (`--limit 1`)**:
   ```powershell
   cd "<PASTA_DO_PROJETO>"; .\.venv\Scripts\python.exe -u -m src.batch_uploader --langs pt-BR --dry-run
   ```
   ```powershell
   cd "<PASTA_DO_PROJETO>"; .\.venv\Scripts\python.exe -u -m src.batch_uploader --langs pt-BR --limit 1
   ```
4. Confirme no YouTube Studio que entrou como **Programado** e entregue o comando noturno único com caminho completo:
   ```powershell
   cd "<PASTA_DO_PROJETO>"; .\rodar_lote_noite.ps1 2 3
   ```

---

## Etapa 8 — Relatório Semanal Automático de Métricas

1. Rode a 1ª coleta para autorizar o token de leitura (`credentials\token_analytics_pt.json`):
   ```powershell
   cd "<PASTA_DO_PROJETO>"; .\.venv\Scripts\python.exe -u -m src.channel_analytics --langs pt-BR --days 28
   ```
2. Pergunte em múltipla escolha se o usuário quer ativar o relatório semanal automático (ex.: todo domingo às 22h) para acompanhar views, retenção %, horas assistidas e origens de tráfego toda segunda-feira!

## Checklist Obrigatório de Configuração White-Label (NUNCA pule nenhuma pergunta!)

Antes de gerar o 1º vídeo, o agente DEVE perguntar e gravar no `config.yaml`:
1. **Nicho, Público e Idioma(s):** qual o tema central, faixa etária/perfil do público e idiomas (`pt-BR`, `en-US`, etc.).
2. **Volume Livre:** quantos episódios longos na temporada (`1` a `N`) e quantos Shorts por vídeo longo (`0` a `N` → `scriptwriter.shorts_count`).
3. **Identidade Visual (Branding):** o usuário já tem logo/manual de marca? Gravar `primary_accent` e `secondary_accent` no `config.yaml`.
4. **Contrato Visual Rígido (OBRIGATÓRIO gravar no `config.yaml`!):**
   - `video.required_visual_rules`: o que **DEVE** aparecer nas cenas (ex.: *"Pessoas reais 50+ em ambientes iluminados, estilo acolhedor"*).
   - `video.forbidden_visuals`: lista de termos/elementos **PROIBIDOS** (ex.: `["space", "galaxy", "neon", "cyberpunk", "cartoon"]`).
5. **Movimento Ambiente (`video.ambient_motion_style`):** escolha com o usuário qual movimento dá dinamismo ao nicho:
   - `editorial_grid` — Grade arquitetônica + cruzamentos (Negócios, Economia, Tech, Geopolítica)
   - `floating_bokeh` — Partículas suaves de luz quente (50+, Bem-estar, Psicologia, Lifestyle, Culinária)
   - `light_sweep` — Feixe de luz sutil (Educação, Luxo, Minimalismo)
   - `stars` — Estrelas/poeira cósmica (Espaço, Astronomia, Ficção Científica)
   - `none` — Sem overlay ambiente
6. **Limpeza de Cache ao mudar regras:** sempre que alterar `required_visual_rules` ou `forbidden_visuals`, apagar `assets/episode_cache/` para não reaproveitar imagens antigas!
