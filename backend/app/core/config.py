# =============================================================================
# RAG Assistant Configuration
# =============================================================================

from typing import Optional, List
from pydantic import Field, validator
from pydantic_settings import BaseSettings
import os


class Settings(BaseSettings):
    """Application settings with environment variable support."""
    
    # =============================================================================
    # Application Configuration
    # =============================================================================
    app_name: str = Field(default="RAG Assistant", env="APP_NAME")
    app_version: str = Field(default="1.0.0", env="APP_VERSION")
    debug: bool = Field(default=False, env="DEBUG")
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    
    # =============================================================================
    # Server Configuration
    # =============================================================================
    backend_host: str = Field(default="0.0.0.0", env="BACKEND_HOST")
    backend_port: int = Field(default=8000, env="BACKEND_PORT")
    
    # =============================================================================
    # LLM Configuration
    # =============================================================================
    openai_api_key: Optional[str] = Field(default=None, env="OPENAI_API_KEY")
    openai_model: str = Field(default="gpt-4-turbo-preview", env="OPENAI_MODEL")
    anthropic_api_key: Optional[str] = Field(default=None, env="ANTHROPIC_API_KEY")
    anthropic_model: str = Field(default="claude-3-sonnet-20240229", env="ANTHROPIC_MODEL")
    
    # =============================================================================
    # Vector Store Configuration
    # =============================================================================
    vector_store_type: str = Field(default="faiss", env="VECTOR_STORE_TYPE")
    faiss_index_path: str = Field(default="./data/faiss_index", env="FAISS_INDEX_PATH")
    pinecone_api_key: Optional[str] = Field(default=None, env="PINECONE_API_KEY")
    pinecone_environment: Optional[str] = Field(default=None, env="PINECONE_ENVIRONMENT")
    pinecone_index_name: str = Field(default="rag-assistant-index", env="PINECONE_INDEX_NAME")
    
    # =============================================================================
    # Database Configuration
    # =============================================================================
    database_url: str = Field(default="postgresql://rag_user:rag_password@localhost:5432/rag_database", env="DATABASE_URL")
    redis_url: str = Field(default="redis://localhost:6379/0", env="REDIS_URL")
    
    # =============================================================================
    # Security Configuration
    # =============================================================================
    secret_key: str = Field(default="your_super_secret_key_here_make_it_long_and_random", env="SECRET_KEY")
    jwt_algorithm: str = Field(default="HS256", env="JWT_ALGORITHM")
    jwt_expiration_hours: int = Field(default=24, env="JWT_EXPIRATION_HOURS")
    access_token_expire_minutes: int = Field(default=30, env="ACCESS_TOKEN_EXPIRE_MINUTES")
    
    # =============================================================================
    # Kafka Configuration
    # =============================================================================
    kafka_bootstrap_servers: str = Field(default="localhost:9092", env="KAFKA_BOOTSTRAP_SERVERS")
    kafka_topic_document_updates: str = Field(default="document-updates", env="KAFKA_TOPIC_DOCUMENT_UPDATES")
    kafka_topic_query_logs: str = Field(default="query-logs", env="KAFKA_TOPIC_QUERY_LOGS")
    kafka_group_id: str = Field(default="rag-assistant-group", env="KAFKA_GROUP_ID")
    
    # =============================================================================
    # Document Processing
    # =============================================================================
    max_file_size_mb: int = Field(default=50, env="MAX_FILE_SIZE_MB")
    supported_file_types: List[str] = Field(default=["pdf", "txt", "csv", "docx", "md"], env="SUPPORTED_FILE_TYPES")
    chunk_size: int = Field(default=1000, env="CHUNK_SIZE")
    chunk_overlap: int = Field(default=200, env="CHUNK_OVERLAP")
    
    # =============================================================================
    # RAG Pipeline Configuration
    # =============================================================================
    top_k_retrieval: int = Field(default=5, env="TOP_K_RETRIEVAL")
    similarity_threshold: float = Field(default=0.7, env="SIMILARITY_THRESHOLD")
    cache_ttl_seconds: int = Field(default=3600, env="CACHE_TTL_SECONDS")
    max_tokens_response: int = Field(default=2000, env="MAX_TOKENS_RESPONSE")
    
    # =============================================================================
    # Monitoring & Analytics
    # =============================================================================
    enable_metrics: bool = Field(default=True, env="ENABLE_METRICS")
    enable_logging: bool = Field(default=True, env="ENABLE_LOGGING")
    log_retention_days: int = Field(default=30, env="LOG_RETENTION_DAYS")
    metrics_export_port: int = Field(default=9090, env="METRICS_EXPORT_PORT")
    
    # =============================================================================
    # OCR Configuration (Multi-modal Support)
    # =============================================================================
    enable_ocr: bool = Field(default=True, env="ENABLE_OCR")
    ocr_language: str = Field(default="eng", env="OCR_LANGUAGE")
    tesseract_config: str = Field(default="--oem 3 --psm 6", env="TESSERACT_CONFIG")
    
    # =============================================================================
    # External Services
    # =============================================================================
    crawler_user_agent: str = Field(default="Mozilla/5.0 (compatible; RAG-Assistant/1.0)", env="CRAWLER_USER_AGENT")
    crawler_max_pages: int = Field(default=100, env="CRAWLER_MAX_PAGES")
    crawler_delay_seconds: int = Field(default=1, env="CRAWLER_DELAY_SECONDS")
    sql_chunk_size: int = Field(default=1000, env="SQL_CHUNK_SIZE")
    sql_max_rows: int = Field(default=10000, env="SQL_MAX_ROWS")
    
    # =============================================================================
    # Computed Properties
    # =============================================================================
    @property
    def max_file_size_bytes(self) -> int:
        """Convert MB to bytes."""
        return self.max_file_size_mb * 1024 * 1024
    
    @property
    def is_production(self) -> bool:
        """Check if running in production mode."""
        return not self.debug
    
    @property
    def has_openai(self) -> bool:
        """Check if OpenAI is configured."""
        return bool(self.openai_api_key)
    
    @property
    def has_anthropic(self) -> bool:
        """Check if Anthropic is configured."""
        return bool(self.anthropic_api_key)
    
    @property
    def has_pinecone(self) -> bool:
        """Check if Pinecone is configured."""
        return bool(self.pinecone_api_key and self.pinecone_environment)
    
    # =============================================================================
    # Validators
    # =============================================================================
    @validator('supported_file_types', pre=True)
    def parse_supported_file_types(cls, v):
        """Parse supported file types from string or list."""
        if isinstance(v, str):
            return [x.strip().lower() for x in v.split(',')]
        return v
    
    @validator('secret_key')
    def validate_secret_key(cls, v):
        """Ensure secret key is secure."""
        if len(v) < 32:
            raise ValueError("Secret key must be at least 32 characters long")
        return v
    
    @validator('similarity_threshold')
    def validate_similarity_threshold(cls, v):
        """Ensure similarity threshold is between 0 and 1."""
        if not 0 <= v <= 1:
            raise ValueError("Similarity threshold must be between 0 and 1")
        return v
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Global settings instance
settings = Settings()


def get_settings() -> Settings:
    """Get application settings."""
    return settings
