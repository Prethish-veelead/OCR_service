FROM python:3.11-slim
ENV PYTHONUNBUFFERED=1

# OCR + Word-conversion system tools
RUN apt-get update && apt-get install -y --no-install-recommends \
        tesseract-ocr tesseract-ocr-eng \
        ghostscript qpdf unpaper pngquant \
        libreoffice-writer \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .

EXPOSE 8000
# gunicorn timeout 600 so long OCR jobs are not killed
CMD ["gunicorn", "-k", "uvicorn.workers.UvicornWorker", "-w", "2", "--timeout", "600", "-b", "0.0.0.0:8000", "app:app"]
