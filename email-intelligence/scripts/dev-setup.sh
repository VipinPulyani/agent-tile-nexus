#!/bin/bash

# AI Email Intelligence System - Development Setup Script

set -e

echo "🛠️ Setting up development environment..."

# Check Python version
if ! python3 --version | grep -q "Python 3.1[1-9]"; then
    echo "❌ Python 3.11+ is required for development"
    exit 1
fi

# Check Node.js version
if ! node --version | grep -q "v1[8-9]"; then
    echo "❌ Node.js 18+ is required for development"
    exit 1
fi

# Setup backend
echo "🐍 Setting up Python backend..."
cd backend

# Create virtual environment
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "✅ Created Python virtual environment"
fi

# Activate virtual environment
source venv/bin/activate

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt
echo "✅ Installed Python dependencies"

# Create .env file for backend
if [ ! -f ".env" ]; then
    cp ../.env.example .env
    echo "✅ Created backend .env file"
fi

cd ..

# Setup frontend
echo "⚛️ Setting up React frontend..."
cd frontend

# Install dependencies
npm install
echo "✅ Installed Node.js dependencies"

cd ..

# Setup database (PostgreSQL with Docker)
echo "🗄️ Setting up development database..."
if ! docker ps | grep -q postgres; then
    docker run -d \
        --name email_intelligence_dev_db \
        -e POSTGRES_DB=email_intelligence \
        -e POSTGRES_USER=postgres \
        -e POSTGRES_PASSWORD=password \
        -p 5432:5432 \
        postgres:15-alpine
    
    # Wait for PostgreSQL to start
    sleep 10
    
    # Initialize database schema
    docker exec -i email_intelligence_dev_db psql -U postgres -d email_intelligence < backend/config/schema.sql
    
    echo "✅ PostgreSQL database ready"
else
    echo "✅ PostgreSQL database already running"
fi

# Setup Ollama (local LLM)
echo "🤖 Setting up Ollama for local AI..."
if ! command -v ollama &> /dev/null; then
    echo "📦 Installing Ollama..."
    curl -fsSL https://ollama.ai/install.sh | sh
fi

# Start Ollama service
if ! pgrep -x "ollama" > /dev/null; then
    echo "🚀 Starting Ollama service..."
    ollama serve &
    sleep 5
fi

# Pull AI model
if ! ollama list | grep -q "mistral:instruct"; then
    echo "📥 Downloading Mistral model (this may take a few minutes)..."
    ollama pull mistral:instruct
fi

echo "✅ Ollama ready with Mistral model"

# Create development scripts
echo "📝 Creating development scripts..."

# Backend dev script
cat > scripts/dev-backend.sh << 'EOF'
#!/bin/bash
cd backend
source venv/bin/activate
export PYTHONPATH=$PWD
uvicorn main:app --reload --host 0.0.0.0 --port 8000
EOF

# Frontend dev script
cat > scripts/dev-frontend.sh << 'EOF'
#!/bin/bash
cd frontend
npm start
EOF

# Make scripts executable
chmod +x scripts/dev-backend.sh
chmod +x scripts/dev-frontend.sh

echo ""
echo "🎉 Development environment ready!"
echo ""
echo "🚀 To start development:"
echo ""
echo "Terminal 1 - Backend API:"
echo "  ./scripts/dev-backend.sh"
echo ""
echo "Terminal 2 - Frontend:"
echo "  ./scripts/dev-frontend.sh"
echo ""
echo "Terminal 3 - Ollama (if not running):"
echo "  ollama serve"
echo ""
echo "📋 Development URLs:"
echo "  Frontend: http://localhost:3000"
echo "  Backend API: http://localhost:8000"
echo "  API Docs: http://localhost:8000/docs"
echo "  Database: postgresql://postgres:password@localhost:5432/email_intelligence"
echo ""
echo "🔧 Useful commands:"
echo "  Backend tests: cd backend && pytest"
echo "  Frontend tests: cd frontend && npm test"
echo "  Database reset: docker restart email_intelligence_dev_db"
echo "  View logs: docker logs email_intelligence_dev_db"
echo ""
echo "📖 See README.md for more development information"