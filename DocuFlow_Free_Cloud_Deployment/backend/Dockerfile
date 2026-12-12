
FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr \
    tesseract-ocr-eng \
    poppler-utils \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements-render.txt requirements.txt

RUN pip install --no-cache-dir -r requirements.txt

RUN pip show supabase

COPY app ./app

EXPOSE 8000

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
