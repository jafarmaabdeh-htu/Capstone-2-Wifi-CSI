"""Classification metrics for the session page and tools/metrics.py (numpy-free, offline).

From (true, predicted) pairs: confusion matrix, accuracy, balanced accuracy, per-class precision, recall,
F1 and support, and macro-F1; as a dict, as Markdown and as CSV rows."""
from __future__ import annotations

from collections import Counter


def from_pairs(pairs: list[tuple[str, str]], classes: list[str] | None = None) -> dict:
    """Metrics of (true, predicted) pairs. Classes: the true labels (and any predicted one), sorted."""
    if classes is None:
        classes = sorted({a for a, _ in pairs} | {b for _, b in pairs})
    n = len(pairs)
    conf = {c: dict(Counter(b for a, b in pairs if a == c)) for c in classes}
    per = {}
    for c in classes:
        tp = sum(1 for a, b in pairs if a == c and b == c)
        fp = sum(1 for a, b in pairs if a != c and b == c)
        fn = sum(1 for a, b in pairs if a == c and b != c)
        p = tp / (tp + fp) if tp + fp else None
        r = tp / (tp + fn) if tp + fn else None
        f = 2 * p * r / (p + r) if p is not None and r is not None and p + r > 0 else (0.0 if r is not None else None)
        per[c] = {"precision": p, "recall": r, "f1": f, "support": tp + fn}
    true_classes = [c for c in classes if per[c]["support"]]
    recalls = [per[c]["recall"] for c in true_classes]
    f1s = [per[c]["f1"] for c in true_classes]
    return {"n": n, "classes": classes, "confusion": conf,
            "accuracy": sum(1 for a, b in pairs if a == b) / n if n else None,
            "balanced_accuracy": sum(recalls) / len(recalls) if recalls else None,
            "macro_f1": sum(f1s) / len(f1s) if f1s else None, "per_class": per,
            "chance": 1 / len(true_classes) if true_classes else None}


def _pct(v):
    return "–" if v is None else f"{100 * v:.0f} %"


def markdown(title: str, m: dict, unit: str = "windows") -> str:
    """A Markdown block: headline numbers, per-class table, confusion matrix (rows: truth)."""
    if not m or not m.get("n"):
        return f"### {title}\n\nNo data yet.\n"
    cls = m["classes"]
    out = [f"### {title}", "",
           f"{m['n']} {unit}: accuracy **{_pct(m['accuracy'])}**, balanced accuracy {_pct(m['balanced_accuracy'])}, "
           f"macro-F1 **{m['macro_f1']:.2f}** (chance about {_pct(m['chance'])}).", "",
           "| Class | Precision | Recall | F1 | Support |", "|---|---|---|---|---|"]
    for c in cls:
        v = m["per_class"][c]
        f1 = "–" if v["f1"] is None else f"{v['f1']:.2f}"
        out.append(f"| {c} | {_pct(v['precision'])} | {_pct(v['recall'])} | {f1} | {v['support']} |")
    out += ["", "Confusion (rows: truth, columns: what the page said):", "",
            "| truth \\ said | " + " | ".join(cls) + " |", "|---|" + "---|" * len(cls)]
    for a in cls:
        out.append(f"| {a} | " + " | ".join(str(m["confusion"].get(a, {}).get(b, 0)) for b in cls) + " |")
    return "\n".join(out) + "\n"


def csv_rows(name: str, m: dict) -> list[list]:
    """Rows: report, class, precision, recall, f1, support; then report, 'confusion', truth, said, count."""
    rows = []
    if not m or not m.get("n"):
        return rows
    rows.append([name, "ALL", m["accuracy"], m["balanced_accuracy"], m["macro_f1"], m["n"]])
    for c, v in m["per_class"].items():
        rows.append([name, c, v["precision"], v["recall"], v["f1"], v["support"]])
    for a in m["classes"]:
        for b in m["classes"]:
            rows.append([name, "confusion", a, b, m["confusion"].get(a, {}).get(b, 0), ""])
    return rows


DEFAULT_SITE = "home-downstairs"     # "Home, Down Stairs": every session before D-035 was recorded there
SITE_ALIASES = {"site-1": "home-downstairs"}


def blind_tests(side: dict) -> list[dict]:
    """The scored blind tests of a session, each with the session's site and the model's site."""
    site = SITE_ALIASES.get(side.get("site"), side.get("site")) or DEFAULT_SITE
    out = []
    for s in side.get("segments", []):
        if s.get("kind") == "test" and not s.get("deleted") and s.get("truth"):
            ms = SITE_ALIASES.get(s.get("model_site"), s.get("model_site")) or site
            out.append({**s, "site": site, "model_site": ms})
    return out


def test_metrics(tests: list[dict]) -> tuple[dict, dict]:
    """(one answer per test, every page update while a place was named). Naming no place at all is the
    answer "Empty" (nobody moving), right for an empty-house test and wrong for a room."""
    per_test = from_pairs([(s["truth"], s.get("predicted") or "Empty") for s in tests])
    win_pairs = []
    for s in tests:
        for said, k in (s.get("pred_counts") or {}).items():
            win_pairs += [(s["truth"], said)] * int(k)
    return per_test, from_pairs(win_pairs)


def session_report(side: dict, model_info: dict | None = None) -> tuple[str, list[list]]:
    """Markdown and CSV rows for a session sidecar: blind tests (one answer per test, and per 0.5 s step
    while the page named a place), split into in-site and cross-site when the model came from another
    place (D-035), and the room model's honest check."""
    site = SITE_ALIASES.get(side.get("site"), side.get("site")) or DEFAULT_SITE
    tests = blind_tests(side)
    info = model_info or side.get("model") or {}
    check = (info.get("place") or {}).get("check") or {}
    md = [f"# Metrics: {side.get('raw_file', 'session').replace('.csi.txt', '')}", "",
          f"Site: **{site}**" + (f"; room model trained at {info.get('site') or DEFAULT_SITE}" if info else ""), ""]
    rows = []
    in_site = [t for t in tests if t["model_site"] == site]
    if tests:
        md += ["### Blind tests one by one", "",
               "| # | Time | Truth | Page said | Share of named time | Named (moving) | Paused (interference) | Checks |",
               "|---|---|---|---|---|---|---|---|"]
        for t in tests:
            counts = t.get("pred_counts") or {}
            named = sum(counts.values())
            total = t.get("updates") or round((t.get("duration") or 60) / 0.2)   # Balanced: one update per 0.2 s
            share = f"{100 * t.get('predicted_share', 0):.0f} %" if t.get("predicted") else "–"
            paused = "–" if t.get("paused_updates") is None else f"{100 * t['paused_updates'] / max(total, 1):.0f} %"
            checks = "; ".join(t.get("quality") or [])
            md.append(f"| {t.get('id', '')} | {t.get('start_wall', '')} | {t['truth']} | {t.get('predicted') or 'nothing (Empty)'} | "
                      f"{share} | {100 * named / max(total, 1):.0f} % | {paused} | {checks} |")
        md.append("")
    per_test, per_window = test_metrics(in_site)
    md.append(markdown("Blind tests, one answer per test", per_test, "tests"))
    md.append(markdown("Blind tests, every page update while a place was named", per_window, "updates"))
    rows += csv_rows(f"{site}: blind tests per test", per_test) + csv_rows(f"{site}: blind tests per step", per_window)
    for other in sorted({t["model_site"] for t in tests} - {site}):
        cross = [t for t in tests if t["model_site"] == other]
        pt, pw = test_metrics(cross)
        md.append(markdown(f"Cross-site: model trained at {other}, tested at {site}, one answer per test", pt, "tests"))
        md.append(markdown(f"Cross-site: model trained at {other}, tested at {site}, every 0.5 s", pw, "steps"))
        rows += csv_rows(f"{other}->{site}: blind tests per test", pt) + csv_rows(f"{other}->{site}: blind tests per step", pw)
    if check.get("pairs_summary"):
        hm = check["pairs_summary"]
        md.append(markdown(f"Room model, honest check ({check.get('method')}), every 0.5 s", hm, "steps"))
        rows += csv_rows("room model honest check per step", hm)
        if check.get("segments_summary"):
            md.append(markdown("Room model, honest check, one answer per walk (majority)", check["segments_summary"], "walks"))
            rows += csv_rows("room model honest check per walk", check["segments_summary"])
        if "time split" in str(check.get("method")):
            md.append("Note: this check tests inside the same walks, so it overstates the accuracy. Record two walks "
                      "per place for an honest check.\n")
    elif check:
        md.append(f"Room model check: {check.get('method')}, accuracy {_pct(check.get('accuracy'))} "
                  "(trained before per-class metrics were stored).\n")
    return "\n".join(md), rows


def multi_report(sides: list[dict]) -> tuple[str, list[list]]:
    """Across sessions: blind tests per site (model trained at the same site) and per cross-site pair
    (trained at A, tested at B), one answer per test and per step (D-035)."""
    tests = [t for side in sides for t in blind_tests(side)]
    md, rows = ["# Metrics across sessions", ""], []
    groups: dict[tuple[str, str], list[dict]] = {}
    for t in tests:
        groups.setdefault((t["model_site"], t["site"]), []).append(t)
    if not groups:
        return "# Metrics across sessions\n\nNo scored blind tests yet.\n", rows
    md += ["| Trained at | Tested at | Tests | Accuracy (per test) | Macro-F1 (per test) | Accuracy (per step) |",
           "|---|---|---|---|---|---|"]
    for (a, b), ts in sorted(groups.items()):
        pt, pw = test_metrics(ts)
        kind = "in-site" if a == b else "cross-site"
        mf1 = "–" if pt["macro_f1"] is None else f"{pt['macro_f1']:.2f}"
        md.append(f"| {a} | {b} ({kind}) | {pt['n']} | {_pct(pt['accuracy'])} | {mf1} | {_pct(pw['accuracy'])} |")
        rows += csv_rows(f"{a}->{b}: per test", pt) + csv_rows(f"{a}->{b}: per step", pw)
    md.append("")
    for (a, b), ts in sorted(groups.items()):
        pt, _ = test_metrics(ts)
        md.append(markdown(f"Trained at {a}, tested at {b}", pt, "tests"))
    return "\n".join(md), rows
