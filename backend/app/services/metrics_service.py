"""
In-memory API usage metrics (per process).

For production, emit these to Cloud Monitoring via the GCP client library.
"""
import time
from dataclasses import dataclass, field
from threading import Lock


@dataclass
class _Metrics:
    total_requests: int = 0
    total_tokens_prompt: int = 0
    total_tokens_completion: int = 0
    cache_hits: int = 0
    total_latency_ms: float = 0.0
    _lock: Lock = field(default_factory=Lock, repr=False)

    def record(
        self,
        *,
        latency_ms: int,
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
        cache_hit: bool = False,
    ) -> None:
        with self._lock:
            self.total_requests += 1
            self.total_tokens_prompt += prompt_tokens
            self.total_tokens_completion += completion_tokens
            self.total_latency_ms += latency_ms
            if cache_hit:
                self.cache_hits += 1

    def snapshot(self) -> dict:
        with self._lock:
            n = self.total_requests or 1
            return {
                "total_requests": self.total_requests,
                "total_tokens_prompt": self.total_tokens_prompt,
                "total_tokens_completion": self.total_tokens_completion,
                "cache_hit_rate": round(self.cache_hits / n, 4),
                "avg_latency_ms": round(self.total_latency_ms / n, 1),
            }


_metrics = _Metrics()


def record_request(
    latency_ms: int,
    prompt_tokens: int = 0,
    completion_tokens: int = 0,
    cache_hit: bool = False,
) -> None:
    _metrics.record(
        latency_ms=latency_ms,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        cache_hit=cache_hit,
    )


def get_metrics() -> dict:
    return _metrics.snapshot()
