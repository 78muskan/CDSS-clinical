FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/state/model-cache \
    TOKENIZERS_PARALLELISM=false \
    HOME=/home/cdss

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        ca-certificates \
        libgomp1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt /app/requirements.txt

RUN python -m pip install --upgrade pip \
    && python -m pip install torch \
        --index-url https://download.pytorch.org/whl/cpu \
    && python -m pip install -r requirements.txt \
    && python -m pip check

RUN groupadd --gid 10001 cdss \
    && useradd --uid 10001 --gid 10001 --create-home cdss

COPY backend /app/backend
COPY evaluation/questions.json /app/evaluation/questions.json
COPY deploy/seed_state.py /app/deploy/seed_state.py
COPY deploy/backend_start.py /app/deploy/backend_start.py

RUN mkdir -p \
        /state/data \
        /state/database \
        /state/backups \
        /state/model-cache \
    && ln -s /state/data /app/data \
    && ln -s /state/database /app/database \
    && ln -s /state/backups /app-backups \
    && ln -s /state/backups /CDSS-clinical-backups \
    && chown -R cdss:cdss /state

USER 10001:10001

EXPOSE 8000

CMD ["python", "/app/deploy/backend_start.py"]
