# =============================================================================
# RAG Assistant Monitoring Dashboard
# =============================================================================

import streamlit as st
import requests
import json
import time
from datetime import datetime, timedelta
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from typing import List, Dict, Any
import os

# =============================================================================
# Configuration
# =============================================================================

# Page configuration
st.set_page_config(
    page_title="RAG Assistant - Monitoring Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for monitoring dashboard
st.markdown("""
<style>
    .metric-card {
        background-color: #f8f9fa;
        border-radius: 0.5rem;
        padding: 1rem;
        margin: 0.5rem 0;
        border: 1px solid #dee2e6;
    }
    .status-healthy {
        color: #28a745;
        font-weight: bold;
    }
    .status-warning {
        color: #ffc107;
        font-weight: bold;
    }
    .status-error {
        color: #dc3545;
        font-weight: bold;
    }
    .metric-value {
        font-size: 2rem;
        font-weight: bold;
        color: #1f77b4;
    }
    .metric-label {
        font-size: 0.9rem;
        color: #666;
        text-transform: uppercase;
    }
</style>
""", unsafe_allow_html=True)

# =============================================================================
# Constants
# =============================================================================

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")
REFRESH_INTERVAL = 30  # seconds

# =============================================================================
# Session State Management
# =============================================================================

def init_session_state():
    """Initialize session state variables."""
    if "last_refresh" not in st.session_state:
        st.session_state.last_refresh = None
    
    if "system_metrics" not in st.session_state:
        st.session_state.system_metrics = {}
    
    if "query_analytics" not in st.session_state:
        st.session_state.query_analytics = {}
    
    if "performance_metrics" not in st.session_state:
        st.session_state.performance_metrics = {}
    
    if "error_logs" not in st.session_state:
        st.session_state.error_logs = []

# =============================================================================
# API Client Functions
# =============================================================================

def make_api_request(endpoint: str, method: str = "GET", data: Dict = None) -> Dict:
    """Make API request to backend."""
    try:
        url = f"{BACKEND_URL}{endpoint}"
        
        if method.upper() == "GET":
            response = requests.get(url)
        elif method.upper() == "POST":
            response = requests.post(url, json=data)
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

def get_rag_metrics() -> Dict:
    """Get RAG-specific metrics."""
    return make_api_request("/metrics/rag")

def get_prometheus_metrics() -> str:
    """Get raw Prometheus metrics."""
    try:
        response = requests.get(f"{BACKEND_URL}/metrics")
        return response.text
    except:
        return ""

def get_query_analytics() -> Dict:
    """Get query analytics data."""
    return make_api_request("/api/v1/analytics/queries")

def get_document_analytics() -> Dict:
    """Get document analytics data."""
    return make_api_request("/api/v1/analytics/documents")

def get_system_metrics() -> Dict:
    """Get system performance metrics."""
    return make_api_request("/api/v1/analytics/system")

# =============================================================================
# Data Processing Functions
# =============================================================================

def parse_prometheus_metrics(metrics_text: str) -> Dict:
    """Parse Prometheus metrics text into structured data."""
    metrics = {}
    
    for line in metrics_text.split('\n'):
        if line.startswith('#') or not line.strip():
            continue
        
        try:
            if ' ' in line:
                metric_name, value = line.rsplit(' ', 1)
                if '{' in metric_name:
                    # Handle labeled metrics
                    base_name, labels = metric_name.split('{', 1)
                    labels = labels.rstrip('}').split(',')
                    label_dict = {}
                    for label in labels:
                        if '=' in label:
                            k, v = label.split('=', 1)
                            label_dict[k.strip()] = v.strip().strip('"')
                    
                    if base_name not in metrics:
                        metrics[base_name] = []
                    metrics[base_name].append({
                        'value': float(value),
                        'labels': label_dict
                    })
                else:
                    metrics[metric_name] = float(value)
        except:
            continue
    
    return metrics

def generate_mock_data():
    """Generate mock data for demonstration purposes."""
    # Mock system metrics
    st.session_state.system_metrics = {
        'cpu_usage': 45.2,
        'memory_usage_mb': 2048,
        'disk_usage_percent': 67.8,
        'network_io_mbps': 125.5,
        'active_connections': 23,
        'uptime_hours': 168.5
    }
    
    # Mock query analytics
    st.session_state.query_analytics = {
        'total_queries': 1250,
        'successful_queries': 1180,
        'failed_queries': 70,
        'average_response_time_ms': 2450,
        'cache_hit_rate': 0.78,
        'queries_by_hour': [45, 32, 28, 15, 8, 12, 25, 45, 67, 89, 95, 87, 76, 65, 78, 89, 95, 87, 76, 65, 54, 43, 38, 42],
        'queries_by_model': {'gpt-4': 650, 'claude-3': 450, 'gpt-3.5': 150}
    }
    
    # Mock performance metrics
    st.session_state.performance_metrics = {
        'vector_search_latency_ms': 45.2,
        'llm_response_latency_ms': 2340.8,
        'document_processing_time_sec': 12.5,
        'embedding_generation_time_ms': 125.3
    }

# =============================================================================
# UI Components
# =============================================================================

def render_header():
    """Render the monitoring dashboard header."""
    st.markdown('<h1 class="main-header">📊 RAG Assistant Monitoring Dashboard</h1>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Real-time System Monitoring & Analytics</p>', unsafe_allow_html=True)

def render_sidebar():
    """Render the sidebar with controls and quick stats."""
    with st.sidebar:
        st.header("🎛️ Dashboard Controls")
        
        # Auto-refresh toggle
        auto_refresh = st.checkbox("🔄 Auto-refresh", value=True)
        
        if auto_refresh:
            refresh_interval = st.slider("Refresh Interval (seconds)", 10, 300, 30)
            st.info(f"Auto-refreshing every {refresh_interval} seconds")
        
        # Manual refresh
        if st.button("🔄 Refresh Now", type="primary"):
            refresh_all_data()
        
        # Last refresh info
        if st.session_state.last_refresh:
            st.info(f"Last refresh: {st.session_state.last_refresh.strftime('%H:%M:%S')}")
        
        st.header("📈 Quick Stats")
        
        # System health indicator
        if st.session_state.system_metrics:
            metrics = st.session_state.system_metrics
            
            # CPU Usage
            cpu_color = "green" if metrics.get('cpu_usage', 0) < 70 else "orange" if metrics.get('cpu_usage', 0) < 90 else "red"
            st.metric("CPU Usage", f"{metrics.get('cpu_usage', 0):.1f}%", delta=None, delta_color="normal")
            
            # Memory Usage
            mem_usage = metrics.get('memory_usage_mb', 0)
            mem_color = "green" if mem_usage < 4096 else "orange" if mem_usage < 8192 else "red"
            st.metric("Memory Usage", f"{mem_usage/1024:.1f} GB", delta=None, delta_color="normal")
            
            # Active Connections
            st.metric("Active Connections", metrics.get('active_connections', 0))
            
            # Uptime
            uptime = metrics.get('uptime_hours', 0)
            st.metric("Uptime", f"{uptime:.1f} hours")

def render_system_overview():
    """Render the system overview section."""
    st.header("🏥 System Health Overview")
    
    # Get system health
    health_data = get_system_health()
    
    if health_data.get("success"):
        health = health_data
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            overall_status = health.get('status', 'unknown')
            status_color = "green" if overall_status == 'healthy' else "orange" if overall_status == 'warning' else "red"
            st.metric("Overall Status", overall_status.upper(), delta=None, delta_color="normal")
        
        with col2:
            services = health.get('services', {})
            healthy_services = sum(1 for s in services.values() if isinstance(s, dict) and s.get('status') == 'healthy')
            total_services = len(services)
            st.metric("Healthy Services", f"{healthy_services}/{total_services}")
        
        with col3:
            version = health.get('version', 'Unknown')
            st.metric("Version", version)
        
        with col4:
            timestamp = health.get('timestamp', 0)
            if timestamp:
                dt = datetime.fromtimestamp(timestamp)
                st.metric("Last Update", dt.strftime('%H:%M:%S'))
        
        # Service status details
        st.subheader("🔧 Service Status")
        service_cols = st.columns(3)
        
        for i, (service_name, service_status) in enumerate(services.items()):
            col_idx = i % 3
            with service_cols[col_idx]:
                if isinstance(service_status, dict):
                    status = service_status.get('status', 'unknown')
                    response_time = service_status.get('response_time_ms', 0)
                    
                    if status == 'healthy':
                        st.success(f"✅ {service_name}")
                        st.metric("Response Time", f"{response_time}ms")
                    elif status == 'warning':
                        st.warning(f"⚠️ {service_name}")
                        st.metric("Response Time", f"{response_time}ms")
                    else:
                        st.error(f"❌ {service_name}")
                        st.metric("Response Time", f"{response_time}ms")
                else:
                    st.info(f"ℹ️ {service_name}: {service_status}")
    else:
        st.error("Failed to load system health data")
        # Use mock data for demonstration
        generate_mock_data()

def render_performance_metrics():
    """Render performance metrics section."""
    st.header("⚡ Performance Metrics")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📊 System Performance")
        
        if st.session_state.system_metrics:
            metrics = st.session_state.system_metrics
            
            # CPU and Memory
            fig_system = make_subplots(
                rows=2, cols=2,
                subplot_titles=('CPU Usage (%)', 'Memory Usage (GB)', 'Disk Usage (%)', 'Network I/O (Mbps)'),
                specs=[[{"secondary_y": False}, {"secondary_y": False}],
                       [{"secondary_y": False}, {"secondary_y": False}]]
            )
            
            # CPU Usage
            fig_system.add_trace(
                go.Indicator(
                    mode="gauge+number",
                    value=metrics.get('cpu_usage', 0),
                    title={'text': "CPU Usage (%)"},
                    gauge={'axis': {'range': [None, 100]},
                           'bar': {'color': "darkblue"},
                           'steps': [{'range': [0, 50], 'color': "lightgray"},
                                    {'range': [50, 80], 'color': "yellow"},
                                    {'range': [80, 100], 'color': "red"}]}
                ),
                row=1, col=1
            )
            
            # Memory Usage
            fig_system.add_trace(
                go.Indicator(
                    mode="gauge+number",
                    value=metrics.get('memory_usage_mb', 0) / 1024,
                    title={'text': "Memory (GB)"},
                    gauge={'axis': {'range': [None, 16]},
                           'bar': {'color': "darkgreen"},
                           'steps': [{'range': [0, 8], 'color': "lightgray"},
                                    {'range': [8, 12], 'color': "yellow"},
                                    {'range': [12, 16], 'color': "red"}]}
                ),
                row=1, col=2
            )
            
            # Disk Usage
            fig_system.add_trace(
                go.Indicator(
                    mode="gauge+number",
                    value=metrics.get('disk_usage_percent', 0),
                    title={'text': "Disk Usage (%)"},
                    gauge={'axis': {'range': [None, 100]},
                           'bar': {'color': "darkred"},
                           'steps': [{'range': [0, 70], 'color': "lightgray"},
                                    {'range': [70, 90], 'color': "yellow"},
                                    {'range': [90, 100], 'color': "red"}]}
                ),
                row=2, col=1
            )
            
            # Network I/O
            fig_system.add_trace(
                go.Indicator(
                    mode="gauge+number",
                    value=metrics.get('network_io_mbps', 0),
                    title={'text': "Network I/O (Mbps)"},
                    gauge={'axis': {'range': [None, 200]},
                           'bar': {'color': "darkorange"},
                           'steps': [{'range': [0, 100], 'color': "lightgray"},
                                    {'range': [100, 150], 'color': "yellow"},
                                    {'range': [150, 200], 'color': "red"}]}
                ),
                row=2, col=2
            )
            
            fig_system.update_layout(height=600, showlegend=False)
            st.plotly_chart(fig_system, use_container_width=True)
    
    with col2:
        st.subheader("🚀 RAG Performance")
        
        if st.session_state.performance_metrics:
            perf_metrics = st.session_state.performance_metrics
            
            # Performance metrics as cards
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">Vector Search Latency</div>
                <div class="metric-value">{perf_metrics.get('vector_search_latency_ms', 0):.1f}ms</div>
            </div>
            """, unsafe_allow_html=True)
            
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">LLM Response Time</div>
                <div class="metric-value">{perf_metrics.get('llm_response_latency_ms', 0):.1f}ms</div>
            </div>
            """, unsafe_allow_html=True)
            
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">Document Processing</div>
                <div class="metric-value">{perf_metrics.get('document_processing_time_sec', 0):.1f}s</div>
            </div>
            """, unsafe_allow_html=True)
            
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">Embedding Generation</div>
                <div class="metric-value">{perf_metrics.get('embedding_generation_time_ms', 0):.1f}ms</div>
            </div>
            """, unsafe_allow_html=True)

def render_query_analytics():
    """Render query analytics section."""
    st.header("🔍 Query Analytics")
    
    if st.session_state.query_analytics:
        analytics = st.session_state.query_analytics
        
        # Key metrics
        col1, col2, col3, col4, col5 = st.columns(5)
        
        with col1:
            st.metric("Total Queries", analytics['total_queries'])
        
        with col2:
            success_rate = (analytics['successful_queries'] / analytics['total_queries']) * 100
            st.metric("Success Rate", f"{success_rate:.1f}%")
        
        with col3:
            st.metric("Avg Response Time", f"{analytics['average_response_time_ms']}ms")
        
        with col4:
            cache_hit_rate = analytics['cache_hit_rate'] * 100
            st.metric("Cache Hit Rate", f"{cache_hit_rate:.1f}%")
        
        with col5:
            st.metric("Failed Queries", analytics['failed_queries'])
        
        # Charts
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("📈 Query Volume by Hour")
            hours = list(range(24))
            query_counts = analytics['queries_by_hour']
            
            df_hourly = pd.DataFrame({
                'Hour': hours,
                'Queries': query_counts
            })
            
            fig_hourly = px.line(df_hourly, x='Hour', y='Queries', 
                               title='Query Volume by Hour',
                               markers=True)
            fig_hourly.update_layout(xaxis_title="Hour of Day", yaxis_title="Number of Queries")
            st.plotly_chart(fig_hourly, use_container_width=True)
        
        with col2:
            st.subheader("🤖 Queries by Model")
            model_data = analytics['queries_by_model']
            
            fig_model = px.pie(values=list(model_data.values()), 
                             names=list(model_data.keys()),
                             title='Query Distribution by LLM Model')
            st.plotly_chart(fig_model, use_container_width=True)

def render_vector_store_metrics():
    """Render vector store metrics section."""
    st.header("🗄️ Vector Store Metrics")
    
    # Get vector store status
    vs_status = make_api_request("/api/v1/vector-store/status")
    
    if vs_status.get("success"):
        status = vs_status.get("data", {})
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            store_type = status.get('store_type', 'Unknown')
            st.metric("Store Type", store_type)
        
        with col2:
            total_vectors = status.get('total_vectors', 0)
            st.metric("Total Vectors", total_vectors)
        
        with col3:
            index_size = status.get('index_size_mb', 0)
            st.metric("Index Size", f"{index_size:.1f} MB")
        
        with col4:
            health = status.get('health_status', 'Unknown')
            st.metric("Health Status", health)
        
        # Vector store performance
        st.subheader("📊 Vector Store Performance")
        
        # Mock performance data
        performance_data = {
            'Search Latency (ms)': [45, 52, 38, 67, 41, 58, 49, 63, 44, 51],
            'Index Update Time (s)': [2.1, 2.8, 1.9, 3.2, 2.3, 2.7, 2.0, 2.9, 2.2, 2.6],
            'Memory Usage (MB)': [512, 518, 510, 525, 515, 520, 508, 522, 513, 519]
        }
        
        df_perf = pd.DataFrame(performance_data)
        
        fig_perf = px.line(df_perf, title='Vector Store Performance Over Time')
        fig_perf.update_layout(xaxis_title="Time", yaxis_title="Value")
        st.plotly_chart(fig_perf, use_container_width=True)
    
    else:
        st.error("Failed to load vector store metrics")
        st.info("Vector store metrics will be displayed here when available")

def render_error_logs():
    """Render error logs section."""
    st.header("🚨 Error Logs & Alerts")
    
    # Mock error logs
    error_logs = [
        {"timestamp": "2024-01-15 14:30:22", "level": "ERROR", "message": "Failed to process PDF document", "service": "document_processor"},
        {"timestamp": "2024-01-15 14:25:15", "level": "WARNING", "message": "High memory usage detected", "service": "system_monitor"},
        {"timestamp": "2024-01-15 14:20:08", "level": "ERROR", "message": "Vector store connection timeout", "service": "vector_store"},
        {"timestamp": "2024-01-15 14:15:33", "level": "WARNING", "message": "Cache hit rate below threshold", "service": "cache_service"},
        {"timestamp": "2024-01-15 14:10:17", "level": "ERROR", "message": "LLM API rate limit exceeded", "service": "llm_service"}
    ]
    
    # Filter options
    col1, col2, col3 = st.columns(3)
    
    with col1:
        log_level = st.selectbox("Log Level", ["ALL", "ERROR", "WARNING", "INFO"])
    
    with col2:
        service_filter = st.selectbox("Service", ["ALL", "document_processor", "system_monitor", "vector_store", "cache_service", "llm_service"])
    
    with col3:
        time_range = st.selectbox("Time Range", ["Last Hour", "Last 24 Hours", "Last Week", "All Time"])
    
    # Display filtered logs
    filtered_logs = error_logs
    
    if log_level != "ALL":
        filtered_logs = [log for log in filtered_logs if log["level"] == log_level]
    
    if service_filter != "ALL":
        filtered_logs = [log for log in filtered_logs if log["service"] == service_filter]
    
    # Display logs
    for log in filtered_logs:
        level_color = {
            "ERROR": "red",
            "WARNING": "orange",
            "INFO": "blue"
        }.get(log["level"], "gray")
        
        st.markdown(f"""
        <div style="border-left: 4px solid {level_color}; padding-left: 1rem; margin: 0.5rem 0;">
            <strong>{log['timestamp']}</strong> [{log['level']}] - {log['service']}
            <br>{log['message']}
        </div>
        """, unsafe_allow_html=True)

def render_prometheus_metrics():
    """Render raw Prometheus metrics."""
    st.header("📊 Raw Metrics (Prometheus)")
    
    # Get raw metrics
    metrics_text = get_prometheus_metrics()
    
    if metrics_text:
        # Parse metrics
        parsed_metrics = parse_prometheus_metrics(metrics_text)
        
        # Display parsed metrics
        st.subheader("📈 Parsed Metrics")
        
        for metric_name, metric_value in parsed_metrics.items():
            if isinstance(metric_value, list):
                # Labeled metric
                st.write(f"**{metric_name}:**")
                for item in metric_value:
                    st.write(f"  - {item['labels']}: {item['value']}")
            else:
                # Simple metric
                st.write(f"**{metric_name}:** {metric_value}")
        
        # Raw metrics view
        with st.expander("🔍 Raw Metrics Text"):
            st.code(metrics_text, language="text")
    else:
        st.error("Failed to load Prometheus metrics")
        st.info("Raw metrics will be displayed here when available")

# =============================================================================
# Utility Functions
# =============================================================================

def refresh_all_data():
    """Refresh all monitoring data."""
    st.session_state.last_refresh = datetime.now()
    
    # Refresh system health
    health_data = get_system_health()
    if health_data.get("success"):
        st.session_state.system_health = health_data
    
    # Refresh RAG metrics
    rag_metrics = get_rag_metrics()
    if rag_metrics.get("success"):
        st.session_state.rag_metrics = rag_metrics
    
    # Generate mock data for demonstration
    generate_mock_data()
    
    st.success("Data refreshed successfully!")

# =============================================================================
# Main Application Logic
# =============================================================================

def main():
    """Main monitoring dashboard function."""
    # Initialize session state
    init_session_state()
    
    # Render header
    render_header()
    
    # Render sidebar
    render_sidebar()
    
    # Main content tabs
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "🏥 System Health", 
        "⚡ Performance", 
        "🔍 Analytics", 
        "🗄️ Vector Store", 
        "🚨 Logs & Alerts"
    ])
    
    with tab1:
        render_system_overview()
    
    with tab2:
        render_performance_metrics()
    
    with tab3:
        render_query_analytics()
    
    with tab4:
        render_vector_store_metrics()
    
    with tab5:
        render_error_logs()
    
    # Prometheus metrics at the bottom
    st.header("📊 System Metrics")
    render_prometheus_metrics()
    
    # Footer
    st.markdown("---")
    st.markdown(
        "<p style='text-align: center; color: #666;'>RAG Assistant Monitoring Dashboard | Built with Streamlit</p>",
        unsafe_allow_html=True
    )

if __name__ == "__main__":
    main()
