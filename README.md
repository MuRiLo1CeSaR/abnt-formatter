# ABNT Formatter

Web app que formata documentos `.docx` segundo as normas ABNT (NBR 14724:2024, NBR 6023, NBR 10520, NBR 6027). O arquivo original é extraído **100% no navegador** (Mammoth.js) e nunca sai do cliente; a renderização final acontece no backend (FastAPI + python-docx).

## Estrutura

```
apps/web/    Frontend Next.js (App Router) + TypeScript + Tailwind — upload, revisão, download
apps/api/    Backend FastAPI + Pydantic + python-docx + linter ABNT (abnt.py, linter.py, main.py)
apps/worker/ Worker RQ (fila de formatação assíncrona)
docs/        schema.json (contrato JSON), architecture.md
infra/       docker-compose.yml (api + worker + redis + minio + web)
tests/       test_api.py (pytest) + amostra.docx (E2E)
```

## Rodar local (sem Docker)

```bash
# API (porta 8000)
cd apps/api
pip install -r requirements.txt
uvicorn main:app --host 127.0.0.1 --port 8000

# Web (porta 5000, proxy /api/* -> 8000)
cd apps/web
npm install
npm run build
npx next start -p 5000 -H 0.0.0.0
```

Abra `http://localhost:5000`, envie um .docx e baixe o resultado formatado.

## Rodar com Docker

```bash
cp .env.example .env   # preencha NVIDIA_API_KEY se usar LLM
cd infra && docker compose up --build
# web em http://localhost:5000
```

## Testes

```bash
python -m pytest tests/test_api.py -v   # 14 testes: regras ABNT, linter, endpoints
```

## Endpoints da API

| Endpoint | Descrição |
|---|---|
| `GET /health` | status |
| `POST /lint` | valida o JSON contra regras ABNT, retorna problemas |
| `POST /format` | recebe JSON, retorna `.docx` formatado (download) |

## Limites conhecidos

- Sumário automático não é gerado (placeholder)
- Sem Docker neste ambiente de desenvolvimento: fila RQ/MinIO só sobem via Compose
- Imagens do docx não são reinseridas ainda