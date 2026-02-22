# bend-the-spoon

A decentralized Matrix homeserver implementation using Docker, PostgreSQL, and Flask. Build, test, and deploy federated messaging infrastructure.

## Quick Start

```bash
./start.sh          # Start the homeserver
./quickstart.sh     # Interactive setup guide
```

Visit [USAGE.md](USAGE.md) for complete API documentation and examples.

## Security Note

This repository contains example credentials for **local Docker development only**. 

- Default credentials (`matrix_secure_pass`, `redis_secure_pass`) are hardcoded in `docker-compose.yml` and `homeserver.py` for demo purposes
- These credentials have **no access to any production databases**
- For production deployment, all credentials should be managed via environment variables or a secrets manager
- Never commit real secrets or `.env` files to version control

## Features

- ✅ User registration and authentication
- ✅ Room creation and management
- ✅ Direct messaging between users
- ✅ PostgreSQL event storage
- ✅ Redis session caching
- ✅ Nginx reverse proxy
- ✅ Docker containerization
- 🚧 Federation support (in development)