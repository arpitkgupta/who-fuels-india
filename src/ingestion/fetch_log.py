"""Raw-file storage with provenance. Raw files are never overwritten."""
import csv
import gzip
import hashlib
import threading
from datetime import datetime, timezone
from pathlib import Path

from config import settings

FIELDS = ["file", "source", "url", "request", "fetched_at_utc", "bytes", "sha256", "status"]
_lock = threading.Lock()


def save_raw(path: Path, content: bytes, source: str, url: str, request: str = "", status: str = "ok") -> Path:
    """Store content unchanged (losslessly gzipped if path ends in .gz) and log it.

    The checksum and size are those of the original, uncompressed bytes.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    data = gzip.compress(content, mtime=0) if path.suffix == ".gz" else content
    with open(path, "xb") as f:  # "x": fail rather than overwrite
        f.write(data)
    row = {
        "file": path.relative_to(settings.ROOT).as_posix(), "source": source, "url": url,
        "request": request, "fetched_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "bytes": len(content), "sha256": hashlib.sha256(content).hexdigest(), "status": status,
    }
    with _lock:
        new = not settings.FETCH_LOG.exists()
        with open(settings.FETCH_LOG, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, FIELDS)
            if new:
                w.writeheader()
            w.writerow(row)
    return path


def latest(folder: Path, stem: str) -> Path | None:
    """Newest dated copy of a raw file named '<stem>__YYYYMMDD.<ext>'."""
    found = sorted(folder.glob(f"{stem}__*"))
    return found[-1] if found else None
