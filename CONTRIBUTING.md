# Contributing to Open YouTube Factory

Thank you for your interest in contributing to **Open YouTube Factory**!

## Core Principles
1. **Keep the $0/month free-tier guarantee:** Never introduce mandatory paid APIs or bypass the `:free` OpenRouter safety guard.
2. **CPU-friendly first:** All rendering and motion features should run cleanly on standard CPUs without requiring a dedicated GPU.
3. **Zero secrets or personal data:** Never commit `.env`, `config.yaml`, OAuth JSON tokens, or personal paths.

## How to Submit a Pull Request
1. Fork the repository and create a branch (`git checkout -b feat/your-improvement`).
2. Test locally with `verificar_ambiente.py` and a dry run (`python -m src.batch_uploader --dry-run`).
3. Update both `README.md` (EN) and `README.pt-BR.md` (PT-BR) if adding user-facing features.
4. Open a Pull Request describing the change and how you tested it.
