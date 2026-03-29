# ── Stage 1: build React frontend ────────────────────────────────────────────
FROM node:20-alpine AS frontend
WORKDIR /frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# ── Stage 2: Python backend ───────────────────────────────────────────────────
FROM python:3.12-slim

# libsndfile is required by soundfile (used by Kokoro TTS)
RUN apt-get update && apt-get install -y --no-install-recommends \
    libsndfile1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ .

# Copy React build into the location main.py expects
COPY --from=frontend /frontend/build ./frontend_build

# Directories used by persistent volumes (Railway: mount a volume at /data)
RUN mkdir -p /data/portraits /data/kokoro_cache

ENV PORTRAITS_DIR=/data/portraits
ENV HF_HOME=/data/kokoro_cache
ENV PORT=8000

EXPOSE 8000

CMD uvicorn main:app --host 0.0.0.0 --port $PORT --workers 1
