# Stage 1: Build React + TypeScript + Tailwind v4 Web Studio
FROM node:22-alpine AS frontend-builder
WORKDIR /build/client
COPY client/package.json client/package-lock.json* ./
RUN npm ci || npm install
COPY client/ ./
RUN npm run build

# Stage 2: Python 3.12 FastAPI + FFmpeg + Korean Noto CJK Fonts (Cloud Run ready)
FROM python:3.12-slim
WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    fonts-noto-cjk \
    && rm -rf /var/lib/apt/lists/*

COPY server/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY server/*.py ./
COPY --from=frontend-builder /build/client/dist ./static

ENV PORT=8080
EXPOSE 8080

CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-8080}"]
