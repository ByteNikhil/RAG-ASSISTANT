# 🚀 RAG-based Knowledge Assistant

A production-ready Retrieval-Augmented Generation (RAG) system that can ingest documents from multiple sources (PDFs, websites, SQL databases) and provide intelligent responses using vector search and LLMs.

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Frontend      │    │    Backend      │    │  Vector Store   │
│   (Streamlit)   │◄──►│   (FastAPI)     │◄──►│   (FAISS/      │
│                 │    │                 │    │   Pinecone)     │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │
                                ▼
                       ┌─────────────────┐
                       │     Kafka      │
                       │   (Streaming   │
                       │    Updates)    │
                       └─────────────────┘
```

## ✨ Features

### Core RAG Pipeline
- **Multi-source Ingestion**: PDFs, websites, SQL databases, CSV files
- **Vector Embeddings**: FAISS (local) + Pinecone (production) support
- **Smart Retrieval**: Hybrid search with BM25 + embeddings
- **LLM Integration**: OpenAI, Anthropic, or local models
- **Context Highlighting**: Show retrieved passages before responses

### Advanced Features
- **Authentication**: JWT-based user management
- **Real-time Updates**: Kafka streaming for live document ingestion
- **Incremental Learning**: Update vector store without restarts
- **Multi-modal Support**: OCR for image-based PDFs
- **Monitoring Dashboard**: Query analytics, latency tracking, cache performance
- **Query Caching**: Redis-based caching to reduce redundant calls

### Production Ready
- **Async Processing**: Non-blocking document ingestion
- **Error Handling**: Comprehensive error handling and logging
- **Environment Config**: Secure configuration management
- **Docker Support**: Easy local development and deployment
- **API Documentation**: Auto-generated OpenAPI docs

## 🚀 Quick Start

### Prerequisites
- Python 3.9+
- Docker & Docker Compose
- OpenAI API key (or other LLM provider)

### 1. Clone & Setup
```bash
git clone <your-repo>
cd rag-assistant
cp .env.example .env
# Edit .env with your API keys
```

### 2. Start Services
```bash
docker-compose up -d
```

### 3. Access Applications
- **Frontend**: http://localhost:8501
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **Monitoring**: http://localhost:8502

### 4. Upload Documents
- Go to the Streamlit interface
- Select data source type (PDF, website, SQL)
- Upload or configure your data source
- Start chatting!

## 📁 Project Structure

```
rag-assistant/
├── backend/                 # FastAPI backend
│   ├── app/
│   │   ├── api/            # API endpoints
│   │   ├── core/           # Configuration, security
│   │   ├── models/         # Pydantic models
│   │   ├── services/       # Business logic
│   │   └── utils/          # Utilities
│   ├── requirements.txt
│   └── main.py
├── frontend/                # Streamlit frontend
│   ├── pages/              # Streamlit pages
│   ├── components/         # Reusable components
│   └── main.py
├── infrastructure/          # Docker & deployment
│   ├── docker-compose.yml
│   └── Dockerfile
├── tests/                   # Test suite
├── .env.example            # Environment template
└── README.md
```

## 🔧 Configuration

### Environment Variables
```bash
# LLM Configuration
OPENAI_API_KEY=your_openai_key
ANTHROPIC_API_KEY=your_anthropic_key

# Vector Store
PINECONE_API_KEY=your_pinecone_key
PINECONE_ENVIRONMENT=your_environment

# Database
DATABASE_URL=postgresql://user:pass@localhost/db

# Security
SECRET_KEY=your_secret_key
JWT_ALGORITHM=HS256

# Kafka
KAFKA_BOOTSTRAP_SERVERS=localhost:9092
```

## 🧪 Testing

```bash
# Run backend tests
cd backend
pytest

# Run frontend tests
cd frontend
pytest

# Run integration tests
docker-compose -f docker-compose.test.yml up
```

## 📊 Monitoring & Observability

- **Query Analytics**: Track user queries and response quality
- **Performance Metrics**: Latency, throughput, cache hit rates
- **Error Tracking**: Comprehensive error logging and alerting
- **Resource Usage**: Monitor vector store and LLM API usage

## 🚀 Deployment

### Local Development
```bash
docker-compose up -d
```

### Production
```bash
# Build and push images
docker build -t rag-assistant:latest .

# Deploy with Kubernetes or Docker Swarm
kubectl apply -f k8s/
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📄 License

MIT License - see LICENSE file for details

## 🆘 Support

- **Issues**: GitHub Issues
- **Documentation**: [Wiki](link-to-wiki)
- **Discussions**: GitHub Discussions

---

Built with ❤️ using FastAPI, Streamlit, LangChain, and modern AI/ML technologies.
