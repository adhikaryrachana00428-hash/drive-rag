from pathlib import Path
import secrets

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

from app import config
from app.embedding.embedder import embed_query
from app.llm.answerer import answer
from app.search.store import store
from app.sync import sync

router = APIRouter()
cache = {}
bearer = HTTPBearer(auto_error=False)


def require_api_key(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
    if not config.API_KEY:
        raise HTTPException(status_code=503, detail="API_KEY is not configured")
    if credentials is None or credentials.scheme.lower() != "bearer" or not secrets.compare_digest(
        credentials.credentials, config.API_KEY
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key",
            headers={"WWW-Authenticate": "Bearer"},
        )


class AskRequest(BaseModel):
    query: str = Field(min_length=1)
    file_name: str | None = None
    folder: str | None = None


class AskResponse(BaseModel):
    answer: str
    sources: list[str]


@router.post("/sync-drive", dependencies=[Depends(require_api_key)])
async def sync_drive():
    try:
        report = await sync()
    except Exception as error:
        raise HTTPException(502, f"Sync failed: {error}")
    cache.clear()
    return report


@router.post("/ask", response_model=AskResponse, dependencies=[Depends(require_api_key)])
def ask(request: AskRequest):
    key = (request.query, request.file_name, request.folder)
    if key not in cache:
        passages = store.search(request.query, embed_query(request.query), config.TOP_K,
                                request.file_name, request.folder)
        try:
            text, sources = answer(request.query, passages)
        except Exception as error:
            raise HTTPException(502, f"LLM request failed: {error}")
        cache[key] = AskResponse(answer=text, sources=sources)
    return cache[key]

@router.get("/documents", dependencies=[Depends(require_api_key)])
def list_documents():
    documents = [
        {
            "file_name": doc["file_name"],
            "folder": doc["folder"],
            "extension": doc["extension"],
            "chunks": len(doc["chunks"]),
        }
        for doc in store.documents.values()
    ]
    documents.sort(key=lambda item: (item["folder"], item["file_name"]))
    return {"count": len(documents), "documents": documents}


@router.get("/", include_in_schema=False)
def root():
    return FileResponse(Path(__file__).resolve().parent.parent / "static" / "index.html")