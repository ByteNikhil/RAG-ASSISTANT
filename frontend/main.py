# =============================================================================
# RAG Assistant Streamlit Frontend
# =============================================================================

import streamlit as st
import requests
import json
import time
from datetime import datetime
import pandas as pd
import plotly.express as px
from typing import List, Dict, Any
import os

# =============================================================================
# Configuration
# =============================================================================

# Page configuration
st.set_page_config(
    page_title="RAG Assistant - Knowledge Chatbot",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .sub-header {
        font-size: 1.5rem;
        color: #666;
        text-align: center;
        margin-bottom: 2rem;
    }
    .chat-message {
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .user-message {
        background-color: #e3f2fd;
        border-left: 4px solid #2196f3;
    }
    .assistant-message {
        background-color: #f3e5f5;
        border-left: 4px solid #9c27b0;
    }
    .source-highlight {
        background-color: #fff3e0;
        border: 1px solid #ff9800;
        border-radius: 0.25rem;
        padding: 0.5rem;
        margin: 0.5rem 0;
    }
    .metric-card {
        background-color: #f8f9fa;
        border-radius: 0.5rem;
        padding: 1rem;
        margin: 0.5rem 0;
        border: 1px solid #dee2e6;
    }
</style>
""", unsafe_allow_html=True)

# =============================================================================
# Constants
# =============================================================================

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")
SUPPORTED_FILE_TYPES = ["pdf", "txt", "csv", "docx", "md"]
SOURCE_TYPES = ["pdf", "website", "sql", "csv", "txt", "docx", "md"]

# =============================================================================
# Session State Management
# =============================================================================

def init_session_state():
    """Initialize session state variables."""
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []
    
    if "current_user" not in st.session_state:
        st.session_state.current_user = None
    
    if "documents" not in st.session_state:
        st.session_state.documents = []
    
    if "vector_store_status" not in st.session_state:
        st.session_state.vector_store_status = None
    
    if "system_health" not in st.session_state:
        st.session_state.system_health = None

# =============================================================================
# API Client Functions
# =============================================================================

def make_api_request(endpoint: str, method: str = "GET", data: Dict = None, headers: Dict = None) -> Dict:
    """Make API request to backend."""
    try:
        url = f"{BACKEND_URL}{endpoint}"
        
        if method.upper() == "GET":
            response = requests.get(url, headers=headers)
        elif method.upper() == "POST":
            response = requests.post(url, json=data, headers=headers)
        elif method.upper() == "PUT":
            response = requests.put(url, json=data, headers=headers)
        elif method.upper() == "DELETE":
            response = requests.delete(url, headers=headers)
        else:
            raise ValueError(f"Unsupported HTTP method: {method}")
        
        response.raise_for_status()
        return response.json()
    
    except requests.exceptions.RequestException as e:
        st.error(f"API request failed: {str(e)}")
        return {"success": False, "error": str(e)}
    except Exception as e:
        st.error(f"Unexpected error: {str(e)}")
        return {"success": False, "error": str(e)}


def get_system_health() -> Dict:
    """Get system health status."""
    return make_api_request("/health/detailed")


def get_vector_store_status() -> Dict:
    """Get vector store status."""
    return make_api_request("/api/v1/vector-store/status")


def get_documents() -> List[Dict]:
    """Get user documents."""
    response = make_api_request("/api/v1/documents")
    if response.get("success"):
        return response.get("data", [])
    return []


def upload_document(file, title: str, source_type: str, metadata: Dict = None) -> Dict:
    """Upload document to backend."""
    # This would be implemented with actual file upload
    # For now, return mock response
    return {
        "success": True,
        "message": "Document uploaded successfully",
        "data": {
            "id": len(st.session_state.documents) + 1,
            "title": title,
            "filename": file.name,
            "source_type": source_type,
            "status": "processing"
        }
    }


def send_query(query_text: str, top_k: int = 5, use_cache: bool = True) -> Dict:
    """Send query to RAG pipeline."""
    data = {
        "query": {
            "query_text": query_text,
            "top_k": top_k,
            "use_cache": use_cache
        },
        "user_id": st.session_state.current_user.get("id") if st.session_state.current_user else 1
    }
    
    return make_api_request("/api/v1/rag/query", method="POST", data=data)


def crawl_website(url: str, max_pages: int = 100) -> Dict:
    """Crawl website and extract content."""
    data = {
        "url": url,
        "max_pages": max_pages,
        "delay_seconds": 1.0
    }
    
    return make_api_request("/api/v1/documents/crawl", method="POST", data=data)


def connect_sql_database(connection_string: str, query: str) -> Dict:
    """Connect to SQL database and extract data."""
    data = {
        "connection_string": connection_string,
        "query": query,
        "max_rows": 10000
    }
    
    return make_api_request("/api/v1/documents/sql", method="POST", data=data)

# =============================================================================
# UI Components
# =============================================================================

def render_header():
    """Render the main header."""
    st.markdown('<h1 class="main-header">🤖 RAG Assistant</h1>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Your AI-powered Knowledge Assistant</p>', unsafe_allow_html=True)

def render_sidebar():
    """Render the sidebar with navigation and status."""
    with st.sidebar:
        st.header("🚀 Navigation")
        
        # Navigation
        page = st.selectbox(
            "Choose a page",
            ["Chat", "Documents", "Upload", "Analytics", "Settings"]
        )
        
        st.header("📊 System Status")
        
        # System health
        if st.button("🔄 Refresh Status"):
            st.session_state.system_health = get_system_health()
            st.session_state.vector_store_status = get_vector_store_status()
        
        if st.session_state.system_health:
            health = st.session_state.system_health
            st.success(f"Status: {health.get('status', 'Unknown')}")
            
            # Services status
            services = health.get('services', {})
            for service, status in services.items():
                if isinstance(status, dict):
                    st.info(f"{service}: {status.get('status', 'Unknown')}")
                else:
                    st.info(f"{service}: {status}")
        
        # Vector store status
        if st.session_state.vector_store_status:
            vs_status = st.session_state.vector_store_status
            st.info(f"Vector Store: {vs_status.get('store_type', 'Unknown')}")
            st.metric("Total Vectors", vs_status.get('total_vectors', 0))
            st.metric("Index Size (MB)", f"{vs_status.get('index_size_mb', 0):.1f}")
        
        st.header("👤 User")
        if st.session_state.current_user:
            st.success(f"Logged in as: {st.session_state.current_user.get('username', 'Unknown')}")
            if st.button("Logout"):
                st.session_state.current_user = None
                st.rerun()
        else:
            st.warning("Not logged in")
            if st.button("Login"):
                st.info("Login functionality to be implemented")
        
        return page

def render_chat_interface():
    """Render the main chat interface."""
    st.header("💬 Chat with Your Knowledge Base")
    
    # Chat input
    col1, col2 = st.columns([4, 1])
    
    with col1:
        query = st.text_input(
            "Ask a question about your documents:",
            placeholder="e.g., What are the main features of our product?",
            key="query_input"
        )
    
    with col2:
        top_k = st.number_input("Top K", min_value=1, max_value=20, value=5, step=1)
    
    col3, col4 = st.columns([1, 1])
    
    with col3:
        use_cache = st.checkbox("Use Cache", value=True)
    
    with col4:
        if st.button("🚀 Send Query", type="primary"):
            if query.strip():
                process_query(query, top_k, use_cache)
    
    # Chat history
    st.subheader("Chat History")
    
    if not st.session_state.chat_history:
        st.info("No messages yet. Start a conversation by asking a question!")
    else:
        for message in st.session_state.chat_history:
            render_chat_message(message)

def render_chat_message(message: Dict):
    """Render a single chat message."""
    if message["role"] == "user":
        st.markdown(f"""
        <div class="chat-message user-message">
            <strong>You:</strong> {message["content"]}
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown(f"""
        <div class="chat-message assistant-message">
            <strong>Assistant:</strong> {message["content"]}
        </div>
        """, unsafe_allow_html=True)
        
        # Show retrieved sources if available
        if "sources" in message and message["sources"]:
            st.subheader("📚 Retrieved Sources")
            for i, source in enumerate(message["sources"], 1):
                st.markdown(f"""
                <div class="source-highlight">
                    <strong>Source {i}:</strong> {source.get('title', 'Unknown')}
                    <br><em>Similarity: {source.get('similarity_score', 0):.3f}</em>
                    <br>{source.get('content', '')[:200]}...
                </div>
                """, unsafe_allow_html=True)

def render_documents_page():
    """Render the documents management page."""
    st.header("📚 Document Management")
    
    # Refresh documents
    if st.button("🔄 Refresh Documents"):
        st.session_state.documents = get_documents()
    
    # Display documents
    if st.session_state.documents:
        st.subheader(f"Your Documents ({len(st.session_state.documents)})")
        
        for doc in st.session_state.documents:
            with st.expander(f"📄 {doc.get('title', 'Untitled')}"):
                col1, col2 = st.columns([2, 1])
                
                with col1:
                    st.write(f"**Filename:** {doc.get('filename', 'Unknown')}")
                    st.write(f"**Source Type:** {doc.get('source_type', 'Unknown')}")
                    st.write(f"**Status:** {doc.get('status', 'Unknown')}")
                    st.write(f"**Size:** {doc.get('file_size', 0) / 1024 / 1024:.2f} MB")
                
                with col2:
                    if doc.get('status') == 'processing':
                        st.info("Processing...")
                    elif doc.get('status') == 'processed':
                        st.success("Ready")
                    elif doc.get('status') == 'failed':
                        st.error("Failed")
                    
                    if st.button(f"🗑️ Delete", key=f"delete_{doc.get('id')}"):
                        st.warning("Delete functionality to be implemented")
    else:
        st.info("No documents found. Upload some documents to get started!")

def render_upload_page():
    """Render the document upload page."""
    st.header("📤 Upload Documents")
    
    # File upload
    st.subheader("📁 File Upload")
    
    uploaded_file = st.file_uploader(
        "Choose a file",
        type=SUPPORTED_FILE_TYPES,
        help="Supported formats: PDF, TXT, CSV, DOCX, MD"
    )
    
    if uploaded_file:
        col1, col2 = st.columns([2, 1])
        
        with col1:
            title = st.text_input("Document Title", value=uploaded_file.name)
            source_type = st.selectbox("Source Type", SOURCE_TYPES)
        
        with col2:
            st.write(f"**File:** {uploaded_file.name}")
            st.write(f"**Size:** {uploaded_file.size / 1024 / 1024:.2f} MB")
            st.write(f"**Type:** {uploaded_file.type}")
        
        if st.button("🚀 Upload Document", type="primary"):
            if title.strip():
                result = upload_document(uploaded_file, title, source_type)
                if result.get("success"):
                    st.success("Document uploaded successfully!")
                    st.session_state.documents.append(result["data"])
                else:
                    st.error(f"Upload failed: {result.get('error', 'Unknown error')}")
            else:
                st.error("Please provide a document title")
    
    # Website crawling
    st.subheader("🌐 Website Crawling")
    
    website_url = st.text_input("Website URL", placeholder="https://example.com")
    max_pages = st.number_input("Max Pages", min_value=1, max_value=1000, value=100, step=10)
    
    if st.button("🕷️ Crawl Website"):
        if website_url:
            with st.spinner("Crawling website..."):
                result = crawl_website(website_url, max_pages)
                if result.get("success"):
                    st.success("Website crawled successfully!")
                else:
                    st.error(f"Crawling failed: {result.get('error', 'Unknown error')}")
        else:
            st.error("Please provide a website URL")
    
    # SQL database connection
    st.subheader("🗄️ SQL Database")
    
    connection_string = st.text_input(
        "Connection String",
        placeholder="postgresql://user:pass@localhost/db",
        type="password"
    )
    sql_query = st.text_area("SQL Query", placeholder="SELECT * FROM table LIMIT 1000")
    
    if st.button("🔗 Connect & Extract"):
        if connection_string and sql_query:
            with st.spinner("Connecting to database..."):
                result = connect_sql_database(connection_string, sql_query)
                if result.get("success"):
                    st.success("Data extracted successfully!")
                else:
                    st.error(f"Extraction failed: {result.get('error', 'Unknown error')}")
        else:
            st.error("Please provide both connection string and SQL query")

def render_analytics_page():
    """Render the analytics and monitoring page."""
    st.header("📊 Analytics & Monitoring")
    
    # Query analytics
    st.subheader("🔍 Query Analytics")
    
    # Mock data for demonstration
    query_data = {
        "total_queries": 1250,
        "successful_queries": 1180,
        "failed_queries": 70,
        "average_response_time_ms": 2450,
        "cache_hit_rate": 0.78
    }
    
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        st.metric("Total Queries", query_data["total_queries"])
    
    with col2:
        st.metric("Success Rate", f"{query_data['successful_queries']/query_data['total_queries']*100:.1f}%")
    
    with col3:
        st.metric("Avg Response Time", f"{query_data['average_response_time_ms']}ms")
    
    with col4:
        st.metric("Cache Hit Rate", f"{query_data['cache_hit_rate']*100:.1f}%")
    
    with col5:
        st.metric("Failed Queries", query_data["failed_queries"])
    
    # Charts
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📈 Queries by Hour")
        # Mock data
        hours = list(range(24))
        query_counts = [45, 32, 28, 15, 8, 12, 25, 45, 67, 89, 95, 87, 76, 65, 78, 89, 95, 87, 76, 65, 54, 43, 38, 42]
        
        df_hourly = pd.DataFrame({
            'Hour': hours,
            'Queries': query_counts
        })
        
        fig_hourly = px.line(df_hourly, x='Hour', y='Queries', title='Query Volume by Hour')
        st.plotly_chart(fig_hourly, use_container_width=True)
    
    with col2:
        st.subheader("📊 Document Types")
        # Mock data
        doc_types = ['PDF', 'Website', 'SQL', 'CSV', 'TXT']
        doc_counts = [45, 32, 28, 15, 8]
        
        df_docs = pd.DataFrame({
            'Type': doc_types,
            'Count': doc_counts
        })
        
        fig_docs = px.pie(df_docs, values='Count', names='Type', title='Documents by Type')
        st.plotly_chart(fig_docs, use_container_width=True)

def render_settings_page():
    """Render the settings page."""
    st.header("⚙️ Settings")
    
    st.subheader("🔧 Application Configuration")
    
    # Display current configuration
    config = make_api_request("/config")
    
    if config.get("success"):
        st.json(config)
    else:
        st.error("Failed to load configuration")
    
    st.subheader("🔐 Authentication")
    st.info("Authentication settings to be implemented")
    
    st.subheader("📊 Monitoring")
    st.info("Monitoring settings to be implemented")

# =============================================================================
# Main Application Logic
# =============================================================================

def process_query(query_text: str, top_k: int, use_cache: bool):
    """Process a user query through the RAG pipeline."""
    # Add user message to chat history
    st.session_state.chat_history.append({
        "role": "user",
        "content": query_text,
        "timestamp": datetime.now()
    })
    
    # Send query to backend
    with st.spinner("🤔 Thinking..."):
        response = send_query(query_text, top_k, use_cache)
    
    if response.get("success"):
        # Add assistant response to chat history
        st.session_state.chat_history.append({
            "role": "assistant",
            "content": response.get("data", {}).get("response_text", "No response received"),
            "sources": response.get("data", {}).get("retrieved_chunks", []),
            "timestamp": datetime.now()
        })
        
        # Rerun to update the chat display
        st.rerun()
    else:
        st.error(f"Query failed: {response.get('error', 'Unknown error')}")

def main():
    """Main application function."""
    # Initialize session state
    init_session_state()
    
    # Render header
    render_header()
    
    # Render sidebar and get current page
    current_page = render_sidebar()
    
    # Render page content based on selection
    if current_page == "Chat":
        render_chat_interface()
    elif current_page == "Documents":
        render_documents_page()
    elif current_page == "Upload":
        render_upload_page()
    elif current_page == "Analytics":
        render_analytics_page()
    elif current_page == "Settings":
        render_settings_page()
    
    # Footer
    st.markdown("---")
    st.markdown(
        "<p style='text-align: center; color: #666;'>Built with ❤️ using Streamlit and FastAPI</p>",
        unsafe_allow_html=True
    )

if __name__ == "__main__":
    main()
