FROM python:3.11-slim-bookworm

RUN apt-get update && apt-get install -y --no-install-recommends \
    espeak-ng \
    ffmpeg \
    libsndfile1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# CPU PyTorch (smaller image; Kokoro uses torch)
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV PYTHONUNBUFFERED=1 \
    HF_HOME=/hf-cache \
    HF_HUB_CACHE=/hf-cache/hub \
    AUDIO_DIR=/data/audio

RUN mkdir -p /data/audio /hf-cache/hub

EXPOSE 8000
