FROM python:3.11-slim

WORKDIR /app

# Install system dependencies for OpenCV and psycopg2
RUN apt-get update && apt-get install -y \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libpq-dev \
    gcc \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ ./src/

ENV PYTHONPATH=/app
EXPOSE 7860

CMD ["python", "src/app.py"]
