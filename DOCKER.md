# 🐳 Docker Deployment Guide

This guide covers how to run CloserAI using Docker for both development and production environments.

## Quick Start with Docker

### Development Environment

1. **Clone the repository**:
```bash
git clone https://github.com/yannmb2/closerAi.git
cd closerAi
```

2. **Run with Docker Compose**:
```bash
docker-compose up --build
```

3. **Access the application**:
   - Open http://localhost:5000 in your browser

### Production Environment

1. **Run production setup**:
```bash
docker-compose -f docker-compose.prod.yml up --build -d
```

2. **Check status**:
```bash
docker-compose -f docker-compose.prod.yml ps
```

## Docker Commands

### Building the Image
```bash
# Build the Docker image
docker build -t closer-ai .

# Run the container
docker run -p 5000:5000 closer-ai
```

### Using Docker Compose
```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f closer-ai

# Stop all services
docker-compose down

# Rebuild and restart
docker-compose up --build
```

### Production Commands
```bash
# Start production environment
docker-compose -f docker-compose.prod.yml up -d

# Scale the application
docker-compose -f docker-compose.prod.yml up -d --scale closer-ai=3

# Update the application
docker-compose -f docker-compose.prod.yml pull
docker-compose -f docker-compose.prod.yml up -d
```

## Environment Configuration

### Required Environment Variables
Create a `.env` file in the project root:

```env
# OpenAI API
OPENAI_API_KEY=your_openai_api_key

# Pinecone
PINECONE_API_KEY=your_pinecone_api_key
PINECONE_ENVIRONMENT=your_pinecone_environment

# Apify (for LinkedIn scraping)
APIFY_API_TOKEN=your_apify_token

# Email Configuration (optional)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your_email@gmail.com
SMTP_PASSWORD=your_app_password

# Flask Configuration
FLASK_ENV=production
SECRET_KEY=your_secret_key
```

## Service Architecture

### Services Included

1. **closer-ai**: Main Flask application
2. **redis**: Caching and session storage
3. **nginx**: Reverse proxy (production only)

### Volume Mounts
- `./logs:/app/logs` - Application logs
- `./uploads:/app/uploads` - Uploaded files (if needed)
- `redis_data` - Redis persistence

## Health Checks

The Docker image includes health checks that verify the application is running:
```bash
# Check container health
docker ps
# Look for "healthy" status

# Manual health check
curl http://localhost:5000/
```

## Monitoring

### View Logs
```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f closer-ai

# Last 100 lines
docker-compose logs --tail=100 closer-ai
```

### Resource Usage
```bash
# Container stats
docker stats

# System resource usage
docker system df
```

## Troubleshooting

### Common Issues

1. **Port Already in Use**:
```bash
# Check what's using port 5000
lsof -i :5000

# Use different port
docker-compose up -p 5001:5000
```

2. **Memory Issues**:
```bash
# Increase Docker memory limit in Docker Desktop settings
# Or use production compose with resource limits
```

3. **Permission Issues**:
```bash
# Fix log directory permissions
sudo chown -R $USER:$USER ./logs
```

4. **Container Won't Start**:
```bash
# Check logs for errors
docker-compose logs closer-ai

# Rebuild without cache
docker-compose build --no-cache
```

### Reset Everything
```bash
# Stop and remove all containers, networks, and volumes
docker-compose down -v --remove-orphans

# Remove Docker image
docker rmi closer-ai

# Start fresh
docker-compose up --build
```

## Performance Optimization

### Production Optimizations

1. **Multi-stage builds**: The Dockerfile uses Python slim for smaller image size
2. **Non-root user**: Runs as `app` user for security
3. **Resource limits**: Production compose includes memory and CPU limits
4. **Health checks**: Automatic container health monitoring
5. **Caching**: Redis for session and data caching

### Scaling

```bash
# Scale horizontally
docker-compose -f docker-compose.prod.yml up -d --scale closer-ai=3

# Use load balancer (nginx) for multiple instances
```

## Security

### Security Features
- Non-root container execution
- Resource limits
- Health checks
- Secure environment variable handling
- Network isolation

### Best Practices
1. Never commit `.env` files
2. Use secrets management in production
3. Regularly update base images
4. Monitor container logs
5. Implement backup strategies for volumes

## Deployment Options

### Cloud Deployment

1. **Digital Ocean Droplets**
2. **AWS ECS/Fargate**
3. **Google Cloud Run**
4. **Azure Container Instances**

### Kubernetes (Advanced)
```yaml
# Example k8s deployment
apiVersion: apps/v1
kind: Deployment
metadata:
  name: closer-ai
spec:
  replicas: 3
  selector:
    matchLabels:
      app: closer-ai
  template:
    metadata:
      labels:
        app: closer-ai
    spec:
      containers:
      - name: closer-ai
        image: closer-ai:latest
        ports:
        - containerPort: 5000
```

---

For more help, check the main [README.md](./README.md) or open an issue on GitHub.