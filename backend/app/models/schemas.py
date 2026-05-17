# =============================================================================
# Pydantic Schemas for RAG Assistant API
# =============================================================================

from datetime import datetime
from typing import Optional, List, Dict, Any, Union
from pydantic import BaseModel, Field, validator, HttpUrl
from enum import Enum


# =============================================================================
# Enums
# =============================================================================

class DocumentStatus(str, Enum):
    """Document processing status."""
    PROCESSING = "processing"
    PROCESSED = "processed"
    FAILED = "failed"


class SourceType(str, Enum):
    """Document source types."""
    PDF = "pdf"
    WEBSITE = "website"
    SQL = "sql"
    CSV = "csv"
    TXT = "txt"
    DOCX = "docx"
    MD = "md"


class QueryStatus(str, Enum):
    """Query processing status."""
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class VectorStoreType(str, Enum):
    """Vector store types."""
    FAISS = "faiss"
    PINECONE = "pinecone"


# =============================================================================
# Authentication Schemas
# =============================================================================

class UserCreate(BaseModel):
    """Schema for user creation."""
    username: str = Field(..., min_length=3, max_length=50, description="Unique username")
    email: str = Field(..., description="Valid email address")
    password: str = Field(..., min_length=8, description="Secure password")
    full_name: Optional[str] = Field(None, max_length=100, description="User's full name")
    
    @validator('username')
    def validate_username(cls, v):
        """Validate username format."""
        if not v.isalnum():
            raise ValueError('Username must contain only alphanumeric characters')
        return v.lower()
    
    @validator('email')
    def validate_email(cls, v):
        """Validate email format."""
        if '@' not in v or '.' not in v:
            raise ValueError('Invalid email format')
        return v.lower()


class UserLogin(BaseModel):
    """Schema for user login."""
    username: str = Field(..., description="Username or email")
    password: str = Field(..., description="User password")


class UserResponse(BaseModel):
    """Schema for user response."""
    id: int
    username: str
    email: str
    full_name: Optional[str]
    is_active: bool
    is_superuser: bool
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class Token(BaseModel):
    """Schema for authentication token."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse


class TokenData(BaseModel):
    """Schema for token data."""
    username: Optional[str] = None
    user_id: Optional[int] = None


# =============================================================================
# Document Schemas
# =============================================================================

class DocumentUpload(BaseModel):
    """Schema for document upload."""
    title: str = Field(..., min_length=1, max_length=255, description="Document title")
    source_type: SourceType = Field(..., description="Type of document source")
    source_url: Optional[HttpUrl] = Field(None, description="Source URL for websites")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")


class DocumentResponse(BaseModel):
    """Schema for document response."""
    id: int
    title: str
    filename: str
    file_type: str
    file_size: int
    source_type: SourceType
    source_url: Optional[str]
    status: DocumentStatus
    owner_id: int
    processing_started: Optional[datetime]
    processing_completed: Optional[datetime]
    error_message: Optional[str]
    metadata: Optional[Dict[str, Any]]
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class DocumentChunkResponse(BaseModel):
    """Schema for document chunk response."""
    id: int
    chunk_index: int
    content: str
    content_length: int
    start_char: Optional[int]
    end_char: Optional[int]
    metadata: Optional[Dict[str, Any]]
    created_at: datetime
    
    class Config:
        from_attributes = True


class DocumentWithChunks(BaseModel):
    """Schema for document with chunks."""
    document: DocumentResponse
    chunks: List[DocumentChunkResponse]
    total_chunks: int


# =============================================================================
# Query Schemas
# =============================================================================

class QueryRequest(BaseModel):
    """Schema for query request."""
    query_text: str = Field(..., min_length=1, max_length=5000, description="User query")
    top_k: Optional[int] = Field(5, ge=1, le=20, description="Number of chunks to retrieve")
    similarity_threshold: Optional[float] = Field(0.7, ge=0.0, le=1.0, description="Similarity threshold")
    use_cache: Optional[bool] = Field(True, description="Whether to use cached responses")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional query metadata")


class QueryResponse(BaseModel):
    """Schema for query response."""
    id: int
    query_text: str
    response_text: Optional[str]
    response_tokens: Optional[int]
    response_time_ms: Optional[int]
    model_used: Optional[str]
    status: QueryStatus
    error_message: Optional[str]
    metadata: Optional[Dict[str, Any]]
    created_at: datetime
    
    class Config:
        from_attributes = True


class RetrievedChunkResponse(BaseModel):
    """Schema for retrieved chunk response."""
    chunk: DocumentChunkResponse
    similarity_score: float
    rank_position: int
    document_title: str
    document_source_type: SourceType


class QueryWithRetrievedChunks(BaseModel):
    """Schema for query with retrieved chunks."""
    query: QueryResponse
    retrieved_chunks: List[RetrievedChunkResponse]
    total_chunks: int


# =============================================================================
# RAG Pipeline Schemas
# =============================================================================

class RAGRequest(BaseModel):
    """Schema for RAG pipeline request."""
    query: QueryRequest
    user_id: int
    session_id: Optional[str] = Field(None, description="User session ID")


class RAGResponse(BaseModel):
    """Schema for RAG pipeline response."""
    query_id: int
    response_text: str
    response_tokens: int
    response_time_ms: int
    model_used: str
    retrieved_chunks: List[RetrievedChunkResponse]
    confidence_score: float
    sources: List[str]
    metadata: Dict[str, Any]


class EmbeddingRequest(BaseModel):
    """Schema for embedding request."""
    text: str = Field(..., min_length=1, description="Text to embed")
    model: Optional[str] = Field("sentence-transformers/all-MiniLM-L6-v2", description="Embedding model")


class EmbeddingResponse(BaseModel):
    """Schema for embedding response."""
    embedding: List[float]
    dimension: int
    model: str
    text_length: int


# =============================================================================
# Vector Store Schemas
# =============================================================================

class VectorStoreConfig(BaseModel):
    """Schema for vector store configuration."""
    store_type: VectorStoreType
    faiss_index_path: Optional[str] = Field(None, description="FAISS index path")
    pinecone_api_key: Optional[str] = Field(None, description="Pinecone API key")
    pinecone_environment: Optional[str] = Field(None, description="Pinecone environment")
    pinecone_index_name: Optional[str] = Field(None, description="Pinecone index name")
    embedding_model: str = Field("sentence-transformers/all-MiniLM-L6-v2", description="Embedding model")


class VectorStoreStatus(BaseModel):
    """Schema for vector store status."""
    store_type: VectorStoreType
    is_connected: bool
    total_vectors: int
    index_size_mb: float
    last_updated: datetime
    health_status: str


# =============================================================================
# Website Crawling Schemas
# =============================================================================

class WebsiteCrawlRequest(BaseModel):
    """Schema for website crawling request."""
    url: HttpUrl = Field(..., description="Website URL to crawl")
    max_pages: Optional[int] = Field(100, ge=1, le=1000, description="Maximum pages to crawl")
    delay_seconds: Optional[float] = Field(1.0, ge=0.1, le=10.0, description="Delay between requests")
    include_links: Optional[bool] = Field(True, description="Whether to include link extraction")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional crawling metadata")


class WebsiteCrawlResponse(BaseModel):
    """Schema for website crawling response."""
    crawl_id: str
    url: str
    pages_crawled: int
    total_size_bytes: int
    processing_time_seconds: float
    status: DocumentStatus
    error_message: Optional[str]
    created_at: datetime


# =============================================================================
# SQL Database Schemas
# =============================================================================

class SQLConnectionRequest(BaseModel):
    """Schema for SQL database connection."""
    connection_string: str = Field(..., description="Database connection string")
    query: str = Field(..., description="SQL query to execute")
    max_rows: Optional[int] = Field(10000, ge=1, le=100000, description="Maximum rows to retrieve")
    chunk_size: Optional[int] = Field(1000, ge=100, le=10000, description="Chunk size for processing")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional connection metadata")


class SQLConnectionResponse(BaseModel):
    """Schema for SQL database connection response."""
    connection_id: str
    rows_retrieved: int
    total_size_bytes: int
    processing_time_seconds: float
    status: DocumentStatus
    error_message: Optional[str]
    created_at: datetime


# =============================================================================
# Monitoring & Analytics Schemas
# =============================================================================

class SystemMetricsRequest(BaseModel):
    """Schema for system metrics request."""
    metric_name: str = Field(..., description="Metric name")
    metric_value: float = Field(..., description="Metric value")
    metric_unit: Optional[str] = Field(None, description="Metric unit")
    metric_type: str = Field(..., description="Metric type (counter, gauge, histogram)")
    labels: Optional[Dict[str, str]] = Field(None, description="Metric labels")


class SystemMetricsResponse(BaseModel):
    """Schema for system metrics response."""
    id: int
    metric_name: str
    metric_value: float
    metric_unit: Optional[str]
    metric_type: str
    labels: Optional[Dict[str, str]]
    timestamp: datetime
    
    class Config:
        from_attributes = True


class QueryAnalytics(BaseModel):
    """Schema for query analytics."""
    total_queries: int
    successful_queries: int
    failed_queries: int
    average_response_time_ms: float
    cache_hit_rate: float
    top_queries: List[Dict[str, Any]]
    queries_by_hour: List[Dict[str, Any]]


class SystemHealth(BaseModel):
    """Schema for system health check."""
    status: str
    timestamp: datetime
    services: Dict[str, str]
    metrics: Dict[str, Any]
    version: str


# =============================================================================
# Kafka Schemas
# =============================================================================

class KafkaMessageRequest(BaseModel):
    """Schema for Kafka message."""
    topic: str = Field(..., description="Kafka topic")
    key: Optional[str] = Field(None, description="Message key")
    value: Dict[str, Any] = Field(..., description="Message value")
    partition: Optional[int] = Field(None, description="Partition number")


class KafkaMessageResponse(BaseModel):
    """Schema for Kafka message response."""
    message_id: str
    topic: str
    partition: int
    offset: int
    timestamp: datetime
    status: str


# =============================================================================
# Generic Response Schemas
# =============================================================================

class SuccessResponse(BaseModel):
    """Generic success response."""
    success: bool = True
    message: str
    data: Optional[Any] = None


class ErrorResponse(BaseModel):
    """Generic error response."""
    success: bool = False
    error: str
    error_code: Optional[str] = None
    details: Optional[Any] = None


class PaginatedResponse(BaseModel):
    """Generic paginated response."""
    items: List[Any]
    total: int
    page: int
    size: int
    pages: int


# =============================================================================
# Configuration Schemas
# =============================================================================

class AppConfig(BaseModel):
    """Schema for application configuration."""
    app_name: str
    app_version: str
    debug: bool
    vector_store_type: VectorStoreType
    has_openai: bool
    has_anthropic: bool
    has_pinecone: bool
    max_file_size_mb: int
    supported_file_types: List[str]
    chunk_size: int
    chunk_overlap: int
    top_k_retrieval: int
    similarity_threshold: float
