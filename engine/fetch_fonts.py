#!/usr/bin/env python3
"""zografee engine — free font fetcher (Google Fonts -> Satori-compatible WOFF).

The old-Firefox-UA trick on the CSS2 API returns .woff (Satori supports woff,
NOT woff2; an MSIE UA returns EOT which Satori can't use). Validated 2026-06-15.

  python3 fetch_fonts.py "family=Space+Grotesk:wght@500;700&family=Inter:wght@300;400" fonts/
"""
import os, re, sys, urllib.request

OLD_FF = "Mozilla/5.0 (X11; Linux x86_64; rv:10.0) Gecko/20100101 Firefox/10.0"


def fetch(css2_query, outdir="fonts"):
    """css2_query = the family spec, e.g. 'family=Inter:wght@300;400&family=Caveat:wght@700'."""
    url = "https://fonts.googleapis.com/css2?" + css2_query
    css = urllib.request.urlopen(
        urllib.request.Request(url, headers={"User-Agent": OLD_FF}), timeout=60
    ).read().decode()
    os.makedirs(outdir, exist_ok=True)
    got = []
    for b in re.findall(r"@font-face\s*{([^}]*)}", css):
        fam = re.search(r"font-family:\s*'([^']+)'", b)
        wgt = re.search(r"font-weight:\s*(\d+)", b)
        src = re.search(r"src:\s*url\((https://[^)]+\.woff)\)", b)
        if not (fam and wgt and src):
            continue
        name = fam.group(1).replace(" ", "")
        fn = os.path.join(outdir, f"{name}-{wgt.group(1)}.woff")
        if not os.path.exists(fn):
            data = urllib.request.urlopen(
                urllib.request.Request(src.group(1), headers={"User-Agent": OLD_FF}), timeout=60
            ).read()
            open(fn, "wb").write(data)
        got.append(fn)
    return got


# handy genre -> free Google font shortlist (taste-match starting points)
GENRE_FONTS = {
    "grotesque_display": ["Space Grotesk", "Archivo", "Anton"],
    "humanist_sans": ["Inter", "Hanken Grotesk"],
    "mono": ["Space Mono", "JetBrains Mono", "IBM Plex Mono"],
    "handwritten": ["Caveat", "Shantell Sans", "Patrick Hand", "Pangolin"],
    "serif_editorial": ["Fraunces", "Playfair Display", "Libre Caslon Text"],
    "rounded": ["Fredoka", "Baloo 2", "Quicksand"],
}

if __name__ == "__main__":
    q = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else "fonts"
    for f in fetch(q, out):
        print("got", f)
