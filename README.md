# Translator Container + Streamlit Document Translation App (No Auth)

A simple, modern Streamlit app that:

- Uploads **one file** (any format supported by the **Translator Document Translation** container).
- Optionally **auto-detects** source language (via **Language Detection** container).
- Supports **scanned PDFs** (OCR via **Vision Read** container).
- Calls **synchronous document translation** and returns the **translated file in the same format**.
- Provides **Download**, **Clear session**, and **Clear ALL sessions** actions.

Target languages in the UI:
- English (`en`)
- Romanian (`ro`)
- Russian (`ru`)
- Chinese Simplified (`zh-Hans`)

## Prerequisites

- Windows 10 VM with **WSL2** and **Docker Desktop**
- Python 3.12+ (only needed if you run the app outside Docker)

## Quick start (recommended: run everything with Docker Compose)

1) Copy the environment file and fill in your keys:

```bash
copy .env.example .env
```

2) Start all containers (Translator + Language + Read + Streamlit app):

```bash
docker compose -f docker/docker-compose.yml up --build
```

3) Open the app:

- Streamlit: http://localhost:8501
- Translator:  http://localhost:5000 (optional)

## Notes about billing / connectivity

These are **connected** containers. They must have internet connectivity to report usage metadata for billing.
Your document content is processed locally.

## Running the Streamlit app locally (optional)

If you prefer running Streamlit with your local Python instead of Docker:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

# Make sure Translator stack is running (docker compose up)
streamlit run app/app.py
```

Set `TRANSLATOR_BASE_URL` to `http://localhost:5000` when running locally.

## Project structure

```
translator_streamlit_app/
  app/
    app.py
    services/
      translator_client.py
      formats.py
    utils/
      sessions.py
      pdf_utils.py
  docker/
    Dockerfile
    docker-compose.yml
  .env.example
  .env
  requirements.txt
  .gitignore
```

## Troubleshooting

- If Translator container logs show billing/endpoint issues, verify that `AZURE_TRANSLATOR_BILLING_ENDPOINT` is the **resource endpoint** for your Translator resource.
- If scanned PDFs fail, ensure the **Read** container is running and reachable from Translator (`VISIONURL`).
- If auto-detect fails, ensure the **Language** container is running and reachable from Translator (`ladurl`).

