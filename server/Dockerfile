# Use official lightweight Python image
FROM python:3.11-slim

# Set container working directory
WORKDIR /app

# Set environment variables:
# - PYTHONUNBUFFERED=1: Flushes stdout/stderr immediately to see logs in Render console in real-time
# - PYTHONDONTWRITEBYTECODE=1: Prevents Python from writing .pyc files
# - PORT=8000: Default port if not supplied by host environment
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=8000

# Install minimal OS packages if needed (curl for healthchecks)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first to leverage Docker build layer caching
COPY requirements.txt .

# Install dependencies
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy application source files
COPY . .

# Expose default port
EXPOSE 8000

# Start server using Uvicorn, binding to 0.0.0.0 and dynamically reading Render's $PORT
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}"]
