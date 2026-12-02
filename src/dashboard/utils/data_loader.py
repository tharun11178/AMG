"""Safe pure-Python data loaders with path-restriction and missing-column guards."""

import csv
import json
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

from src.dashboard.config import ALLOWED_DATA_ROOTS, PROJECT_ROOT


class UnsafePathError(ValueError):
    """Raised if a requested path falls outside approved repository directories."""


def resolve_safe_path(candidate: Path, allowed_roots: Tuple[Path, ...] = ALLOWED_DATA_ROOTS) -> Path:
    """Resolve candidate path and confirm it lies strictly inside approved directories."""
    resolved = candidate.resolve()
    for root in allowed_roots:
        r_root = root.resolve()
        if resolved == r_root or r_root in resolved.parents:
            return resolved
    raise UnsafePathError(f"Path {candidate} is outside allowed directories.")


def load_csv_records(
    path: Path,
    required_columns: Optional[Iterable[str]] = None,
) -> Dict[str, Any]:
    """Load CSV into structured result without mutating or inventing missing values."""
    try:
        safe = resolve_safe_path(path, (*ALLOWED_DATA_ROOTS, PROJECT_ROOT / "data"))
    except UnsafePathError as exc:
        return {"ok": False, "error": str(exc), "rows": [], "columns": [], "path": str(path)}

    if not safe.exists():
        return {"ok": False, "error": f"Missing file: {safe.name}", "rows": [], "columns": [], "path": str(safe)}

    try:
        with safe.open("r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            fieldnames = list(reader.fieldnames or [])
            if required_columns:
                missing = [c for c in required_columns if c not in fieldnames]
                if missing:
                    return {
                        "ok": False,
                        "error": f"Missing required columns in {safe.name}: {missing}",
                        "rows": [],
                        "columns": fieldnames,
                        "path": str(safe),
                    }
            rows = [dict(row) for row in reader]
        if not rows:
            return {
                "ok": False,
                "error": f"Empty dataset: {safe.name} contains 0 rows.",
                "rows": [],
                "columns": fieldnames,
                "path": str(safe),
            }
        return {"ok": True, "error": None, "rows": rows, "columns": fieldnames, "path": str(safe)}
    except Exception as exc:
        return {"ok": False, "error": f"Failed reading {safe.name}: {exc}", "rows": [], "columns": [], "path": str(safe)}


def load_json_document(path: Path) -> Dict[str, Any]:
    """Safely load JSON dictionary/list with explicit error reporting."""
    try:
        safe = resolve_safe_path(path)
    except UnsafePathError as exc:
        return {"ok": False, "error": str(exc), "data": None, "path": str(path)}

    if not safe.exists():
        return {"ok": False, "error": f"Missing JSON artifact: {safe.name}", "data": None, "path": str(safe)}

    try:
        data = json.loads(safe.read_text(encoding="utf-8"))
        return {"ok": True, "error": None, "data": data, "path": str(safe)}
    except Exception as exc:
        return {"ok": False, "error": f"Corrupt JSON {safe.name}: {exc}", "data": None, "path": str(safe)}
