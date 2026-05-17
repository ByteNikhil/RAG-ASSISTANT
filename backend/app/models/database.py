# =============================================================================
# Database Models for RAG Assistant
# =============================================================================

from datetime import datetime
from typing import Optional, List
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, Float, ForeignKey, JSON, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

Base = declarative_base()


class User(Base):
    """User model for authentication and user management."""
    
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=True)
    is_active = Column(Boolean, default=True)
    is_superuser = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    documents = relationship("Document", back_populates="owner")
    queries = relationship("Query", back_populates="user")
    sessions = relationship("UserSession", back_populates="user")
    
    def __repr__(self):
        return f"<User(id={self.id}, username='{self.username}', email='{self.email}')>"


class UserSession(Base):
    """User session model for tracking active sessions."""
    
    __tablename__ = "user_sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    session_token = Column(String(255), unique=True, index=True, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    last_activity = Column(DateTime(timezone=True), server_default=func.now())
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(Text, nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="sessions")
    
    def __repr__(self):
        return f"<UserSession(id={self.id}, user_id={self.user_id}, expires_at='{self.expires_at}')>"


class Document(Base):
    """Document model for storing document metadata and content."""
    
    __tablename__ = "documents"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_type = Column(String(20), nullable=False)
    file_size = Column(Integer, nullable=False)  # in bytes
    content_hash = Column(String(64), nullable=False)  # SHA-256 hash
    source_type = Column(String(50), nullable=False)  # pdf, website, sql, csv, etc.
    source_url = Column(String(1000), nullable=True)  # for websites or external sources
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    status = Column(String(20), default="processing")  # processing, processed, failed
    processing_started = Column(DateTime(timezone=True), nullable=True)
    processing_completed = Column(DateTime(timezone=True), nullable=True)
    error_message = Column(Text, nullable=True)
    metadata = Column(JSON, nullable=True)  # Additional document metadata
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    owner = relationship("User", back_populates="documents")
    chunks = relationship("DocumentChunk", back_populates="document")
    embeddings = relationship("DocumentEmbedding", back_populates="document")
    
    # Indexes
    __table_args__ = (
        Index('idx_documents_source_type', 'source_type'),
        Index('idx_documents_status', 'status'),
        Index('idx_documents_owner', 'owner_id'),
        Index('idx_documents_content_hash', 'content_hash'),
    )
    
    def __repr__(self):
        return f"<Document(id={self.id}, title='{self.title}', source_type='{self.source_type}')>"


class DocumentChunk(Base):
    """Document chunk model for storing text chunks."""
    
    __tablename__ = "document_chunks"
    
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False)
    chunk_index = Column(Integer, nullable=False)  # Order of chunk in document
    content = Column(Text, nullable=False)
    content_length = Column(Integer, nullable=False)
    start_char = Column(Integer, nullable=True)  # Character position in original document
    end_char = Column(Integer, nullable=True)
    metadata = Column(JSON, nullable=True)  # Page number, section, etc.
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    document = relationship("Document", back_populates="chunks")
    embeddings = relationship("DocumentEmbedding", back_populates="chunk")
    
    # Indexes
    __table_args__ = (
        Index('idx_chunks_document', 'document_id'),
        Index('idx_chunks_index', 'document_id', 'chunk_index'),
    )
    
    def __repr__(self):
        return f"<DocumentChunk(id={self.id}, document_id={self.document_id}, chunk_index={self.chunk_index})>"


class DocumentEmbedding(Base):
    """Document embedding model for storing vector embeddings."""
    
    __tablename__ = "document_embeddings"
    
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False)
    chunk_id = Column(Integer, ForeignKey("document_chunks.id"), nullable=False)
    embedding_model = Column(String(100), nullable=False)  # e.g., "sentence-transformers/all-MiniLM-L6-v2"
    embedding_vector = Column(Text, nullable=False)  # JSON string of embedding
    embedding_dimension = Column(Integer, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    document = relationship("Document", back_populates="embeddings")
    chunk = relationship("DocumentChunk", back_populates="embeddings")
    
    # Indexes
    __table_args__ = (
        Index('idx_embeddings_document', 'document_id'),
        Index('idx_embeddings_chunk', 'chunk_id'),
        Index('idx_embeddings_model', 'embedding_model'),
    )
    
    def __repr__(self):
        return f"<DocumentEmbedding(id={self.id}, document_id={self.document_id}, model='{self.embedding_model}')>"


class Query(Base):
    """Query model for storing user queries and responses."""
    
    __tablename__ = "queries"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    query_text = Column(Text, nullable=False)
    response_text = Column(Text, nullable=True)
    response_tokens = Column(Integer, nullable=True)
    response_time_ms = Column(Integer, nullable=True)  # Response time in milliseconds
    model_used = Column(String(100), nullable=True)  # LLM model used
    status = Column(String(20), default="processing")  # processing, completed, failed
    error_message = Column(Text, nullable=True)
    metadata = Column(JSON, nullable=True)  # Additional query metadata
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    user = relationship("User", back_populates="queries")
    retrieved_chunks = relationship("QueryRetrievedChunk", back_populates="query")
    
    # Indexes
    __table_args__ = (
        Index('idx_queries_user', 'user_id'),
        Index('idx_queries_status', 'status'),
        Index('idx_queries_created', 'created_at'),
    )
    
    def __repr__(self):
        return f"<Query(id={self.id}, user_id={self.user_id}, status='{self.status}')>"


class QueryRetrievedChunk(Base):
    """Model for storing which chunks were retrieved for each query."""
    
    __tablename__ = "query_retrieved_chunks"
    
    id = Column(Integer, primary_key=True, index=True)
    query_id = Column(Integer, ForeignKey("queries.id"), nullable=False)
    chunk_id = Column(Integer, ForeignKey("document_chunks.id"), nullable=False)
    similarity_score = Column(Float, nullable=False)
    rank_position = Column(Integer, nullable=False)  # Position in retrieval results
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    query = relationship("Query", back_populates="retrieved_chunks")
    chunk = relationship("DocumentChunk")
    
    # Indexes
    __table_args__ = (
        Index('idx_retrieved_query', 'query_id'),
        Index('idx_retrieved_chunk', 'chunk_id'),
        Index('idx_retrieved_similarity', 'similarity_score'),
    )
    
    def __repr__(self):
        return f"<QueryRetrievedChunk(id={self.id}, query_id={self.query_id}, chunk_id={self.chunk_id})>"


class SystemMetrics(Base):
    """System metrics model for monitoring and analytics."""
    
    __tablename__ = "system_metrics"
    
    id = Column(Integer, primary_key=True, index=True)
    metric_name = Column(String(100), nullable=False)
    metric_value = Column(Float, nullable=False)
    metric_unit = Column(String(20), nullable=True)
    metric_type = Column(String(50), nullable=False)  # counter, gauge, histogram
    labels = Column(JSON, nullable=True)  # Key-value pairs for filtering
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    
    # Indexes
    __table_args__ = (
        Index('idx_metrics_name', 'metric_name'),
        Index('idx_metrics_type', 'metric_type'),
        Index('idx_metrics_timestamp', 'timestamp'),
    )
    
    def __repr__(self):
        return f"<SystemMetrics(id={self.id}, name='{self.metric_name}', value={self.metric_value})>"


class CacheEntry(Base):
    """Cache entry model for storing cached responses."""
    
    __tablename__ = "cache_entries"
    
    id = Column(Integer, primary_key=True, index=True)
    cache_key = Column(String(255), unique=True, index=True, nullable=False)
    cache_value = Column(Text, nullable=False)  # JSON string of cached data
    expires_at = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    last_accessed = Column(DateTime(timezone=True), server_default=func.now())
    access_count = Column(Integer, default=0)
    
    # Indexes
    __table_args__ = (
        Index('idx_cache_expires', 'expires_at'),
        Index('idx_cache_last_accessed', 'last_accessed'),
    )
    
    def __repr__(self):
        return f"<CacheEntry(id={self.id}, key='{self.cache_key}', expires_at='{self.expires_at}')>"


class KafkaMessage(Base):
    """Kafka message model for tracking streaming updates."""
    
    __tablename__ = "kafka_messages"
    
    id = Column(Integer, primary_key=True, index=True)
    topic = Column(String(100), nullable=False)
    partition = Column(Integer, nullable=False)
    offset = Column(Integer, nullable=False)
    message_key = Column(String(255), nullable=True)
    message_value = Column(Text, nullable=False)  # JSON string of message
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    processed = Column(Boolean, default=False)
    processing_time_ms = Column(Integer, nullable=True)
    
    # Indexes
    __table_args__ = (
        Index('idx_kafka_topic', 'topic'),
        Index('idx_kafka_processed', 'processed'),
        Index('idx_kafka_timestamp', 'timestamp'),
    )
    
    def __repr__(self):
        return f"<KafkaMessage(id={self.id}, topic='{self.topic}', partition={self.partition})>"
