#!/usr/bin/env python3
# =============================================================================
# RAG Assistant Setup Script
# =============================================================================

import os
import sys
import subprocess
import shutil
from pathlib import Path

def print_banner():
    """Print the project banner."""
    print("""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    🤖 RAG Assistant Setup Script                           ║
║                                                                              ║
║  A production-ready Retrieval-Augmented Generation (RAG) system            ║
║  with multi-source document ingestion, vector search, and LLM integration  ║
║                                                                              ║
╚══════════════════════════════════════════════════════════════════════════════╝
    """)

def check_requirements():
    """Check if required tools are installed."""
    print("🔍 Checking system requirements...")
    
    requirements = {
        'python': 'python3',
        'pip': 'pip3',
        'docker': 'docker',
        'docker-compose': 'docker-compose'
    }
    
    missing = []
    
    for tool, command in requirements.items():
        if shutil.which(command):
            print(f"✅ {tool.capitalize()}: Found")
        else:
            print(f"❌ {tool.capitalize()}: Not found")
            missing.append(tool)
    
    if missing:
        print(f"\n❌ Missing required tools: {', '.join(missing)}")
        print("Please install the missing tools before continuing.")
        return False
    
    print("✅ All requirements satisfied!")
    return True

def create_directories():
    """Create necessary directories."""
    print("\n📁 Creating project directories...")
    
    directories = [
        'data',
        'uploads',
        'logs',
        'data/faiss_index',
        'data/documents',
        'data/cache'
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
        print(f"✅ Created: {directory}")

def setup_environment():
    """Setup environment configuration."""
    print("\n⚙️ Setting up environment configuration...")
    
    env_file = Path('.env')
    env_example = Path('env.example')
    
    if not env_file.exists() and env_example.exists():
        shutil.copy(env_example, env_file)
        print("✅ Created .env file from template")
        print("⚠️  Please edit .env file with your API keys and configuration")
    elif env_file.exists():
        print("✅ .env file already exists")
    else:
        print("❌ No environment template found")

def install_dependencies():
    """Install Python dependencies."""
    print("\n📦 Installing Python dependencies...")
    
    # Install backend dependencies
    print("Installing backend dependencies...")
    try:
        subprocess.run([sys.executable, '-m', 'pip', 'install', '-r', 'backend/requirements.txt'], 
                      check=True, capture_output=True)
        print("✅ Backend dependencies installed")
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install backend dependencies: {e}")
        return False
    
    # Install frontend dependencies
    print("Installing frontend dependencies...")
    try:
        subprocess.run([sys.executable, '-m', 'pip', 'install', '-r', 'frontend/requirements.txt'], 
                      check=True, capture_output=True)
        print("✅ Frontend dependencies installed")
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install frontend dependencies: {e}")
        return False
    
    return True

def setup_database():
    """Setup database."""
    print("\n🗄️ Setting up database...")
    
    # Check if Docker is running
    try:
        subprocess.run(['docker', 'info'], check=True, capture_output=True)
        print("✅ Docker is running")
    except subprocess.CalledProcessError:
        print("❌ Docker is not running. Please start Docker and try again.")
        return False
    
    # Start database services
    print("Starting database services...")
    try:
        subprocess.run(['docker-compose', '-f', 'infrastructure/docker-compose.yml', 'up', '-d', 'postgres', 'redis'], 
                      check=True, capture_output=True)
        print("✅ Database services started")
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to start database services: {e}")
        return False
    
    return True

def run_tests():
    """Run project tests."""
    print("\n🧪 Running tests...")
    
    # Run backend tests
    print("Running backend tests...")
    try:
        subprocess.run([sys.executable, '-m', 'pytest', 'backend/tests/'], 
                      check=True, capture_output=True)
        print("✅ Backend tests passed")
    except subprocess.CalledProcessError:
        print("⚠️  Backend tests failed (this is expected for initial setup)")
    
    # Run frontend tests
    print("Running frontend tests...")
    try:
        subprocess.run([sys.executable, '-m', 'pytest', 'frontend/tests/'], 
                      check=True, capture_output=True)
        print("✅ Frontend tests passed")
    except subprocess.CalledProcessError:
        print("⚠️  Frontend tests failed (this is expected for initial setup)")

def print_next_steps():
    """Print next steps for the user."""
    print("""
╔══════════════════════════════════════════════════════════════════════════════╗
║                              🎉 Setup Complete!                            ║
╚══════════════════════════════════════════════════════════════════════════════╝

🚀 Next Steps:

1. 🔑 Configure API Keys:
   - Edit the .env file with your OpenAI, Anthropic, and Pinecone API keys
   - Update other configuration values as needed

2. 🐳 Start Services:
   ```bash
   docker-compose -f infrastructure/docker-compose.yml up -d
   ```

3. 🌐 Access Applications:
   - Frontend: http://localhost:8501
   - Backend API: http://localhost:8000
   - API Docs: http://localhost:8000/docs
   - Monitoring: http://localhost:8502

4. 📚 Upload Documents:
   - Go to the Upload page in the Streamlit interface
   - Upload PDFs, crawl websites, or connect to SQL databases
   - Start chatting with your knowledge base!

5. 🔧 Development:
   - Backend code: backend/app/
   - Frontend code: frontend/
   - Infrastructure: infrastructure/

📖 Documentation:
   - README.md: Project overview and setup instructions
   - API documentation: http://localhost:8000/docs

🐛 Troubleshooting:
   - Check logs: docker-compose logs
   - Restart services: docker-compose restart
   - Reset database: docker-compose down -v && docker-compose up -d

Happy RAG-ing! 🤖✨
    """)

def main():
    """Main setup function."""
    print_banner()
    
    # Check requirements
    if not check_requirements():
        sys.exit(1)
    
    # Create directories
    create_directories()
    
    # Setup environment
    setup_environment()
    
    # Install dependencies
    if not install_dependencies():
        print("❌ Failed to install dependencies")
        sys.exit(1)
    
    # Setup database
    if not setup_database():
        print("❌ Failed to setup database")
        sys.exit(1)
    
    # Run tests
    run_tests()
    
    # Print next steps
    print_next_steps()

if __name__ == "__main__":
    main()
