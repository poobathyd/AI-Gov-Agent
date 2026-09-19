"""Response upsert + evidence files on disk (not in SQLite)."""
from __future__ import annotations

import pathlib
import re
from datetime import datetime, timezone
from typing import Any

import models

UNSET = object()

UPLOAD_ROOT = pathlib.Path(__file__).resolve().parent / "uploads"
MAX_EVIDENCE_BYTES = 5 * 1024 * 1024
ALLOWED_EXTS = {".pdf", ".png", ".jpg", ".jpeg"}
_QID_RE = re.compile(r"^[A-Za-z0-9._-]{1,40}$")

# Magic-byte prefixes so we don't trust the extension alone.
_MAGIC = (
    (b"%PDF", ".pdf"),
    (b"\x89PNG\r\n\x1a\n", ".png"),
    (b"\xff\xd8\xff", ".jpg"),
)


def iso_utc(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def safe_qid(qid: str) -> str:
    q = (qid or "").strip()
    if not _QID_RE.match(q):
        raise ValueError("Invalid question id")
    return q


def detect_ext(data: bytes, filename: str) -> str:
    ext = pathlib.Path(filename or "").suffix.lower()
    if ext == ".jpeg":
        ext = ".jpg"
    magic_ext = None
    for prefix, mext in _MAGIC:
        if data.startswith(prefix):
            magic_ext = mext
            break
    if magic_ext is None:
        raise ValueError("Only PDF, PNG, and JPG files are accepted")
    if ext and ext not in ALLOWED_EXTS:
        raise ValueError("Only PDF, PNG, and JPG files are accepted")
    # Prefer the sniffed type when the declared extension disagrees.
    return magic_ext


def save_evidence_file(aid: int, qid: str, filename: str, data: bytes) -> tuple[str, str]:
    if not data:
        raise ValueError("Empty file")
    if len(data) > MAX_EVIDENCE_BYTES:
        raise ValueError("File too large (max 5MB)")
    q = safe_qid(qid)
    ext = detect_ext(data, filename)
    rel = pathlib.Path("assessments") / str(int(aid)) / f"{q}{ext}"
    dest = UPLOAD_ROOT / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    for old in dest.parent.glob(f"{q}.*"):
        if old.resolve() != dest.resolve():
            old.unlink()
    dest.write_bytes(data)
    original = pathlib.Path(filename or f"evidence{ext}").name[:200]
    return rel.as_posix(), original


def evidence_abs_path(rel: str) -> pathlib.Path:
    root = UPLOAD_ROOT.resolve()
    path = (UPLOAD_ROOT / rel).resolve()
    if path != root and root not in path.parents:
        raise ValueError("Invalid evidence path")
    return path


def upsert_response(
    db,
    assessment_id: int,
    qid: str,
    *,
    score: Any = UNSET,
    gate_result: Any = UNSET,
    comment: Any = UNSET,
    evidence_path: Any = UNSET,
    evidence_name: Any = UNSET,
):
    """Insert or update one response. Never deletes sibling rows."""
    q = safe_qid(qid)
    row = (
        db.query(models.Response)
        .filter_by(assessment_id=assessment_id, qid=q)
        .one_or_none()
    )
    if row is None:
        row = models.Response(assessment_id=assessment_id, qid=q)
        db.add(row)
    if score is not UNSET:
        row.score = score
    if gate_result is not UNSET:
        row.gate_result = gate_result
    if comment is not UNSET:
        row.comment = comment
    if evidence_path is not UNSET:
        row.evidence_path = evidence_path
    if evidence_name is not UNSET:
        row.evidence_name = evidence_name
    row.answered_at = utcnow()
    db.flush()
    return row


def response_out(r: models.Response) -> dict:
    return {
        "qid": r.qid,
        "score": r.score,
        "gate_result": r.gate_result,
        "comment": r.comment,
        "has_evidence": bool(r.evidence_path),
        "evidence_name": r.evidence_name,
        "answered_at": iso_utc(r.answered_at),
    }


def is_answered(q, r) -> bool:
    """Whether this applicable question has a real answer (NA needs a reason)."""
    if r is None:
        return False
    if q.qtype == "Maturity":
        return r.score is not None
    if r.gate_result in ("Pass", "Fail"):
        return True
    if r.gate_result == "NA" and (r.comment or "").strip():
        return True
    return False
