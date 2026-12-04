# ABNT Formatter

Web app que formata documentos `.docx` segundo as normas ABNT (NBR 14724:2024, NBR 6023, NBR 10520, NBR 6027). O arquivo original é extraído **100% no navegador** (Mammoth.js) e nunca sai do cliente; a renderização final acontece no backend (FastAPI + python-docx).

## Estrutura

```
apps/web/    Frontend Next.js (App Router) + TypeScript + Tailwind — upload, revisão, download
apps/api/    Backend FastAPI + Pydantic + python-docx + linter ABNT + worker RQ (abnt.py, linter.py, main.py, jobs.py)
docs/        schema.json (contrato JSON), schema_revisado.json, architecture.md
infra/       docker-compose.yml (api + worker + redis + web)
tests/       test_api.py, test_abnt_extra.py + amostra.docx (fixtures E2E)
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
cp .env.example .env   # preencha NVIDIA_API_KEY se usar LLM, MINIO_* se usar S3
cd infra && docker compose up --build
# web em http://localhost:5001 (mapped 5001:3000 no compose)
```

## Testes

```bash
python -m pytest tests/ -q   # 28 testes: regras ABNT, linter, endpoints, fluxo async
```

## Endpoints da API

| Endpoint | Descrição |
|---|---|
| `GET /health` | status |
| `POST /lint` | valida o JSON contra regras ABNT, retorna problemas |
| `POST /format` | síncrono: recebe JSON, retorna `.docx` direto |
| `POST /format/async` | assíncrono: valida (linter), enfileira no Redis (RQ), retorna `job_id` |
| `GET /jobs/{job_id}` | polling: `queued`/`started`/`finished` (+`download_url`) /`failed` |
| `GET /api/download/{filename}` | baixa o .docx gerado (arquivos expiram em 15 min — TTL) |

## Fluxo assíncrono (padrão)

Frontend → `POST /format/async` → polling `GET /jobs/{id}` a cada 1s → `GET /api/download/...`

Worker RQ processa na fila `formatacao`; api e worker compartilham o volume `outputs`.

## Limites conhecidos

- **MinIO/S3**: serviço comentado no `docker-compose.yml` (registry bloqueia `minio/minio`). Hoje o download usa volume local com TTL 15min. Em produção, reative o MinIO para URLs pré-assinadas.
- **Imagens do docx original**: ainda não são reinseridas no output.
- **Sumário automático**: implementado como placeholder (lista headings com [página]).

## Regras ABNT aplicadas (NBR 14724:2024)

- Margens: 3 cm sup/esq, 2 cm inf/dir
- Fonte: Arial 12 pt, corpo
- Espaçamento: 1,5 linhas no corpo; simples em citações/referências/legendas
- Alinhamento: justificado no corpo; centralizado em títulos nível 1
- Recuo primeira linha: 1,25 cm
- Citações longas (>3 linhas): recuo 4 cm, espaçamento simples, fonte 10 pt
- Títulos: maiúsculas para nível 1, negrito, numeração NBR 6024 (1, 1.1, 1.1.1)
- Tabelas: cabeçalho + legenda
