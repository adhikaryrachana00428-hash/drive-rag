import json
import re
from pathlib import Path

import faiss
import numpy as np
from rank_bm25 import BM25Plus

from app import config


def _tokens(text):
    return re.findall(r"[a-z0-9]+", text.lower())


class Store:
    def __init__(self):
        self.path = Path(config.STORE_PATH)
        self.documents = json.loads(self.path.read_text()) if self.path.exists() else {}

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.path.with_suffix(".tmp")
        temp.write_text(json.dumps(self.documents))
        temp.replace(self.path)

    def search(self, query, vector, top_k, file_name=None, folder=None):
        rows = [
            (doc, text, embedding)
            for doc in list(self.documents.values())
            if (not file_name or doc["file_name"] == file_name) and (folder is None or doc["folder"] == folder)
            for text, embedding in zip(doc["chunks"], doc["vectors"])
        ]
        if not rows:
            return []
        matrix = np.array([r[2] for r in rows], dtype="float32")
        index = faiss.IndexFlatIP(matrix.shape[1])
        index.add(matrix)
        scores, ids = index.search(np.array([vector], dtype="float32"), len(rows))
        similarity = dict(zip(ids[0].tolist(), scores[0].tolist()))

        keyword = BM25Plus([_tokens(f"{r[0]['file_name']} {r[1]}") for r in rows]).get_scores(_tokens(query))
        keyword_rank = {int(i): rank for rank, i in enumerate(np.argsort(-keyword))}
        fused = {i: 1 / (60 + rank) + 1 / (60 + keyword_rank[i]) for rank, i in enumerate(ids[0].tolist())}

        results, seen = [], set()
        for i in sorted(fused, key=fused.get, reverse=True):
            doc, text, _ = rows[i]
            if text not in seen and similarity[i] >= config.MIN_SCORE:
                results.append({"text": text, "file_name": doc["file_name"], "doc_id": doc["doc_id"],
                                "source": "gdrive", "score": round(similarity[i], 3)})
                seen.add(text)
        return results[:top_k]


store = Store()
