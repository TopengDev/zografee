"""zografee — shadow-mode TASTE JUDGE (Step 4 of the autonomy roadmap).

An LLM-vision critic whose ONLY job is to predict which candidate Christopher
picks, applying HIS seeded taste profile (profile.json). Runs in SHADOW behind
the human gate: it guesses, Christopher picks, we log agreement%. It never
decides anything until a content_type's agreement clears the bar.

Model = Claude Sonnet (the evaluation model per infra policy). Direct REST,
retry-on-transient, image payloads downscaled for token economy + API limits.

Public API:
  predict(candidates, facets, brief, ref_path) -> verdict dict
  log_prediction(job, phase, facets, candidates, verdict, brief) -> record   # human_pick=None
  record_human_pick(job, phase, human_pick) -> record                        # fills agree
  agreement_stats() -> dict                                                   # overall + per facet/phase
CLI: python3 shadow.py stats
"""
import os, sys, json, base64, subprocess, tempfile, hashlib, urllib.request, urllib.error, datetime

ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"
MODEL = "claude-sonnet-4-6"          # evaluation model (infra policy: Sonnet for eval)
HERE = os.path.dirname(os.path.abspath(__file__))
PROFILE = os.path.join(HERE, "profile.json")
SHADOW_LOG = os.path.join(HERE, "shadow.jsonl")
_MEDIA = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg",
          "webp": "image/webp", "gif": "image/gif"}


def _now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def _key():
    k = os.environ.get("ANTHROPIC_API_KEY")
    if k:
        return k
    p = os.path.expanduser("~/.claude/secrets.env")
    if os.path.exists(p):
        for line in open(p):
            line = line.strip()
            if line.startswith("ANTHROPIC_API_KEY="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise RuntimeError("ANTHROPIC_API_KEY not found (env or ~/.claude/secrets.env)")


def _prep(path, max_side=1024):
    """Downscale to <=max_side long edge so payloads stay small + within API limits."""
    th = hashlib.md5((path + str(max_side)).encode()).hexdigest()[:12]
    out = os.path.join(tempfile.gettempdir(), f"zjudge_{th}.png")
    if not os.path.exists(out):
        subprocess.run(["magick", path, "-resize", f"{max_side}x{max_side}>", out],
                       check=True, capture_output=True)
    return out


def _img_block(path):
    prepped = _prep(path)
    data = open(prepped, "rb").read()
    return {"type": "image",
            "source": {"type": "base64", "media_type": "image/png",
                       "data": base64.b64encode(data).decode()}}


def _call(content, model=MODEL, max_tokens=1200, retries=4):
    body = json.dumps({"model": model, "max_tokens": max_tokens,
                       "messages": [{"role": "user", "content": content}]}).encode()
    last = None
    for i in range(retries):
        req = urllib.request.Request(ANTHROPIC_URL, data=body, method="POST", headers={
            "x-api-key": _key(), "anthropic-version": "2023-06-01",
            "content-type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                d = json.loads(r.read())
            return d["content"][0]["text"]
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}: {e.read()[:300]}"
            if e.code not in (429, 500, 502, 503, 529):
                raise RuntimeError(last)
        except (urllib.error.URLError, TimeoutError) as e:
            last = str(e)
        # backoff (no Math.random; deterministic)
        subprocess.run(["sleep", str(2 * (i + 1))])
    raise RuntimeError(f"anthropic call failed after {retries} tries: {last}")


def _instruction(profile, facets, brief, ids, has_ref):
    facets = facets or {}
    ct = facets.get("content_type", "")
    note = profile.get("facet_notes", {}).get(ct, "")
    P = "\n".join(f"  [{p['id']} | {p['polarity']} | w={p.get('weight')}] {p['statement']}"
                  for p in profile["principles"])
    R = "\n".join(profile["rubric"])
    refline = ("You will see the REFERENCE image first (what he is converging toward), then "
               "the candidates.\n") if has_ref else ("There is no single reference image; the "
               "candidates ARE the board he is choosing among.\n")
    return (
        f"You are predicting which design CHRISTOPHER picks. Judge as HIM, using HIS taste "
        f"profile below — not generic design-school rules. His logged picks are ground truth.\n\n"
        f"=== CHRISTOPHER'S TASTE PROFILE (v{profile.get('version')}) ===\n"
        f"North star: {profile.get('north_star')}\n\nPRINCIPLES:\n{P}\n\nDECISION RUBRIC:\n{R}\n\n"
        f"=== THIS DECISION ===\n"
        f"Brief: {brief or '(none)'}\nFacets: {json.dumps(facets)}\n"
        f"Facet note: {note or '(none)'}\nCandidate ids: {ids}\n\n{refline}")


_OUTPUT_SPEC = (
    "Now decide. Return ONLY a JSON object (no prose, no code fence) with exactly these keys:\n"
    '{"predicted_pick": "<one candidate id>", "tie": ["<id>", ...], '
    '"confidence": <int 0-100>, "ranking": ["<id>", ...], "why": "<one paragraph grounded in the principles>"}\n'
    '"predicted_pick" = your single best guess of his pick.\n'
    'TIE: first rank all candidates. If your TOP TWO are within ~15 points of each other AND both '
    'fully satisfy P1-P3, he very likely likes BOTH (principle P8) — set "tie" to those two ids '
    '(predicted_pick first). Only leave "tie" = [] when ONE candidate clearly leads the rest.\n'
    'CONFIDENCE: calibrate to the actual margin between your top two — 50 = near coin-flip, '
    '65 = slight lean, 75 = clear lean, 85 = strong, 95 = near-certain. Do NOT default to a round '
    'middle number; if it is a close call SAY SO with a low number. Different decisions should get '
    'different confidences.\n'
    '"ranking" = all candidate ids best-to-worst.')


def _parse(text, ids):
    t = text.strip()
    if t.startswith("```"):
        t = t.split("```", 2)[1]
        if t.startswith("json"):
            t = t[4:]
    a, b = t.find("{"), t.rfind("}")
    if a >= 0 and b > a:
        t = t[a:b + 1]
    d = json.loads(t)
    pick = d.get("predicted_pick")
    tie = [x for x in (d.get("tie") or []) if x in ids]
    return {"predicted": pick if pick in ids else (ids[0] if ids else None),
            "tie": tie, "confidence": int(d.get("confidence", 0) or 0),
            "ranking": [x for x in (d.get("ranking") or []) if x in ids],
            "why": (d.get("why") or "").strip()}


def predict(candidates, facets=None, brief="", ref_path=None, profile_path=PROFILE,
            model=MODEL):
    """candidates: [{id, path}]. Returns {predicted, tie, confidence, ranking, why}."""
    profile = json.load(open(profile_path))
    ids = [c["id"] for c in candidates]
    content = [{"type": "text", "text": _instruction(profile, facets, brief, ids, bool(ref_path))}]
    if ref_path:
        content.append({"type": "text", "text": "REFERENCE (converging toward this):"})
        content.append(_img_block(ref_path))
    for c in candidates:
        content.append({"type": "text", "text": f"CANDIDATE [{c['id']}]:"})
        content.append(_img_block(c["path"]))
    content.append({"type": "text", "text": _OUTPUT_SPEC})
    return _parse(_call(content, model=model), ids)


# ---- shadow logging + agreement (the convergence metric) ----
def _append(path, rec):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def _read(path=SHADOW_LOG):
    if not os.path.exists(path):
        return []
    return [json.loads(l) for l in open(path) if l.strip()]


def log_prediction(job, phase, facets, candidates, verdict, brief="", shadow_path=SHADOW_LOG):
    """Call BEFORE showing Christopher the gate. human_pick stays None until he picks."""
    rec = {"ts": _now(), "job": job, "phase": phase, "facets": facets or {},
           "candidates": [c["id"] for c in candidates], "brief": brief,
           "judge_pick": verdict.get("predicted"), "judge_tie": verdict.get("tie") or [],
           "judge_confidence": verdict.get("confidence"), "judge_ranking": verdict.get("ranking") or [],
           "judge_why": verdict.get("why"), "human_pick": None,
           "agree_top1": None, "agree_exact": None, "model": MODEL}
    _append(shadow_path, rec)
    return rec


def _agree(judge_pick, judge_tie, human_pick):
    """top1 = judge's primary pick is among what he chose; exact = sets match."""
    human = set(human_pick if isinstance(human_pick, list) else [human_pick])
    judge_set = set(judge_tie) if judge_tie else {judge_pick}
    return (judge_pick in human), (judge_set == human)


def record_human_pick(job, phase, human_pick, shadow_path=SHADOW_LOG):
    """Fill the most recent OPEN (human_pick=None) record for job+phase, compute agreement."""
    recs = _read(shadow_path)
    for rec in reversed(recs):
        if rec["job"] == job and rec["phase"] == phase and rec.get("human_pick") is None:
            rec["human_pick"] = human_pick
            t1, ex = _agree(rec["judge_pick"], rec.get("judge_tie") or [], human_pick)
            rec["agree_top1"], rec["agree_exact"] = t1, ex
            with open(shadow_path, "w") as f:
                for r in recs:
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
            return rec
    raise RuntimeError(f"no open shadow record for {job}/{phase}")


def agreement_stats(shadow_path=SHADOW_LOG):
    recs = [r for r in _read(shadow_path) if r.get("human_pick") is not None]
    def pct(rs, key):
        rs = [r for r in rs if r.get(key) is not None]
        return None if not rs else round(100 * sum(1 for r in rs if r[key]) / len(rs), 1)
    out = {"n_scored": len(recs),
           "top1_pct": pct(recs, "agree_top1"), "exact_pct": pct(recs, "agree_exact"),
           "by_content_type": {}, "by_phase": {}}
    for r in recs:
        ct = (r.get("facets") or {}).get("content_type", "?")
        out["by_content_type"].setdefault(ct, []).append(r)
        out["by_phase"].setdefault(r["phase"], []).append(r)
    out["by_content_type"] = {k: {"n": len(v), "top1_pct": pct(v, "agree_top1"),
                                  "exact_pct": pct(v, "agree_exact")}
                              for k, v in out["by_content_type"].items()}
    out["by_phase"] = {k: {"n": len(v), "top1_pct": pct(v, "agree_top1"),
                           "exact_pct": pct(v, "agree_exact")}
                       for k, v in out["by_phase"].items()}
    return out


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "stats":
        print(json.dumps(agreement_stats(), indent=2))
    else:
        print(__doc__)
