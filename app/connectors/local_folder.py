from pathlib import Path

from app import config

SUPPORTED = {".pdf", ".txt", ".docx"}


def list_files():
    root = Path(config.LOCAL_FOLDER)
    if not root.is_dir():
        raise FileNotFoundError(f"LOCAL_FOLDER not found: {root}")
    files = []
    for path in root.rglob("*"):
        relative = path.relative_to(root)
        if path.suffix.lower() not in SUPPORTED or set(relative.parts[:-1]) & set(config.EXCLUDED_FOLDERS):
            continue
        files.append({
            "doc_id": relative.as_posix(),
            "file_name": path.name,
            "folder": relative.parent.as_posix(),
            "modified": str(path.stat().st_mtime_ns),
            "extension": path.suffix.lower(),
        })
    return files


def download(file):
    return (Path(config.LOCAL_FOLDER) / file["doc_id"]).read_bytes()
