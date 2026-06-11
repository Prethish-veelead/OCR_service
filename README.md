# SharePoint OCR Service

FastAPI service that Power Automate calls. It downloads a file from the
`OCRProject` library via Microsoft Graph, routes it (image / scanned PDF /
mixed PDF / born-digital / Word-with-images), OCRs it with OCRmyPDF + Tesseract,
writes a searchable PDF back, and stamps `OCRStatus = Processed`.

## Files
- `app.py`        — `/ocrpdf` endpoint + `/health`; orchestration & loop guard
- `ocr_core.py`   — routing brain (classify / convert Word / OCR) on bytes
- `graph.py`      — token, resolve site + named library drive, download/upload/status
- `config.py`     — loads settings from `.env`
- `check.py`      — preflight doctor (env + tools + Graph)
- `.env.example`  — copy to `.env` and fill in (never commit `.env`)

## Run locally
```bash
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env          # then fill TENANT_ID / CLIENT_ID / CLIENT_SECRET
python check.py               # verify env + tools + Graph are all green
uvicorn app:app --reload --port 8000
```

## Test without Power Automate
```bash
curl -X POST http://localhost:8000/ocrpdf \
  -H "Content-Type: application/json" \
  -d '{"file_path": "Folder/scan.pdf"}'
# site_hostname / site_path / library default to .env if omitted
```

## Deploy
Build the image and push to Azure Container Registry, then run on Azure
Container Apps (HTTP ingress). Point the Power Automate HTTP action at the
container URL `/ocrpdf`. Prefer a managed identity over the client secret in
production.
