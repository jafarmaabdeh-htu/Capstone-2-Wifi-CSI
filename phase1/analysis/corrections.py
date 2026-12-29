"""Label corrections for a session: phase1/data/<stamp>_session.corrections.json next to the sidecar.

The raw recording and the sidecar keep the labels as recorded; analysis scripts apply these corrections in
memory after rebuilding the session. "relabel": a field that was set wrong when recording. "replaced": a step
that was recorded again (its redo takes its plan step; the original stays out of training).
"""
import json
from pathlib import Path


def load(side_path) -> dict:
    p = Path(side_path)
    p = p.with_name(p.name.removesuffix(".json") + ".corrections.json")
    return json.loads(p.read_text()) if p.exists() else {}


def apply(segments, corr: dict) -> dict:
    """Set the corrected labels on rebuilt segments (in memory). Returns {segment id: (field, recorded, corrected)}."""
    by_id, done = {s["id"]: s for s in segments}, {}
    for r in corr.get("relabel", []):
        s = by_id.get(r["segment"])
        if s is not None and s.get(r["field"]) == r["recorded"]:
            s[r["field"]] = r["corrected"]
            done[r["segment"]] = (r["field"], r["recorded"], r["corrected"])
    return done


def replaced(corr: dict) -> dict:
    """{original segment id: redo segment id}."""
    return {r["segment"]: r["by"] for r in corr.get("replaced", [])}
