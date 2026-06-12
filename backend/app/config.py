from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=[".env", "../.env"],
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Environment ──────────────────────────────────────────────────────────
    environment: Literal["development", "production"] = "development"
    log_level: str = "INFO"

    # ── Auth ─────────────────────────────────────────────────────────────────
    api_key: str = Field(..., description="X-API-Key value for all protected endpoints")
    cors_origins: list[str] = Field(default=["http://localhost:3000"])

    # ── LLM ──────────────────────────────────────────────────────────────────
    openai_api_key: str = Field(..., description="OpenAI API key")
    openai_main_model: str = "gpt-4o"          # answers + complex reasoning
    openai_fast_model: str = "gpt-4o-mini"     # fast routing + summarization

    # ── Embeddings & Reranking ────────────────────────────────────────────────
    voyage_api_key: str = Field(..., description="Voyage AI API key")
    voyage_embed_model: str = "voyage-3"
    voyage_rerank_model: str = "rerank-2"
    voyage_embed_batch_size: int = 128

    # ── Vector Database ───────────────────────────────────────────────────────
    pinecone_api_key: str = Field(..., description="Pinecone API key")
    pinecone_index_name: str = "docmind"
    pinecone_environment: str = "us-east-1-aws"
    pinecone_top_k_retrieval: int = 20   # retrieve before reranking
    pinecone_top_k_final: int = 5        # chunks sent to LLM after reranking

    # ── Web Search ────────────────────────────────────────────────────────────
    tavily_api_key: str = Field(..., description="Tavily API key")
    tavily_max_results: int = 5

    # ── Observability ─────────────────────────────────────────────────────────
    langchain_api_key: str = Field(default="", description="LangSmith API key")
    langchain_project: str = "docmind-production"
    langchain_tracing_v2: bool = True

    # ── GCP ──────────────────────────────────────────────────────────────────
    gcp_project_id: str = Field(..., description="GCP project ID")
    gcp_bucket_name: str = Field(..., description="GCS bucket for document storage")
    gcp_location: str = "us-central1"
    cloud_tasks_queue: str = "docmind-ingestion"
    cloud_tasks_service_url: str = Field(
        default="http://localhost:8000",
        description="Base URL of this service, used as Cloud Tasks target",
    )

    # ── Redis (semantic cache) ────────────────────────────────────────────────
    redis_url: str = "redis://localhost:6379"
    semantic_cache_threshold: float = 0.92  # cosine similarity hit threshold
    semantic_cache_ttl_seconds: int = 86400  # 24 hours

    # ── Ingestion ─────────────────────────────────────────────────────────────
    max_file_size_mb: int = 50
    chunk_target_tokens: int = 400
    chunk_overlap_tokens: int = 50

    # ── Retrieval ─────────────────────────────────────────────────────────────
    rrf_k: int = 60                   # RRF constant
    rrf_dense_weight: float = 0.7
    rrf_sparse_weight: float = 0.3
    retrieval_score_threshold: float = 0.35  # below this → trigger web search

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v: str | list[str]) -> list[str]:
        if isinstance(v, list):
            return v
        import json
        v = v.strip()
        if v.startswith("["):
            try:
                return json.loads(v)
            except Exception:
                pass
        return [origin.strip() for origin in v.split(",") if origin.strip()]

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @property
    def max_file_size_bytes(self) -> int:
        return self.max_file_size_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
