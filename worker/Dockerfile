FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    FFMPEG_BIN=ffmpeg \
    FFPROBE_BIN=ffprobe

RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg libass9 libfreetype6 fontconfig fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY worker/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt
COPY worker /app/worker

ENTRYPOINT ["python", "-m", "worker.cli"]
