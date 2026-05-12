FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Install runtime dependencies first to maximise layer cache reuse.
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Copy application sources (.dockerignore excludes the rest).
COPY bot ./bot
COPY scripts ./scripts
COPY main.py ./main.py
COPY config.yaml ./config.yaml

# Run as non-root.
RUN useradd --create-home --uid 1000 trader && chown -R trader:trader /app
USER trader

CMD ["python", "main.py"]
