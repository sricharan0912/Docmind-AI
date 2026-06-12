"""Firestore async client factory with local-dev stub."""
import os
from functools import lru_cache
from pathlib import Path


def _is_local_dev() -> bool:
    creds = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "")
    return not creds or not Path(creds).exists()


@lru_cache(maxsize=1)
def get_firestore_client():
    if _is_local_dev():
        from app.db.local_store import LocalFirestoreClient
        return LocalFirestoreClient()

    from google.cloud import firestore
    from app.config import get_settings
    settings = get_settings()
    return firestore.AsyncClient(project=settings.gcp_project_id)
