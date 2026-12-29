import os
from dotenv import load_dotenv

load_dotenv()

DRIVE_SOURCE = os.getenv("DRIVE_SOURCE", "gdrive")
LOCAL_FOLDER = os.getenv("LOCAL_FOLDER", "")
FOLDER_ID = os.getenv("DRIVE_FOLDER_ID", "")
SERVICE_ACCOUNT_FILE = os.getenv("SERVICE_ACCOUNT_FILE", "service_account.json")
EXCLUDED_FOLDERS = [f.strip() for f in os.getenv("EXCLUDED_FOLDERS", "Restricted,Archive").split(",") if f.strip()]
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
STORE_PATH = os.getenv("STORE_PATH", "data/store.json")
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "")
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "")
API_KEY = os.getenv("API_KEY", "")
TOP_K = int(os.getenv("TOP_K", "5"))
MIN_SCORE = float(os.getenv("MIN_SCORE", "0.2"))
