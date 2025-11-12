from __future__ import annotations
import os, json, time
from typing import List, Dict, Any
import numpy as np
import faiss

class EmbeddingStore:
    """
    FAISS store with versioning and cooldown to avoid in-game drift.
    - save() persists vectors and metadata under data_dir
    - load() restores latest or specific version
    """
    def __init__(self, dim: int, data_dir: str = "data/refs", cooldown_s: int = 300):
        self.dim = dim
        self.data_dir = data_dir
        os.makedirs(self.data_dir, exist_ok=True)
        self.cooldown_s = cooldown_s
        self.last_update_ts = 0.0
        self.version = 1
        self.labels: List[str] = []
        self._vec_cache = np.zeros((0, dim), dtype="float32")
        self.index = faiss.IndexFlatIP(dim)

    def _meta_path(self, version: int): return os.path.join(self.data_dir, f"refs_v{version}.meta.json")
    def _vec_path (self, version: int): return os.path.join(self.data_dir, f"refs_v{version}.npy")

    def save(self):
        meta = {"version": self.version, "labels": self.labels, "dim": self.dim}
        np.save(self._vec_path(self.version), self._vec_cache.astype("float32"))
        with open(self._meta_path(self.version), "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=2)

    def load(self, version: int | None = None):
        try:
            if version is None:
                versions = [int(x.split("refs_v")[-1].split(".")[0]) for x in os.listdir(self.data_dir) if x.startswith("refs_v") and x.endswith(".meta.json")]
                if not versions:
                    return
                version = max(versions)
            with open(self._meta_path(version), "r", encoding="utf-8") as f:
                meta = json.load(f)
            vecs = np.load(self._vec_path(version)).astype("float32")
            self.version = int(meta["version"])
            self.labels  = list(meta["labels"])
            self._rebuild_index(vecs)
        except Exception:
            pass

    def _rebuild_index(self, vecs: np.ndarray):
        self._vec_cache = vecs.astype("float32")
        self.index = faiss.IndexFlatIP(self.dim)
        if len(vecs):
            self.index.add(self._vec_cache)

    def can_update(self) -> bool:
        return (time.time() - self.last_update_ts) >= self.cooldown_s

    def reset_and_build(self, items: List[Dict[str, Any]]):
        if not self.can_update():
            raise RuntimeError("Cooldown ativo; aguarde para reconstruir a base de embeddings.")
        self.last_update_ts = time.time()
        self.version += 1
        self.labels = [it["label"] for it in items]
        vecs = np.stack([it["vec"] for it in items]).astype("float32") if items else np.zeros((0, self.dim), dtype="float32")
        self._rebuild_index(vecs)
        self.save()

    def add_item(self, label: str, vec: np.ndarray):
        if not self.can_update():
            raise RuntimeError("Cooldown ativo; adição bloqueada.")
        self.last_update_ts = time.time()
        if len(self._vec_cache) == 0:
            new_vecs = vec.reshape(1, -1).astype("float32")
        else:
            new_vecs = np.vstack([self._vec_cache, vec.reshape(1, -1)]).astype("float32")
        self.labels.append(label)
        self._rebuild_index(new_vecs)
        self.save()

    def query(self, qvec: np.ndarray, k: int = 3):
        if self.index.ntotal == 0:
            return []
        q = qvec.reshape(1, -1).astype("float32")
        scores, ids = self.index.search(q, min(k, max(1, self.index.ntotal)))
        out = []
        for score, idx in zip(scores[0], ids[0]):
            out.append({"label": self.labels[int(idx)], "score": float(score)})
        return out
