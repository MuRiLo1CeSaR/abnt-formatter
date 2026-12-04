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
| `POST /format` | síncrono: recebe JSON, retorna `.docx` direto |
| `POST /format/async` | **assíncrono**: valida (linter), enfileira no Redis (RQ), retorna `job_id` |
| `GET /jobs/{job_id}` | polling: `queued`/`started`/`finished` (+`download_url`) /`failed` |
| `GET /download/{filename}` | baixa o .docx gerado (arquivos expiram em 15 min — TTL) |

## Fluxo assíncrono (padrão)

Frontend → `POST /format/async` → polling `GET /jobs/{id}` a cada 1s → `GET /download/...`
Worker RQ processa na fila `formatacao`; api e worker compartilham o volume `outputs`.

## Limites conhecidos

- MinIO/S3 com URLs pré-assinadas: serviço comentado no compose (registry deste ambiente bloqueia `minio/minio`); hoje o download usa volume local com TTL 15min
- Imagens do docx original ainda não são reinseridas no output; sumário automático é placeholder