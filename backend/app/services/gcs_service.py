"""Google Cloud Storage operations for document storage.

In development, falls back to local /tmp/docmind-local-store when GCS
credentials are not configured.
"""
import logging
import os
from pathlib import Path

from tenacity import retry, stop_after_attempt, wait_exponential

from app.config import get_settings

logger = logging.getLogger(__name__)

_LOCAL_STORE = Path("/tmp/docmind-local-store")


def _is_local_dev() -> bool:
    creds = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "")
    return not creds or not Path(creds).exists()


def _get_bucket():
    from google.cloud import storage
    settings = get_settings()
    client = storage.Client(project=settings.gcp_project_id)
    return client.bucket(settings.gcp_bucket_name)


def upload_file(
    file_bytes: bytes,
    destination_blob: str,
    content_type: str = "application/octet-stream",
) -> str:
    if _is_local_dev():
        dest = _LOCAL_STORE / destination_blob
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(file_bytes)
        local_uri = f"local://{destination_blob}"
        logger.info("Saved locally (dev mode)", extra={"path": str(dest), "size_bytes": len(file_bytes)})
        return local_uri

    settings = get_settings()
    bucket = _get_bucket()
    blob = bucket.blob(destination_blob)
    blob.upload_from_string(file_bytes, content_type=content_type)
    gcs_uri = f"gs://{settings.gcp_bucket_name}/{destination_blob}"
    logger.info("Uploaded to GCS", extra={"gcs_path": gcs_uri, "size_bytes": len(file_bytes)})
    return gcs_uri


def download_file(gcs_path: str) -> bytes:
    if gcs_path.startswith("local://"):
        blob_name = gcs_path.removeprefix("local://")
        local_path = _LOCAL_STORE / blob_name
        data = local_path.read_bytes()
        logger.info("Read from local store", extra={"path": str(local_path)})
        return data

    settings = get_settings()
    prefix = f"gs://{settings.gcp_bucket_name}/"
    blob_name = gcs_path.removeprefix(prefix)
    bucket = _get_bucket()
    blob = bucket.blob(blob_name)
    data = blob.download_as_bytes()
    logger.info("Downloaded from GCS", extra={"gcs_path": gcs_path, "size_bytes": len(data)})
    return data


def delete_file(gcs_path: str) -> None:
    if gcs_path.startswith("local://"):
        blob_name = gcs_path.removeprefix("local://")
        local_path = _LOCAL_STORE / blob_name
        local_path.unlink(missing_ok=True)
        return

    settings = get_settings()
    prefix = f"gs://{settings.gcp_bucket_name}/"
    blob_name = gcs_path.removeprefix(prefix)
    bucket = _get_bucket()
    blob = bucket.blob(blob_name)
    try:
        blob.delete()
        logger.info("Deleted from GCS", extra={"gcs_path": gcs_path})
    except Exception as exc:
        logger.warning("GCS delete skipped (may not exist): %s", exc)


def make_blob_name(document_id: str, filename: str) -> str:
    suffix = Path(filename).suffix
    return f"raw/{document_id}{suffix}"
