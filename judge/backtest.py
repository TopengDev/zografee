"""zografee — shadow-judge BACKTEST.

Replays the seeded judge on Christopher's HISTORICAL picks (hand-mapped from the
ledger to the on-disk candidate images) and reports agreement%. Gives a
directional read on the seed judge NOW, instead of waiting for future jobs.

CAVEAT (honest): the taste profile was seeded partly from these same jobs' `why`
fields, so this is NOT a clean held-out metric — it's a sanity check that the
generalized principles, applied by a vision model looking at the actual images,
reproduce the picks. The trustworthy number comes from FUTURE jobs in shadow.

Testable events = ledger final_pick/reference_pick rows whose candidates are
image files on disk and whose `chosen` is one (or a tie set) of those images.
Skipped: rows where he rejected the whole board and supplied his own reference
(an out-of-band action the judge can't predict from images).
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shadow

J = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "jobs")


def _c(job, sub, *files):
    return [{"id": f.split("/")[0], "path": os.path.join(J, job, sub, f.split("/")[1])}
            for f in files]


# Each: (job, phase, facets, ref_path|None, candidates[{id,path}], chosen[list])
BACKTEST = [
    ("cozy-coffeeshop-poster", "reference_pick", {"content_type": "poster_illustrated"},
     None,
     [{"id": "ref-1", "path": f"{J}/cozy-coffeeshop-poster/refs/ref-1-bold-type-photo.png"},
      {"id": "ref-2", "path": f"{J}/cozy-coffeeshop-poster/refs/ref-2-watercolor-storefront.png"},
      {"id": "ref-3", "path": f"{J}/cozy-coffeeshop-poster/refs/ref-3-handdrawn-vintage.png"},
      {"id": "ref-4", "path": f"{J}/cozy-coffeeshop-poster/refs/ref-4-clean-pastel.png"},
      {"id": "ref-5", "path": f"{J}/cozy-coffeeshop-poster/refs/ref-5-lineart-mascot.png"}],
     ["ref-3"], "a cozy coffeeshop poster — pick the on-brief reference"),

    ("cozy-coffeeshop-poster", "final_pick", {"content_type": "poster_illustrated"},
     f"{J}/cozy-coffeeshop-poster/refs/ref-3-handdrawn-vintage.png",
     _c("cozy-coffeeshop-poster", "assets", "A/poster-A.png", "B/poster-B.png", "C/poster-C.png"),
     ["C"], "cozy coffeeshop poster, hand-drawn vintage style"),

    ("sab-poster-v2", "final_pick", {"content_type": "poster_darktech"},
     f"{J}/sab-poster-v2/refs/ref-azka.jpg",
     _c("sab-poster-v2", "assets", "A/azka-A.png", "B/azka-B.png"),
     ["A"], "SAB dark glowing AI-service poster"),

    ("crypto-trading-mastery", "final_pick", {"content_type": "poster_editorial_duotone"},
     f"{J}/crypto-trading-mastery/refs/ref.jpg",
     _c("crypto-trading-mastery", "assets", "A/crypto-A.png", "B/crypto-B.png"),
     ["A"], "crypto trading mastery duotone editorial poster"),

    ("gambling-misery-poster", "final_pick", {"content_type": "poster_editorial_collage"},
     f"{J}/gambling-misery-poster/refs/ref.jpg",
     _c("gambling-misery-poster", "assets", "A/gm-A.png", "B/gm-B.png"),
     ["A", "B"], "the misery of gambling, editorial-collage poster"),

    ("comifuro-peanutcomic-banner", "final_pick", {"content_type": "poster_editorial_collage"},
     f"{J}/comifuro-peanutcomic-banner/refs/ref.jpg",
     _c("comifuro-peanutcomic-banner", "assets", "peanut-A-4k/pc-A.png", "peanut-B-4k/pc-B.png"),
     ["peanut-A-4k", "peanut-B-4k"], "comifuro PeanutComic booth banner, vintage pulp-manga"),
]


def run():
    rows, n_ok = [], 0
    for job, phase, facets, ref, cands, chosen, brief in BACKTEST:
        missing = [c["path"] for c in cands if not os.path.exists(c["path"])]
        if ref and not os.path.exists(ref):
            missing.append(ref)
        if missing:
            print(f"SKIP {job}/{phase}: missing {missing}")
            continue
        v = shadow.predict(cands, facets=facets, brief=brief, ref_path=ref)
        t1, ex = shadow._agree(v["predicted"], v["tie"], chosen)
        n_ok += 1
        rows.append({"job": job, "phase": phase, "ct": facets["content_type"],
                     "human": chosen, "judge": v["predicted"], "tie": v["tie"],
                     "conf": v["confidence"], "top1": t1, "exact": ex, "why": v["why"]})
        mark = "EXACT" if ex else ("hit" if t1 else "MISS")
        tie = f" tie={v['tie']}" if v["tie"] else ""
        print(f"[{mark:5}] {job[:26]:26} {phase:14} human={str(chosen):22} "
              f"judge={v['predicted']}{tie} ({v['confidence']}%)")
        print(f"        why: {v['why'][:200]}")
    if n_ok:
        t1 = round(100 * sum(r["top1"] for r in rows) / n_ok, 1)
        ex = round(100 * sum(r["exact"] for r in rows) / n_ok, 1)
        print(f"\n=== BACKTEST: {n_ok} events | top1 agreement {t1}% | exact-set agreement {ex}% ===")
        print("(not held-out; directional. trustworthy number = future jobs in shadow.)")
    return rows


if __name__ == "__main__":
    run()
