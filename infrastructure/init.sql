-- =============================================================================
-- RAG Assistant Database Initialization Script
-- =============================================================================

-- Create database if it doesn't exist
-- Note: This should be run as a superuser or the database should already exist

-- =============================================================================
-- Enable required extensions
-- =============================================================================

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- =============================================================================
-- Create tables
-- =============================================================================

-- Users table
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    full_name VARCHAR(100),
    is_active BOOLEAN DEFAULT TRUE,
    is_superuser BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- User sessions table
CREATE TABLE IF NOT EXISTS user_sessions (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    session_token VARCHAR(255) UNIQUE NOT NULL,
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    last_activity TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    ip_address INET,
    user_agent TEXT
);

-- Documents table
CREATE TABLE IF NOT EXISTS documents (
    id SERIAL PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    filename VARCHAR(255) NOT NULL,
    file_path VARCHAR(500) NOT NULL,
    file_type VARCHAR(20) NOT NULL,
    file_size INTEGER NOT NULL,
    content_hash VARCHAR(64) NOT NULL,
    source_type VARCHAR(50) NOT NULL,
    source_url TEXT,
    owner_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    status VARCHAR(20) DEFAULT 'processing',
    processing_started TIMESTAMP WITH TIME ZONE,
    processing_completed TIMESTAMP WITH TIME ZONE,
    error_message TEXT,
    metadata JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Document chunks table
CREATE TABLE IF NOT EXISTS document_chunks (
    id SERIAL PRIMARY KEY,
    document_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL,
    content TEXT NOT NULL,
    content_length INTEGER NOT NULL,
    start_char INTEGER,
    end_char INTEGER,
    metadata JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Document embeddings table
CREATE TABLE IF NOT EXISTS document_embeddings (
    id SERIAL PRIMARY KEY,
    document_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    chunk_id INTEGER NOT NULL REFERENCES document_chunks(id) ON DELETE CASCADE,
    embedding_model VARCHAR(100) NOT NULL,
    embedding_vector TEXT NOT NULL,
    embedding_dimension INTEGER NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Queries table
CREATE TABLE IF NOT EXISTS queries (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    query_text TEXT NOT NULL,
    response_text TEXT,
    response_tokens INTEGER,
    response_time_ms INTEGER,
    model_used VARCHAR(100),
    status VARCHAR(20) DEFAULT 'processing',
    error_message TEXT,
    metadata JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Query retrieved chunks table
CREATE TABLE IF NOT EXISTS query_retrieved_chunks (
    id SERIAL PRIMARY KEY,
    query_id INTEGER NOT NULL REFERENCES queries(id) ON DELETE CASCADE,
    chunk_id INTEGER NOT NULL REFERENCES document_chunks(id) ON DELETE CASCADE,
    similarity_score DOUBLE PRECISION NOT NULL,
    rank_position INTEGER NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- System metrics table
CREATE TABLE IF NOT EXISTS system_metrics (
    id SERIAL PRIMARY KEY,
    metric_name VARCHAR(100) NOT NULL,
    metric_value DOUBLE PRECISION NOT NULL,
    metric_unit VARCHAR(20),
    metric_type VARCHAR(50) NOT NULL,
    labels JSONB,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Cache entries table
CREATE TABLE IF NOT EXISTS cache_entries (
    id SERIAL PRIMARY KEY,
    cache_key VARCHAR(255) UNIQUE NOT NULL,
    cache_value TEXT NOT NULL,
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    last_accessed TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    access_count INTEGER DEFAULT 0
);

-- Kafka messages table
CREATE TABLE IF NOT EXISTS kafka_messages (
    id SERIAL PRIMARY KEY,
    topic VARCHAR(100) NOT NULL,
    partition INTEGER NOT NULL,
    offset INTEGER NOT NULL,
    message_key VARCHAR(255),
    message_value TEXT NOT NULL,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    processed BOOLEAN DEFAULT FALSE,
    processing_time_ms INTEGER
);

-- =============================================================================
-- Create indexes for better performance
-- =============================================================================

-- Users indexes
CREATE INDEX IF NOT EXISTS idx_users_username ON users(username);
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE INDEX IF NOT EXISTS idx_users_active ON users(is_active);

-- User sessions indexes
CREATE INDEX IF NOT EXISTS idx_user_sessions_token ON user_sessions(session_token);
CREATE INDEX IF NOT EXISTS idx_user_sessions_user_id ON user_sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_user_sessions_expires ON user_sessions(expires_at);

-- Documents indexes
CREATE INDEX IF NOT EXISTS idx_documents_source_type ON documents(source_type);
CREATE INDEX IF NOT EXISTS idx_documents_status ON documents(status);
CREATE INDEX IF NOT EXISTS idx_documents_owner ON documents(owner_id);
CREATE INDEX IF NOT EXISTS idx_documents_content_hash ON documents(content_hash);
CREATE INDEX IF NOT EXISTS idx_documents_created ON documents(created_at);

-- Document chunks indexes
CREATE INDEX IF NOT EXISTS idx_chunks_document ON document_chunks(document_id);
CREATE INDEX IF NOT EXISTS idx_chunks_index ON document_chunks(document_id, chunk_index);
CREATE INDEX IF NOT EXISTS idx_chunks_content ON document_chunks USING gin(to_tsvector('english', content));

-- Document embeddings indexes
CREATE INDEX IF NOT EXISTS idx_embeddings_document ON document_embeddings(document_id);
CREATE INDEX IF NOT EXISTS idx_embeddings_chunk ON document_embeddings(chunk_id);
CREATE INDEX IF NOT EXISTS idx_embeddings_model ON document_embeddings(embedding_model);

-- Queries indexes
CREATE INDEX IF NOT EXISTS idx_queries_user ON queries(user_id);
CREATE INDEX IF NOT EXISTS idx_queries_status ON queries(status);
CREATE INDEX IF NOT EXISTS idx_queries_created ON queries(created_at);
CREATE INDEX IF NOT EXISTS idx_queries_text ON queries USING gin(to_tsvector('english', query_text));

-- Query retrieved chunks indexes
CREATE INDEX IF NOT EXISTS idx_retrieved_query ON query_retrieved_chunks(query_id);
CREATE INDEX IF NOT EXISTS idx_retrieved_chunk ON query_retrieved_chunks(chunk_id);
CREATE INDEX IF NOT EXISTS idx_retrieved_similarity ON query_retrieved_chunks(similarity_score);

-- System metrics indexes
CREATE INDEX IF NOT EXISTS idx_metrics_name ON system_metrics(metric_name);
CREATE INDEX IF NOT EXISTS idx_metrics_type ON system_metrics(metric_type);
CREATE INDEX IF NOT EXISTS idx_metrics_timestamp ON system_metrics(timestamp);

-- Cache entries indexes
CREATE INDEX IF NOT EXISTS idx_cache_expires ON cache_entries(expires_at);
CREATE INDEX IF NOT EXISTS idx_cache_last_accessed ON cache_entries(last_accessed);

-- Kafka messages indexes
CREATE INDEX IF NOT EXISTS idx_kafka_topic ON kafka_messages(topic);
CREATE INDEX IF NOT EXISTS idx_kafka_processed ON kafka_messages(processed);
CREATE INDEX IF NOT EXISTS idx_kafka_timestamp ON kafka_messages(timestamp);

-- =============================================================================
-- Create full-text search indexes
-- =============================================================================

-- Create full-text search indexes for better search performance
CREATE INDEX IF NOT EXISTS idx_documents_title_search ON documents USING gin(to_tsvector('english', title));
CREATE INDEX IF NOT EXISTS idx_chunks_content_search ON document_chunks USING gin(to_tsvector('english', content));

-- =============================================================================
-- Create composite indexes for common query patterns
-- =============================================================================

-- Common query patterns
CREATE INDEX IF NOT EXISTS idx_documents_owner_status ON documents(owner_id, status);
CREATE INDEX IF NOT EXISTS idx_queries_user_status ON queries(user_id, status);
CREATE INDEX IF NOT EXISTS idx_chunks_doc_index ON document_chunks(document_id, chunk_index);

-- =============================================================================
-- Insert initial data
-- =============================================================================

-- Create default admin user (password: admin123 - change in production!)
INSERT INTO users (username, email, hashed_password, full_name, is_active, is_superuser) 
VALUES (
    'admin',
    'admin@rag.local',
    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj4J/HS.iK8y', -- admin123
    'System Administrator',
    TRUE,
    TRUE
) ON CONFLICT (username) DO NOTHING;

-- Create default regular user (password: user123 - change in production!)
INSERT INTO users (username, email, hashed_password, full_name, is_active, is_superuser) 
VALUES (
    'user',
    'user@rag.local',
    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj4J/HS.iK8y', -- user123
    'Regular User',
    TRUE,
    FALSE
) ON CONFLICT (username) DO NOTHING;

-- =============================================================================
-- Create views for common queries
-- =============================================================================

-- View for document statistics
CREATE OR REPLACE VIEW document_stats AS
SELECT 
    d.source_type,
    COUNT(*) as total_documents,
    COUNT(CASE WHEN d.status = 'processed' THEN 1 END) as processed_documents,
    COUNT(CASE WHEN d.status = 'processing' THEN 1 END) as processing_documents,
    COUNT(CASE WHEN d.status = 'failed' THEN 1 END) as failed_documents,
    AVG(d.file_size) as avg_file_size,
    SUM(d.file_size) as total_size_bytes
FROM documents d
GROUP BY d.source_type;

-- View for query statistics
CREATE OR REPLACE VIEW query_stats AS
SELECT 
    DATE_TRUNC('hour', q.created_at) as hour,
    COUNT(*) as total_queries,
    COUNT(CASE WHEN q.status = 'completed' THEN 1 END) as successful_queries,
    COUNT(CASE WHEN q.status = 'failed' THEN 1 END) as failed_queries,
    AVG(q.response_time_ms) as avg_response_time_ms,
    AVG(q.response_tokens) as avg_response_tokens
FROM queries q
GROUP BY DATE_TRUNC('hour', q.created_at)
ORDER BY hour DESC;

-- View for system performance
CREATE OR REPLACE VIEW system_performance AS
SELECT 
    metric_name,
    metric_type,
    AVG(metric_value) as avg_value,
    MIN(metric_value) as min_value,
    MAX(metric_value) as max_value,
    COUNT(*) as sample_count
FROM system_metrics
WHERE timestamp >= CURRENT_TIMESTAMP - INTERVAL '24 hours'
GROUP BY metric_name, metric_type;

-- =============================================================================
-- Create functions for common operations
-- =============================================================================

-- Function to update document status
CREATE OR REPLACE FUNCTION update_document_status(
    doc_id INTEGER,
    new_status VARCHAR(20),
    error_msg TEXT DEFAULT NULL
) RETURNS VOID AS $$
BEGIN
    UPDATE documents 
    SET 
        status = new_status,
        processing_completed = CASE WHEN new_status IN ('processed', 'failed') THEN CURRENT_TIMESTAMP ELSE processing_completed END,
        error_message = error_msg,
        updated_at = CURRENT_TIMESTAMP
    WHERE id = doc_id;
END;
$$ LANGUAGE plpgsql;

-- Function to get document with chunks
CREATE OR REPLACE FUNCTION get_document_with_chunks(doc_id INTEGER)
RETURNS TABLE(
    document_id INTEGER,
    title VARCHAR(255),
    filename VARCHAR(255),
    source_type VARCHAR(50),
    status VARCHAR(20),
    chunk_id INTEGER,
    chunk_index INTEGER,
    content TEXT,
    content_length INTEGER
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        d.id,
        d.title,
        d.filename,
        d.source_type,
        d.status,
        dc.id,
        dc.chunk_index,
        dc.content,
        dc.content_length
    FROM documents d
    LEFT JOIN document_chunks dc ON d.id = dc.document_id
    WHERE d.id = doc_id
    ORDER BY dc.chunk_index;
END;
$$ LANGUAGE plpgsql;

-- Function to clean up expired cache entries
CREATE OR REPLACE FUNCTION cleanup_expired_cache()
RETURNS INTEGER AS $$
DECLARE
    deleted_count INTEGER;
BEGIN
    DELETE FROM cache_entries WHERE expires_at < CURRENT_TIMESTAMP;
    GET DIAGNOSTICS deleted_count = ROW_COUNT;
    RETURN deleted_count;
END;
$$ LANGUAGE plpgsql;

-- =============================================================================
-- Create triggers for automatic updates
-- =============================================================================

-- Trigger to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Apply trigger to documents table
CREATE TRIGGER update_documents_updated_at
    BEFORE UPDATE ON documents
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Trigger to update last_accessed timestamp for cache entries
CREATE OR REPLACE FUNCTION update_cache_last_accessed()
RETURNS TRIGGER AS $$
BEGIN
    NEW.last_accessed = CURRENT_TIMESTAMP;
    NEW.access_count = OLD.access_count + 1;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Apply trigger to cache_entries table
CREATE TRIGGER update_cache_last_accessed
    BEFORE UPDATE ON cache_entries
    FOR EACH ROW
    EXECUTE FUNCTION update_cache_last_accessed();

-- =============================================================================
-- Grant permissions
-- =============================================================================

-- Grant permissions to the application user
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO rag_user;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO rag_user;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO rag_user;

-- Grant permissions on views
GRANT SELECT ON document_stats TO rag_user;
GRANT SELECT ON query_stats TO rag_user;
GRANT SELECT ON system_performance TO rag_user;

-- =============================================================================
-- Create scheduled cleanup job (requires pg_cron extension)
-- =============================================================================

-- Note: This requires the pg_cron extension to be installed
-- Uncomment if pg_cron is available

/*
-- Clean up expired cache entries every hour
SELECT cron.schedule('cleanup-expired-cache', '0 * * * *', 'SELECT cleanup_expired_cache();');

-- Clean up old system metrics (older than 30 days) every day at 2 AM
SELECT cron.schedule('cleanup-old-metrics', '0 2 * * *', 'DELETE FROM system_metrics WHERE timestamp < CURRENT_TIMESTAMP - INTERVAL ''30 days'';');

-- Clean up old kafka messages (older than 7 days) every day at 3 AM
SELECT cron.schedule('cleanup-old-kafka', '0 3 * * *', 'DELETE FROM kafka_messages WHERE timestamp < CURRENT_TIMESTAMP - INTERVAL ''7 days'';');
*/

-- =============================================================================
-- Final setup
-- =============================================================================

-- Update statistics
ANALYZE;

-- Display completion message
DO $$
BEGIN
    RAISE NOTICE 'RAG Assistant database initialization completed successfully!';
    RAISE NOTICE 'Default users created:';
    RAISE NOTICE '  - admin/admin123 (superuser)';
    RAISE NOTICE '  - user/user123 (regular user)';
    RAISE NOTICE 'Remember to change default passwords in production!';
END $$;
