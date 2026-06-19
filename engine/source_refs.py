#!/usr/bin/env python3
"""zografee engine — reference sourcing (browser route).

Validated on Dribbble 2026-06-15. Requires qutebrowser + qb_proxy (port 9222)
+ agent-browser (the /agent-browser skill stack). Photo route (Pexels/Unsplash
APIs) is deferred until those free keys exist.

  python3 source_refs.py "cozy coffee shop poster" refs/ 8
"""
import subprocess, os, json, time, urllib.request, urllib.parse, sys

CDP = "9222"
ENV = {**os.environ, "AGENT_BROWSER_CDP": CDP}
SITES = {
    "dribbble": "https://dribbble.com/search/shots/popular?q={q}",
    "behance":  "https://www.behance.net/search/projects?search={q}",
}
_CDN = {"dribbble": "dribbble.com/userupload", "behance": "mir-s3-cdn-cf.behance.net"}


def _ab(*args, timeout=60):
    return subprocess.run(["agent-browser", *args], env=ENV,
                          capture_output=True, text=True, timeout=timeout)


def _eval(js, timeout=60):
    out = _ab("eval", js, timeout=timeout).stdout.strip()
    for parse in (lambda s: json.loads(json.loads(s)), json.loads):
        try:
            return parse(out)
        except Exception:
            continue
    return None


def proxy_up():
    try:
        urllib.request.urlopen(f"http://localhost:{CDP}/json/version", timeout=5)
        return True
    except Exception:
        return False


def source(query, outdir, n=8, site="dribbble", settle=5):
    """Scrape a design site for n reference candidates. Returns list of dicts
    {id, descriptor, path, source}. Curate/dedupe to the final board separately."""
    if not proxy_up():
        raise RuntimeError("qb proxy (9222) unreachable — start qutebrowser + qb_proxy")
    os.makedirs(outdir, exist_ok=True)
    url = SITES[site].format(q=urllib.parse.quote(query))
    _ab("tab", "new", url, timeout=30)
    time.sleep(settle)
    _ab("scroll", "down", "600")
    time.sleep(1.5)
    cdn = _CDN[site]
    js = ("JSON.stringify(Array.from(document.querySelectorAll('img'))"
          ".map(i=>({s:i.src||'',a:i.alt||''}))"
          f".filter(x=>x.s.includes('{cdn}')&&x.a.length>3))")
    items = _eval(js) or []
    seen, cands = set(), []
    ua = {"User-Agent": "Mozilla/5.0"}
    for it in items:
        base = it["s"].split("?")[0]
        if base in seen:
            continue
        seen.add(base)
        try:
            data = urllib.request.urlopen(urllib.request.Request(base, headers=ua), timeout=40).read()
            if len(data) < 8000:
                continue
            idx = len(cands) + 1
            p = os.path.join(outdir, f"cand-{idx}.png")
            open(p, "wb").write(data)
            cands.append({"id": f"cand-{idx}", "descriptor": it["a"][:80],
                          "path": p, "source": base})
            if len(cands) >= n:
                break
        except Exception:
            continue
    _ab("close")
    return cands


if __name__ == "__main__":
    q = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else "refs"
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 8
    for c in source(q, out, n):
        print(c["id"], "-", c["descriptor"])
