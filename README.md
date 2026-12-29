# Drive RAG

Question answering over the documents in a Google Drive folder.

[Watch the demo](https://drive.google.com/file/d/1gkMAsD4xYuSeLwS74EQ9jtI0EPthzZdo/view?usp=drive_link)

## Architecture
    POST /sync-drive: connectors -> processing (parse, clean, chunk) -> embedding -> search (store)
    POST /ask:        embedding -> search (FAISS + BM25) -> llm -> answer and sources

| Path | Job |
|---|---|
| app/main.py | starts FastAPI |
| app/api/routes.py | the two endpoints and the answer cache |
| app/sync.py | incremental, async sync |
| app/connectors/ | Google Drive, or a local folder for testing |
| app/processing/ | PDF, DOCX, TXT, OCR, cleaning, chunking |
| app/embedding/ | SentenceTransformers, batched |
| app/search/ | saved chunks and hybrid search |
| app/llm/ | grounded answer from any OpenAI-compatible API |
| app/config.py | settings from .env |

## Setup
1. Install Tesseract OCR (`sudo apt install tesseract-ocr`, or `brew install tesseract`).
2. `python -m venv .venv`, activate it, then `pip install -r requirements.txt`.
3. Copy `.env.example` to `.env` and replace `API_KEY` with a long random secret (for example, generate one with `python -c 'import secrets; print(secrets.token_urlsafe(32))'`).
4. Google: create a Cloud project, enable the Drive API, create a service account and save its JSON key as `service_account.json`. Share the Drive folder with the service account's email as Viewer. Put the folder ID (end of the folder URL) in `DRIVE_FOLDER_ID`.
5. LLM: set `LLM_API_KEY`, `LLM_MODEL` and `LLM_BASE_URL` (blank for OpenAI).
6. `uvicorn app.main:app --reload`, then open http://localhost:8000/docs

To try it without Google, set `DRIVE_SOURCE=local` and `LOCAL_FOLDER` to a folder of files.

Docker: `docker build -t drive-rag .` then `docker run -p 8000:8000 --env-file .env -v "$PWD/service_account.json:/app/service_account.json" drive-rag`

## Usage
    curl -X POST localhost:8000/sync-drive -H "Authorization: Bearer YOUR_API_KEY"
    curl -X POST localhost:8000/ask -H "Authorization: Bearer YOUR_API_KEY" -H "Content-Type: application/json" -d '{"query": "What is our refund policy?"}'

Optional filters on /ask: `file_name`, `folder`.

## Decisions and limits
- `Restricted` and `Archive` folders are not indexed, to protect salaries and avoid outdated policies.
- Prompt injection: obvious lines are removed and the LLM is told to treat documents as data. This is not a complete defence.
- `/ask` and `/sync-drive` require the `API_KEY` bearer token. Use HTTPS if the API is reachable over a network.
- `source` is always `gdrive`, including in local test mode.
- Run a single server process, since the store is a JSON file.

## Sample queries
| Question | Expected source | Expected answer |
|---|---|---|
| What is our refund policy? | Refund_Policy.pdf | 14 days (10 after the sync changes) |
| How many earned leaves does an intern get? | Leave_Policy.docx | 6 (unknown once deleted) |
| Hotel limit for G7 in a Tier 2 city? | Travel_Expense_Policy.pdf | INR 6400 |
| Payment terms with Kaveri Logistics? | Vendor_Agreement_Scanned.pdf | 45 days from invoice date |
| What is our stock option policy? | none | not found |

These are expected results, to be replaced with real outputs once an LLM key is set.
