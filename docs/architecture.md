# Arquitetura — ABNT Formatter

## Visão geral do pipeline

```
[Navegador]                    [API (FastAPI)]              [Worker (RQ)]            [MinIO]
   .docx ──► Mammoth.js ──► JSON ──► POST /format ──► enfileira job ──► gera .docx ABNT ──► URL pré-assinada (TTL 15min)
   (arquivo nunca sai do navegador)      │                    │
                                          └─► GET /jobs/{id} ◄──┘ status/resultado
```

## Componentes

| Componente | Função |
|---|---|
| `apps/web` (Next.js) | Upload do .docx, extração client-side via Mammoth.js para JSON, tela de revisão, preview, download |
| `apps/api` (FastAPI) | Recebe JSON, valida com Pydantic contra `docs/schema.json`, enfileira job no Redis, serve status e URL de download |
| `apps/worker` (RQ) | Consome jobs, aplica regras ABNT com python-docx, salva no MinIO, gera URL pré-assinada com TTL 15 min |
| `infra/docker-compose.yml` | Sobe api + worker + Redis + MinIO localmente |

## Regras ABNT (NBR 14724:2024 e correlatas) — resumo operacional

- **Margens:** superior 3cm, esquerda 3cm, inferior 2cm, direita 2cm
- **Fonte:** Arial ou Times New Roman, corpo 12pt
- **Espaçamento:** 1,5 entre linhas no corpo; simples em citações longas, notas, legendas, referências
- **Alinhamento:** justificado no corpo; centralizado em folha de rosto, dedicatória, epígrafe, títulos sem numeração
- **Títulos:** numerados conforme NBR 6024; fonte 12pt, negrito, maiúsculas para seções primárias
- **Paginação:** canto superior direito, a partir da folha de rosto (opcionalmente sem exibir nas preliminares)
- **Citações longas (>3 linhas):** recuo de 4cm, espaçamento simples, fonte 10pt
- **Tabelas/ilustrações:** numeradas, com fonte e nota quando aplicável (NBR 6023/10520)

## Quality gates

- Arquivo original nunca sai do navegador (extração 100% client-side)
- `.env` sempre em `.gitignore`; nenhum segredo commitado
- Toda fase termina com commit + relatório objetivo

## Limitações conhecidas

- Sumário automático do Word não é gerado automaticamente (placeholder)
- Imagens são reinseridas como estão; não há ajuste automático de resolução