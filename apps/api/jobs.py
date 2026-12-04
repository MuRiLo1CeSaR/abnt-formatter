"""Fila assíncrona RQ: enfileira formatação no Redis, worker processa, API consulta status."""
import os
import time
import uuid

from redis import Redis
from rq import Queue
from rq.job import Job

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "outputs")
TTL_SECONDS = 15 * 60  # 15 min, como planejado

os.makedirs(OUTPUT_DIR, exist_ok=True)


def get_queue() -> Queue:
    return Queue("formatacao", connection=Redis.from_url(REDIS_URL))


def enqueue_format(data: dict) -> str:
    job = get_queue().enqueue("jobs.process_format_job", data)
    return job.id


def get_job(job_id: str):
    try:
        return Job.fetch(job_id, connection=Redis.from_url(REDIS_URL))
    except Exception:
        return None


def cleanup_old_outputs():
    now = time.time()
    for f in os.listdir(OUTPUT_DIR):
        p = os.path.join(OUTPUT_DIR, f)
        try:
            if now - os.path.getmtime(p) > TTL_SECONDS:
                os.remove(p)
        except OSError:
            pass


def process_format_job(data: dict) -> str:
    """Executada pelo worker RQ. Gera o .docx ABNT e salva em outputs/. Retorna o nome do arquivo."""
    from abnt import build_document

    cleanup_old_outputs()
    doc = build_document(data)
    filename = f"abnt_{uuid.uuid4().hex[:8]}.docx"
    doc.save(os.path.join(OUTPUT_DIR, filename))
    return filename