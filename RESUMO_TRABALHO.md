# Resumo — ABNT Formatter (Hermes Session)

## Projeto
- Caminho: /home/ubuntu/abnt-formatter/
- Objetivo: Web app que formata documentos .docx segundo normas ABNT (NBR 14724:2024, NBR 6023, NBR 10520, NBR 6027)
- Arquitetura: extração 100% client-side (Mammoth.js) + backend FastAPI + fila assíncrona RQ/Redis + frontend Next.js 15 + TypeScript + Tailwind

## Servidores no ar (este ambiente)
| Serviço | Porta local | Acesso externo |
|---------|-------------|----------------|
| Web (Next.js) | 127.0.0.1:5000 | http://44.220.153.21:5000 |
| API (FastAPI) | 127.0.0.1:8000 | — |
| Redis | 127.0.0.1:6379 | — |

## Endpoints da API (porta 8000)
- GET /health — status
- POST /lint — valida JSON contra regras ABNT
- POST /format — síncrono: recebe JSON, retorna .docx direto
- POST /format/async — assíncrono: valida (linter), enfileira no Redis/RQ, retorna job_id
- GET /jobs/{job_id} — polling: queued/started/finished (+download_url)/failed
- GET /api/download/{filename} — baixa o .docx gerado (arquivos expiram em 15 min)

## Como rodar localmente (sem Docker)
```bash
# API
cd /home/ubuntu/abnt-formatter/apps/api
pip install -r requirements.txt
uvicorn main:app --host 127.0.0.1 --port 8000

# Web (outro terminal)
cd /home/ubuntu/abnt-formatter/apps/web
npm install
npm run build
npx next start -p 5000 -H 0.0.0.0
# Acesse: http://localhost:5000
```

## Como rodar com Docker
```bash
cd /home/ubuntu/abnt-formatter/infra
cp ../.env.example .env   # edite se quiser MinIO real
sudo docker compose up --build
# Web em http://localhost:5001, API em http://localhost:8000
```

## Testes
```bash
cd /home/ubuntu/abnt-formatter
python -m pytest tests/ -q   # 28 passed
```

## Arquivos principais
- docs/schema.json — contrato JSON original
- docs/schema_revisado.json — contrato revisado (metadados completos ABNT)
- docs/architecture.md — diagrama de pipeline e regras ABNT
- apps/api/abnt.py — motor de formatação ABNT (margens, fontes, citações, imagens, sumário)
- apps/api/jobs.py — fila RQ: enfileirar, status, presigned URL, upload MinIO/S3
- apps/api/linter.py — validador ABNT do JSON antes de renderizar
- apps/api/main.py — endpoints FastAPI
- apps/web/app/page.tsx — tela principal: upload → extração → revisão → formatar → download
- apps/web/lib/extract.ts — extração 100% client-side com Mammoth.js
- apps/web/styles/design-tokens.css — design system autoral (sem defaults Tailwind, sem Lucide/Feather)
- apps/web/app/design-system/page.tsx — rota /design-system (showcase)
- tests/test_api.py — 16 testes (regras ABNT, linter, endpoints)
- tests/test_abnt_extra.py — 12 testes extras (h2/h3, recuo 1.25cm, citações, pagebreak, doc vazio, runs, fluxo async com fakeredis)

## Regras ABNT aplicadas (NBR 14724:2024)
- Margens: 3 cm sup/esq, 2 cm inf/dir
- Fonte: Arial 12 pt, corpo
- Espaçamento: 1,5 linhas no corpo; simples em citações/referências/legendas
- Alinhamento: justificado no corpo; centralizado em títulos nível 1
- Recuo primeira linha: 1,25 cm
- Citações longas (>3 linhas): recuo 4 cm, espaçamento simples, fonte 10 pt
- Títulos: maiúsculas para nível 1, negrito, numeração NBR 6024 (1, 1.1, 1.1.1)
- Tabelas: cabeçalho + legenda

## Pendentes conhecidos
1. MinIO/S3 com URLs pré-assinadas: código pronto (generate_presigned_url com boto3 + fallback local), serviço MinIO não pôde ser baixado neste ambiente (registry bloqueia minio/minio)
2. Reinserção de imagens: implementada (frontend extrai IMG como base64, backend reinsere com add_picture)
3. Sumário automático: implementado como placeholder (lista headings com [página])

## Git
Últimos commits: bfba744, c736570, e7cfcf6, 18f56d3, a911ac9
