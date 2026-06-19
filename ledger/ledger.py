#!/usr/bin/env python3
"""zografee — DECISION LEDGER.

Every decision (which reference, which final, what edit, what rejection) becomes
ONE labeled record. This is the training substrate the autonomous taste-judge will
converge against (north star: converge to Christopher's taste). No data -> no
learning, so this is logged from the very first human-gated run.

Global JSONL: zografee/ledger/decisions.jsonl  (+ optional mirror in the job dir)
Schema: see ledger/schema.md
"""
import json, os, datetime

LEDGER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "decisions.jsonl")
PHASES = ("brief", "reference_pick", "final_pick", "edit", "rejection")


def _now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def log_decision(job, content_type, phase, *, brief="", facets=None, candidates=None,
                 chosen=None, why="", rejected=None, notes="", decided_by="human",
                 job_dir=None, ts=None):
    """Append a decision record.

    candidates: list of {id, descriptor, [source/url]} shown at this decision point.
    chosen:     id of the picked candidate (or None for brief/rejection rows).
    why:        the REASON (high-signal — this is what makes convergence fast).
    facets:     {content_type, brand, audience, platform, style_tags:[...]}.
    decided_by: "human" now; later "judge" (shadow) / "judge_auto" (autonomous).
    """
    assert phase in PHASES, f"phase must be one of {PHASES}"
    rec = {
        "ts": ts or _now(), "job": job, "content_type": content_type, "phase": phase,
        "facets": facets or {}, "brief": brief, "candidates": candidates or [],
        "chosen": chosen, "why": why, "rejected": rejected or [], "notes": notes,
        "decided_by": decided_by,
    }
    os.makedirs(os.path.dirname(LEDGER), exist_ok=True)
    with open(LEDGER, "a") as f:
        f.write(json.dumps(rec) + "\n")
    if job_dir:
        try:  # mirror is best-effort; the global ledger is the source of truth
            with open(os.path.join(job_dir, "decisions.jsonl"), "a") as f:
                f.write(json.dumps(rec) + "\n")
        except OSError:
            pass
    return rec


def read(filters=None):
    if not os.path.exists(LEDGER):
        return []
    out = []
    for line in open(LEDGER):
        line = line.strip()
        if not line:
            continue
        r = json.loads(line)
        if filters and not all(r.get(k) == v for k, v in filters.items()):
            continue
        out.append(r)
    return out


def stats():
    from collections import Counter
    recs = read()
    return {
        "total": len(recs),
        "by_phase": dict(Counter(r["phase"] for r in recs)),
        "by_content_type": dict(Counter(r["content_type"] for r in recs)),
        "picks_with_why": sum(1 for r in recs if r["phase"].endswith("pick") and r["why"]),
    }


if __name__ == "__main__":
    import sys
    print(json.dumps(stats() if (len(sys.argv) > 1 and sys.argv[1] == "stats") else read(), indent=2))
