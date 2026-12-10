"""
Verificador Automático de Ambiente e Chaves (1 clique para iniciantes):
Testa Python, FFmpeg, pacotes instalados, config.yaml, .env e conectividade real das APIs grátis
sem nunca exibir nenhuma senha ou chave na tela.
"""

import shutil
import subprocess
import sys
from pathlib import Path
import requests

from src.config import BASE_DIR, get_env, load_config


def main():
    print("\n============================================================")
    print(" VERIFICAÇÃO COMPLETA DO AMBIENTE — OPEN YOUTUBE FACTORY")
    print(f" Pasta do projeto: {BASE_DIR}")
    print("============================================================\n")

    ok_all = True

    # 1. Python & FFmpeg
    print(f"[OK]  Python: {sys.version.split()[0]}")
    if shutil.which("ffmpeg"):
        print("[OK]  FFmpeg: encontrado no PATH")
    else:
        print("[ERRO] FFmpeg NÃO encontrado! Instale rodando: winget install Gyan.FFmpeg")
        ok_all = False

    # 2. Arquivos de configuração
    cfg_file = BASE_DIR / "config.yaml"
    env_file = BASE_DIR / ".env"
    print(f"[{'OK' if cfg_file.exists() else 'AVISO'}] config.yaml: {'encontrado' if cfg_file.exists() else 'não encontrado (usando config.example.yaml)'}")
    if env_file.exists():
        print("[OK]  .env: encontrado")
    else:
        print("[ERRO] .env NÃO encontrado! Copie .env.example para .env e cole suas chaves grátis.")
        ok_all = False

    # 3. Bibliotecas críticas
    for mod in ["google.genai", "edge_tts", "pedalboard", "PIL", "numpy", "yt_dlp", "yaml"]:
        try:
            __import__(mod)
            print(f"[OK]  Biblioteca '{mod}' instalada")
        except Exception:
            print(f"[ERRO] Biblioteca '{mod}' faltando! Rode: pip install -r requirements.txt")
            ok_all = False

    # 4. Teste silencioso das chaves grátis (sem exibir segredos)
    print("\n--- Testando APIs Grátis ---")
    gk = get_env("GEMINI_API_KEY")
    if gk:
        try:
            r = requests.post(
                "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash:generateContent",
                params={"key": gk},
                json={"contents": [{"parts": [{"text": "OK"}]}]},
                timeout=15,
            )
            print(f"[{'OK' if r.status_code == 200 else 'ERRO'}] Gemini API (HTTP {r.status_code})")
        except Exception as e:
            print(f"[ERRO] Gemini API: {e}")
    else:
        print("[FALTA] GEMINI_API_KEY não preenchida no .env")
        ok_all = False

    cf_id, cf_tok = get_env("CF_ACCOUNT_ID"), get_env("CF_API_TOKEN")
    if cf_id and cf_tok:
        print("[OK]  Cloudflare Workers AI (CF_ACCOUNT_ID + CF_API_TOKEN preenchidos)")
    else:
        print("[AVISO] Cloudflare Workers AI não configurado (imagens IA grátis ficam desativadas)")

    groq_k = get_env("GROQ_API_KEY")
    if groq_k:
        try:
            r = requests.get("https://api.groq.com/openai/v1/models", headers={"Authorization": f"Bearer {groq_k}"}, timeout=12)
            print(f"[{'OK' if r.status_code == 200 else 'ERRO'}] Groq Free API (HTTP {r.status_code})")
        except Exception as e:
            print(f"[ERRO] Groq API: {e}")
    else:
        print("[AVISO] GROQ_API_KEY não preenchida (opcional, melhora a retenção dos roteiros)")

    or_k = get_env("OPENROUTER_API_KEY")
    print(f"[{'OK' if or_k else 'AVISO'}] OpenRouter :free ({'configurada — trava $0 ativa' if or_k else 'opcional'})")

    pix_k = get_env("PIXABAY_API_KEY")
    print(f"[{'OK' if pix_k else 'AVISO'}] Pixabay B-Roll ({'configurada' if pix_k else 'opcional'})")

    # 5. Músicas
    music_dir = BASE_DIR / "assets" / "music" / "real"
    tracks = list(music_dir.glob("*.mp3")) if music_dir.exists() else []
    print(f"[{'OK' if tracks else 'AVISO'}] Trilhas sonoras em assets/music/real/: {len(tracks)} arquivo(s) MP3")

    print("\n============================================================")
    if ok_all:
        print(" TUDO PRONTO! Ambiente validado com sucesso.")
    else:
        print(" ATENÇÃO: Corrija os itens marcados com [ERRO] ou [FALTA] acima.")
    print("============================================================\n")


if __name__ == "__main__":
    main()
