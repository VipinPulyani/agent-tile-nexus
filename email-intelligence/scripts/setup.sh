#!/bin/bash

# AI Email Intelligence System - Setup Script

set -e

echo "🚀 Setting up AI Email Intelligence System..."

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first."
    exit 1
fi

# Check if Docker Compose is installed
if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    echo "📝 Creating .env file from template..."
    cp .env.example .env
    
    # Generate random secret key
    SECRET_KEY=$(python3 -c "import secrets; print(secrets.token_urlsafe(64))")
    sed -i "s/your-super-secret-key-change-this-in-production-make-it-long-and-random/$SECRET_KEY/" .env
    
    # Generate encryption key
    ENCRYPTION_KEY=$(python3 -c "import base64, os; print(base64.b64encode(os.urandom(32)).decode())")
    sed -i "s/your-32-byte-base64-encoded-encryption-key-here/$ENCRYPTION_KEY/" .env
    
    echo "✅ Environment file created with secure keys"
else
    echo "📋 Using existing .env file"
fi

# Create necessary directories
echo "📁 Creating directories..."
mkdir -p logs
mkdir -p data/postgres
mkdir -p data/ollama

# Pull Docker images
echo "📦 Pulling Docker images..."
docker-compose pull

# Start PostgreSQL first
echo "🗄️ Starting PostgreSQL..."
docker-compose up -d postgres

# Wait for PostgreSQL to be ready
echo "⏳ Waiting for PostgreSQL to be ready..."
sleep 10

# Start Ollama and pull model
echo "🤖 Starting Ollama and downloading AI model..."
docker-compose up -d ollama

# Wait for Ollama to be ready and pull model
echo "⏳ Downloading Mistral model (this may take a few minutes)..."
sleep 15
docker-compose exec ollama ollama pull mistral:instruct

# Start all other services
echo "🌐 Starting all services..."
docker-compose up -d

# Wait for services to be ready
echo "⏳ Waiting for services to start..."
sleep 20

# Check service health
echo "🔍 Checking service health..."

# Check PostgreSQL
if docker-compose exec postgres pg_isready -U postgres > /dev/null 2>&1; then
    echo "✅ PostgreSQL is ready"
else
    echo "❌ PostgreSQL is not ready"
fi

# Check Ollama
if curl -f http://localhost:11434/api/tags > /dev/null 2>&1; then
    echo "✅ Ollama is ready"
else
    echo "❌ Ollama is not ready"
fi

# Check Backend API
if curl -f http://localhost:8000/health > /dev/null 2>&1; then
    echo "✅ Backend API is ready"
else
    echo "❌ Backend API is not ready"
fi

# Check Frontend
if curl -f http://localhost:3000 > /dev/null 2>&1; then
    echo "✅ Frontend is ready"
else
    echo "❌ Frontend is not ready"
fi

echo ""
echo "🎉 Setup complete!"
echo ""
echo "📋 Access Information:"
echo "   Web Dashboard: http://localhost:3000"
echo "   API Documentation: http://localhost:8000/docs"
echo "   Default Login: demo / demo"
echo ""
echo "📚 Next Steps:"
echo "   1. Open http://localhost:3000 in your browser"
echo "   2. Login with demo/demo credentials"
echo "   3. Go to Settings → Email Accounts to configure your email"
echo "   4. Test connection and fetch your emails"
echo "   5. Watch the AI analyze your emails!"
echo ""
echo "🔧 Useful Commands:"
echo "   View logs: docker-compose logs -f"
echo "   Stop system: docker-compose down"
echo "   Restart: docker-compose restart"
echo "   Update: docker-compose pull && docker-compose up -d"
echo ""
echo "📖 For more information, see README.md"