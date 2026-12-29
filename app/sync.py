import asyncio
import threading

from app import config
from app.connectors import google_drive, local_folder
from app.embedding.embedder import embed
from app.processing.chunker import chunk
from app.processing.cleaner import clean
from app.processing.parser import PARSERS
from app.search.store import store

lock = asyncio.Lock()
parser_lock = threading.Lock()


def _process(file, data):
    with parser_lock:
        pieces = chunk(clean(PARSERS[file["extension"]](data)))
    if not pieces:
        return None
    vectors = embed([f"{file['file_name']}\n{piece}" for piece in pieces])
    return {**file, "chunks": pieces, "vectors": vectors}


async def sync():
    async with lock:
        connector = local_folder if config.DRIVE_SOURCE == "local" else google_drive
        files = await asyncio.to_thread(connector.list_files)
        report = {"added": [], "updated": [], "deleted": [], "unchanged": [], "skipped": [], "failed": []}

        current = {f["doc_id"] for f in files}
        for doc_id in list(store.documents):
            if doc_id not in current:
                report["deleted"].append(store.documents.pop(doc_id)["file_name"])

        limit = asyncio.Semaphore(4)

        async def handle(file):
            name = file["file_name"]
            old = store.documents.get(file["doc_id"])
            if old and all(old.get(key) == value for key, value in file.items()):
                report["unchanged"].append(name)
                return
            try:
                async with limit:
                    data = await asyncio.to_thread(connector.download, file)
                    document = await asyncio.to_thread(_process, file, data)
            except Exception as error:
                report["failed"].append({"file": name, "error": f"{type(error).__name__}: {error}"})
                return
            if document is None:
                store.documents.pop(file["doc_id"], None)
                report["skipped"].append(name)
                return
            store.documents[file["doc_id"]] = document
            report["updated" if old else "added"].append(name)

        await asyncio.gather(*(handle(f) for f in files))
        store.save()
        return report
