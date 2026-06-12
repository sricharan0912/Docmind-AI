"""File-backed Firestore stub for local development (no GCP credentials needed).

Data is persisted to /tmp/docmind-local-store/db.json so documents survive
backend hot-reloads.
"""
from __future__ import annotations
import copy
import json
import threading
from pathlib import Path
from typing import Any, Optional

_DB_PATH = Path("/tmp/docmind-local-store/db.json")
_lock = threading.Lock()


def _load() -> dict:
    if _DB_PATH.exists():
        try:
            return json.loads(_DB_PATH.read_text())
        except Exception:
            pass
    return {}


def _save(data: dict) -> None:
    _DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    _DB_PATH.write_text(json.dumps(data, default=str))


class _LocalDoc:
    def __init__(self, data: Optional[dict] = None) -> None:
        self._data = copy.deepcopy(data) if data else None

    @property
    def exists(self) -> bool:
        return self._data is not None

    def to_dict(self) -> dict:
        return copy.deepcopy(self._data) if self._data else {}


class _LocalDocRef:
    def __init__(self, collection: str, doc_id: str) -> None:
        self._col = collection
        self._id = doc_id

    async def set(self, data: dict) -> None:
        with _lock:
            db = _load()
            db.setdefault(self._col, {})[self._id] = copy.deepcopy(data)
            _save(db)

    async def get(self) -> _LocalDoc:
        with _lock:
            db = _load()
            return _LocalDoc(db.get(self._col, {}).get(self._id))

    async def update(self, data: dict) -> None:
        with _lock:
            db = _load()
            existing = db.setdefault(self._col, {}).get(self._id)
            if existing is not None:
                existing.update(copy.deepcopy(data))
                _save(db)

    async def delete(self) -> None:
        with _lock:
            db = _load()
            db.get(self._col, {}).pop(self._id, None)
            _save(db)


class _LocalQuery:
    def __init__(self, collection: str, order_field: str, direction: str) -> None:
        self._col = collection
        self._order_field = order_field
        self._reverse = direction == "DESCENDING"

    def _sorted_items(self):
        with _lock:
            db = _load()
            items = list(db.get(self._col, {}).items())
        items.sort(key=lambda kv: kv[1].get(self._order_field, ""), reverse=self._reverse)
        return items

    async def __aiter__(self):
        for _, data in self._sorted_items():
            yield _LocalDoc(data)

    def stream(self):
        return self


class _LocalCollection:
    def __init__(self, name: str) -> None:
        self._name = name

    def document(self, doc_id: str) -> _LocalDocRef:
        return _LocalDocRef(self._name, doc_id)

    def order_by(self, field: str, direction: str = "ASCENDING") -> _LocalQuery:
        return _LocalQuery(self._name, field, direction)


class LocalFirestoreClient:
    """Minimal Firestore-compatible async client backed by a JSON file."""

    DESCENDING = "DESCENDING"
    ASCENDING = "ASCENDING"

    def collection(self, name: str) -> _LocalCollection:
        return _LocalCollection(name)
