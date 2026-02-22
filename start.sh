#!/bin/bash

# Start the Matrix homeserver stack

set -e

echo "🚀 Starting Matrix Homeserver Stack..."
echo ""

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker."
    exit 1
fi

# Create necessary directories
mkdir -p synapse_config certs

# Start containers
echo "📦 Starting containers..."
docker-compose up -d

echo ""
echo "⏳ Waiting for services to be ready..."
sleep 5

# Check if services are healthy
echo ""
echo "🔍 Checking service health..."

# Check homeserver
if curl -s http://localhost:8008/_matrix/client/versions > /dev/null 2>&1; then
    echo "✅ Homeserver is ready"
else
    echo "⏳ Homeserver is starting... (may take a moment)"
fi

# Check Nginx
if curl -s http://localhost > /dev/null 2>&1; then
    echo "✅ Nginx reverse proxy is ready"
else
    echo "❌ Nginx is not responding"
fi

echo ""
echo "🎉 Matrix Homeserver Stack is running!"
echo ""
echo "📍 Access points:"
echo "   - Client API: http://localhost:80/_matrix/client/versions"
echo "   - Direct: http://localhost:8008/_matrix/client/versions"
echo ""
echo "📚 Next steps:"
echo "   1. Run: bash test-homeserver.sh"
echo "   2. Or use curl to register and test:"
echo ""
echo "   # Register a user"
echo "   curl -X POST http://localhost:80/_matrix/client/r0/register \\"
echo "     -H 'Content-Type: application/json' \\"
echo "     -d '{\"user\":\"alice\",\"password\":\"password123\"}'"
echo ""
echo "   # Login"
echo "   curl -X POST http://localhost:80/_matrix/client/r0/login \\"
echo "     -H 'Content-Type: application/json' \\"
echo "     -d '{\"user\":\"alice\",\"password\":\"password123\"}'"
echo ""
echo "🛑 To stop: docker-compose down"
echo "📋 View logs: docker-compose logs -f"
