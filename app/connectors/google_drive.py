import io

from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload

from app import config

FOLDER = "application/vnd.google-apps.folder"
GDOC = "application/vnd.google-apps.document"
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
SUPPORTED = {"application/pdf": ".pdf", "text/plain": ".txt", DOCX: ".docx", GDOC: ".docx"}


def _service():
    creds = service_account.Credentials.from_service_account_file(
        config.SERVICE_ACCOUNT_FILE, scopes=["https://www.googleapis.com/auth/drive.readonly"]
    )
    return build("drive", "v3", credentials=creds, cache_discovery=False)


def list_files():
    service = _service()
    service.files().get(fileId=config.FOLDER_ID, supportsAllDrives=True).execute()
    files, folders = [], [(config.FOLDER_ID, "")]
    while folders:
        folder_id, path = folders.pop()
        token = None
        while True:
            page = service.files().list(
                q=f"'{folder_id}' in parents and trashed=false",
                fields="nextPageToken, files(id, name, mimeType, modifiedTime)",
                pageToken=token,
                supportsAllDrives=True,
                includeItemsFromAllDrives=True,
            ).execute()
            for item in page["files"]:
                if item["mimeType"] == FOLDER:
                    if item["name"] not in config.EXCLUDED_FOLDERS:
                        folders.append((item["id"], f"{path}/{item['name']}".strip("/")))
                elif item["mimeType"] in SUPPORTED:
                    files.append({
                        "doc_id": item["id"],
                        "file_name": item["name"],
                        "folder": path,
                        "modified": item["modifiedTime"],
                        "mime": item["mimeType"],
                        "extension": SUPPORTED[item["mimeType"]],
                    })
            token = page.get("nextPageToken")
            if not token:
                break
    return files


def download(file):
    service = _service()
    if file["mime"] == GDOC:
        request = service.files().export_media(fileId=file["doc_id"], mimeType=DOCX)
    else:
        request = service.files().get_media(fileId=file["doc_id"])
    buffer = io.BytesIO()
    downloader = MediaIoBaseDownload(buffer, request)
    done = False
    while not done:
        _, done = downloader.next_chunk()
    return buffer.getvalue()
