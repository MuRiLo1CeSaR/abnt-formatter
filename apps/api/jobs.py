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


def generate_presigned_url(filename: str, ttl_seconds: int = TTL_SECONDS) -> str:
    """Gera URL pré-assinada para download do arquivo.
    
    Se MINIO_ENDPOINT estiver configurado, usa S3-compatible (MinIO/S3).
    Caso contrário, retorna URL local da API (desenvolvimento / sem MinIO).
    """
    endpoint = os.getenv("MINIO_ENDPOINT")
    access_key = os.getenv("MINIO_ACCESS_KEY")
    secret_key = os.getenv("MINIO_SECRET_KEY")
    bucket = os.getenv("MINIO_BUCKET", "abnt-documents")
    api_base = os.getenv("API_BASE_URL", "").rstrip("/")
    if not (endpoint and access_key and secret_key):
        # Sem MinIO: URL via proxy da API (funciona com o proxy Next.js /api/*)
        return f"{api_base}/download/{filename}" if api_base else f"/api/download/{filename}"
    try:
        import boto3
        from botocore.config import Config
        s3 = boto3.client(
            "s3",
            endpoint_url=endpoint,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            config=Config(signature_version="s3v4"),
            region_name=os.getenv("MINIO_REGION", "us-east-1"),
        )
        url = s3.generate_presigned_url(
            "get_object",
            Params={"Bucket": bucket, "Key": filename},
            ExpiresIn=ttl_seconds,
        )
        return url
    except Exception:
        return f"/download/{filename}"


def process_format_job(data: dict) -> str:
    """Executada pelo worker RQ. Gera o .docx ABNT e salva em outputs/. Retorna o nome do arquivo."""
    from abnt import build_document

    cleanup_old_outputs()
    doc = build_document(data)
    filename = f"abnt_{uuid.uuid4().hex[:8]}.docx"
    local_path = os.path.join(OUTPUT_DIR, filename)
    doc.save(local_path)

    # Se MinIO estiver configurado, faz upload para o bucket (produção)
    endpoint = os.getenv("MINIO_ENDPOINT")
    access_key = os.getenv("MINIO_ACCESS_KEY")
    secret_key = os.getenv("MINIO_SECRET_KEY")
    bucket = os.getenv("MINIO_BUCKET", "abnt-documents")
    if endpoint and access_key and secret_key:
        try:
            import boto3
            from botocore.config import Config
            s3 = boto3.client(
                "s3",
                endpoint_url=endpoint,
                aws_access_key_id=access_key,
                aws_secret_access_key=secret_key,
                config=Config(signature_version="s3v4"),
                region_name=os.getenv("MINIO_REGION", "us-east-1"),
            )
            try:
                s3.head_bucket(Bucket=bucket)
            except Exception:
                s3.create_bucket(Bucket=bucket)
            s3.upload_file(local_path, bucket, filename)
        except Exception:
            pass  # segue com arquivo local

    return filename