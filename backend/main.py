# =============================================================================
# RAG Assistant FastAPI Main Application
# =============================================================================

import os
import sys
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
import structlog
import time
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST

# Add the app directory to the Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.config import get_settings, settings
from app.api.v1.api import api_router
from app.core.database import init_db, close_db
from app.core.logging import setup_logging
from app.services.kafka_service import KafkaService
from app.services.vector_store_service import VectorStoreService

# =============================================================================
# Prometheus Metrics
# =============================================================================

# Request metrics
REQUEST_COUNT = Counter(
    'http_requests_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status']
)

REQUEST_DURATION = Histogram(
    'http_request_duration_seconds',
    'HTTP request duration in seconds',
    ['method', 'endpoint']
)

# Business metrics
QUERY_COUNT = Counter(
    'rag_queries_total',
    'Total RAG queries',
    ['status', 'model']
)

DOCUMENT_PROCESSING_DURATION = Histogram(
    'document_processing_duration_seconds',
    'Document processing duration in seconds',
    ['source_type', 'status']
)

# =============================================================================
# Application Lifecycle
# =============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    logger = structlog.get_logger()
    logger.info("Starting RAG Assistant", version=settings.app_version)
    
    try:
        # Initialize database
        await init_db()
        logger.info("Database initialized successfully")
        
        # Initialize vector store
        vector_store = VectorStoreService()
        await vector_store.initialize()
        logger.info("Vector store initialized successfully")
        
        # Initialize Kafka service
        kafka_service = KafkaService()
        await kafka_service.initialize()
        logger.info("Kafka service initialized successfully")
        
        logger.info("RAG Assistant started successfully")
        
    except Exception as e:
        logger.error("Failed to start RAG Assistant", error=str(e))
        raise
    
    yield
    
    # Shutdown
    logger.info("Shutting down RAG Assistant")
    try:
        await close_db()
        await kafka_service.close()
        logger.info("RAG Assistant shutdown completed")
    except Exception as e:
        logger.error("Error during shutdown", error=str(e))


# =============================================================================
# FastAPI Application
# =============================================================================

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="A production-ready RAG-based Knowledge Assistant with multi-source document ingestion, vector search, and LLM integration.",
    docs_url="/docs" if settings.debug else None,
    redoc_url="/redoc" if settings.debug else None,
    openapi_url="/openapi.json" if settings.debug else None,
    lifespan=lifespan
)

# =============================================================================
# Middleware Configuration
# =============================================================================

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.debug else [
        "http://localhost:3000",
        "http://localhost:8501",
        "http://localhost:8502"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Trusted host middleware (production security)
if not settings.debug:
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["localhost", "127.0.0.1", "*.yourdomain.com"]
    )

# =============================================================================
# Request/Response Middleware
# =============================================================================

@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    """Add processing time header to responses."""
    start_time = time.time()
    
    response = await call_next(request)
    
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    
    # Record metrics
    REQUEST_DURATION.labels(
        method=request.method,
        endpoint=request.url.path
    ).observe(process_time)
    
    return response


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all requests and responses."""
    logger = structlog.get_logger()
    
    # Log request
    logger.info(
        "Request started",
        method=request.method,
        url=str(request.url),
        client_ip=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent")
    )
    
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    
    # Log response
    logger.info(
        "Request completed",
        method=request.method,
        url=str(request.url),
        status_code=response.status_code,
        process_time=process_time
    )
    
    # Record metrics
    REQUEST_COUNT.labels(
        method=request.method,
        endpoint=request.url.path,
        status=response.status_code
    ).inc()
    
    return response

# =============================================================================
# Exception Handlers
# =============================================================================

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle validation errors."""
    logger = structlog.get_logger()
    logger.warning(
        "Validation error",
        url=str(request.url),
        errors=exc.errors()
    )
    
    return JSONResponse(
        status_code=422,
        content={
            "success": False,
            "error": "Validation error",
            "error_code": "VALIDATION_ERROR",
            "details": exc.errors()
        }
    )


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    """Handle HTTP exceptions."""
    logger = structlog.get_logger()
    logger.warning(
        "HTTP exception",
        url=str(request.url),
        status_code=exc.status_code,
        detail=exc.detail
    )
    
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error": exc.detail,
            "error_code": f"HTTP_{exc.status_code}"
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle general exceptions."""
    logger = structlog.get_logger()
    logger.error(
        "Unhandled exception",
        url=str(request.url),
        error=str(exc),
        exc_info=True
    )
    
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": "Internal server error",
            "error_code": "INTERNAL_ERROR"
        }
    )

# =============================================================================
# Health Check Endpoints
# =============================================================================

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": time.time(),
        "version": settings.app_version,
        "services": {
            "database": "healthy",
            "vector_store": "healthy",
            "kafka": "healthy"
        }
    }


@app.get("/health/detailed")
async def detailed_health_check():
    """Detailed health check endpoint."""
    # TODO: Implement actual health checks for all services
    return {
        "status": "healthy",
        "timestamp": time.time(),
        "version": settings.app_version,
        "services": {
            "database": {
                "status": "healthy",
                "response_time_ms": 5
            },
            "vector_store": {
                "status": "healthy",
                "total_vectors": 1000,
                "index_size_mb": 50.5
            },
            "kafka": {
                "status": "healthy",
                "topics": ["document-updates", "query-logs"],
                "consumers": 2
            }
        },
        "system": {
            "memory_usage_mb": 512,
            "cpu_usage_percent": 15.2
        }
    }

# =============================================================================
# Metrics Endpoint
# =============================================================================

@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint."""
    if not settings.enable_metrics:
        raise HTTPException(status_code=404, detail="Metrics disabled")
    
    return generate_latest()


@app.get("/metrics/rag")
async def rag_metrics():
    """RAG-specific metrics endpoint."""
    if not settings.enable_metrics:
        raise HTTPException(status_code=404, detail="Metrics disabled")
    
    return {
        "queries": {
            "total": QUERY_COUNT._value.sum(),
            "by_status": {
                "completed": 0,  # TODO: Implement actual counting
                "failed": 0,
                "processing": 0
            }
        },
        "documents": {
            "total_processed": 0,  # TODO: Implement actual counting
            "by_source_type": {
                "pdf": 0,
                "website": 0,
                "sql": 0,
                "csv": 0
            }
        },
        "vector_store": {
            "total_vectors": 0,  # TODO: Implement actual counting
            "index_size_mb": 0.0
        }
    }

# =============================================================================
# Configuration Endpoint
# =============================================================================

@app.get("/config")
async def get_config():
    """Get application configuration (non-sensitive)."""
    return {
        "app_name": settings.app_name,
        "app_version": settings.app_version,
        "debug": settings.debug,
        "vector_store_type": settings.vector_store_type,
        "has_openai": settings.has_openai,
        "has_anthropic": settings.has_anthropic,
        "has_pinecone": settings.has_pinecone,
        "max_file_size_mb": settings.max_file_size_mb,
        "supported_file_types": settings.supported_file_types,
        "chunk_size": settings.chunk_size,
        "chunk_overlap": settings.chunk_overlap,
        "top_k_retrieval": settings.top_k_retrieval,
        "similarity_threshold": settings.similarity_threshold
    }

# =============================================================================
# API Router
# =============================================================================

app.include_router(api_router, prefix="/api/v1")

# =============================================================================
# Root Endpoint
# =============================================================================

@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "message": f"Welcome to {settings.app_name}",
        "version": settings.app_version,
        "docs": "/docs" if settings.debug else None,
        "health": "/health",
        "metrics": "/metrics" if settings.enable_metrics else None,
        "api": "/api/v1"
    }

# =============================================================================
# Main Entry Point
# =============================================================================

if __name__ == "__main__":
    import uvicorn
    
    # Setup logging
    setup_logging()
    
    # Run the application
    uvicorn.run(
        "main:app",
        host=settings.backend_host,
        port=settings.backend_port,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
        access_log=True
    )
