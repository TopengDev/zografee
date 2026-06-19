#!/usr/bin/env python3
"""zografee engine — ULTRA-THOROUGH reference analyzer (measure, don't eyeball).

Born 2026-06-15 after repeatedly missing subtle details by trusting a gestalt
glance at a downsampled view (warm-cream vs the real cool off-white, off-black vs
pure black, etc.). This extracts OBJECTIVE measured data so the analysis step
catches every subtle color/tone:
  - exact dimensions + aspect
  - dominant palette (hex + pixel share) — every distinct color
  - background color sampled at clean points + gradient (T->B, L->R)
  - grain/noise (per-channel stddev on a flat patch)
  - tonal field (blurred down-grid) — reveals gradients/vignettes

Pair this with: high-zoom region crops (read letterforms/rules/textures) +
a structured template + an OUTPUT-vs-REFERENCE diff after rendering.

  python3 analyze_ref.py <image> [--bg x,y x,y ...]
"""
import subprocess, sys, json


def _mg(args):
    return subprocess.check_output(["magick", *args], text=True).strip()


def dims(img):
    w, h = _mg([img, "-format", "%w %h", "info:"]).split()
    return int(w), int(h)


def palette(img, n=14):
    out = _mg([img, "-depth", "8", "-colors", str(n), "-format", "%c", "histogram:info:"])
    rows = []
    for line in out.splitlines():
        line = line.strip()
        if ":" in line and "#" in line:
            cnt = line.split(":")[0].strip()
            hexv = "#" + line.split("#")[1][:6]
            rows.append((int(cnt) if cnt.isdigit() else 0, hexv))
    rows.sort(reverse=True)
    return rows


def pixel(img, x, y):
    return _mg([img, "-format", f"%[pixel:p{{{x},{y}}}]", "info:"])


def tier_height(img, box, thresh="78%"):
    """Cap-height (px) of the tallest text in a region: crop -> threshold -> trim.
    box = 'WxH+X+Y'. Returns int px (0 if none found)."""
    try:
        out = subprocess.check_output(
            ["magick", img, "-crop", box, "+repage", "-threshold", thresh, "-trim", "info:"],
            text=True, stderr=subprocess.DEVNULL)
        import re
        m = re.search(r"\b(\d+)x(\d+)\b", out)
        return int(m.group(2)) if m else 0
    except Exception:
        return 0


def typographic_scale(img, tiers):
    """tiers = {name: 'WxH+X+Y'}. Returns {name: {px, pct_of_H}} + ratios vs the
    smallest tier. THE SCALE IS A SPEC TO ENFORCE, not a vibe:
      - Satori route: set each element fontSize ~= pct_of_H/100 * canvasH (exact).
      - Gemini route: state the ratios in the prompt, then RE-MEASURE the output
        and iterate until the tier ratios match (a 5:2:1 ref must not become 11:3:1).
    Lesson 2026-06-15 (crypto): matched the headline by feel, let body shrink to
    half its proper size -> hierarchy too extreme. Measure + enforce the ratios."""
    H = dims(img)[1]
    out = {n: {"px": tier_height(img, b), } for n, b in tiers.items()}
    for n in out:
        out[n]["pct_of_H"] = round(out[n]["px"] / H * 100, 1)
    base = min((v["px"] for v in out.values() if v["px"]), default=1) or 1
    for n in out:
        out[n]["ratio"] = round(out[n]["px"] / base, 1)
    return out


def gradient(img):
    w, h = dims(img)
    tb = [pixel(img, 12, int(h * f)) for f in (0.05, 0.35, 0.65, 0.95)]
    lr = [pixel(img, int(w * f), int(h * 0.55)) for f in (0.02, 0.5, 0.92)]
    return {"top_to_bottom@x12": tb, "left_to_right@y55%": lr}


def grain(img, box="60x60+12+12"):
    sd = _mg([img, "-crop", box, "+repage",
              "-format", "%[fx:standard_deviation.r] %[fx:standard_deviation.g] %[fx:standard_deviation.b]", "info:"])
    return sd


def tonal_field(img, cols=5, rows=7):
    out = _mg([img, "-resize", f"{cols}x{rows}!", "-depth", "8", "txt:-"])
    import re
    hexes = re.findall(r"#[0-9A-F]{6}", out)
    return [hexes[i:i + cols] for i in range(0, len(hexes), cols)]


def report(img):
    w, h = dims(img)
    r = {
        "image": img, "dims": f"{w}x{h}", "aspect": round(w / h, 4),
        "bg_clean_samples": {pt: pixel(img, *map(int, pt.split(","))) for pt in ("10,10", "12,12")},
        "gradient": gradient(img),
        "grain_stddev_topleft": grain(img),
        "palette": palette(img),
        "tonal_field": tonal_field(img),
    }
    return r


if __name__ == "__main__":
    print(json.dumps(report(sys.argv[1]), indent=2))
