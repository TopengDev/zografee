#!/usr/bin/env python3
"""zografee engine — shared Gemini image client.

Consolidates the validated 2026-06-15 patterns:
  - key resolution (secrets.env first, then .claude.json fallback — secrets.env
    has been observed to drop its GOOGLE_AI_API_KEY line, so .claude.json is the
    reliable source)
  - text->image generation (gemini-2.5-flash-image for cheap ideation)
  - image+text->image editing / hi-res re-render (gemini-3-pro-image @ 2K/4K)
  - direct REST (bypasses the flaky @ycse/nanobanana MCP entirely)

CLI:
  python3 gemini.py gen "<prompt>" out.png [--model flash|pro] [--aspect 3:4] [--size 1K|2K|4K]
  python3 gemini.py edit in.png "<instruction>" out.png [--model pro] [--size 4K]
  python3 gemini.py models
"""
import json, base64, os, sys, time, urllib.request, urllib.error

FLASH = "gemini-2.5-flash-image"      # cheap ideation variants
FLASH31 = "gemini-3.1-flash-image"
PRO = "gemini-3-pro-image"            # Nano Banana Pro — native 2K/4K, final pass
_ALIAS = {"flash": FLASH, "flash31": FLASH31, "pro": PRO}

_API = "https://generativelanguage.googleapis.com/v1beta/models"


def resolve_key():
    """secrets.env first, then walk .claude.json for the first GOOGLE_AI_API_KEY."""
    import re
    p = os.path.expanduser("~/.claude/secrets.env")
    if os.path.exists(p):
        for line in open(p):
            m = re.search(r'GOOGLE_AI_API_KEY=["\']?([^"\'\s]+)', line)
            if m and m.group(1).startswith("AIza"):
                return m.group(1)
    def walk(o):
        if isinstance(o, dict):
            if o.get("GOOGLE_AI_API_KEY"):
                return o["GOOGLE_AI_API_KEY"]
            for v in o.values():
                r = walk(v)
                if r:
                    return r
        elif isinstance(o, list):
            for v in o:
                r = walk(v)
                if r:
                    return r
    k = walk(json.load(open(os.path.expanduser("~/.claude.json"))))
    if not k:
        raise RuntimeError("no GOOGLE_AI_API_KEY in secrets.env or .claude.json")
    return k


def _model(name):
    return _ALIAS.get(name, name)


def _post(model, parts, aspect="3:4", size=None, timeout=300):
    cfg = {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": aspect}}
    if size:
        cfg["imageConfig"]["imageSize"] = size
    body = {"contents": [{"parts": parts}], "generationConfig": cfg}
    url = f"{_API}/{_model(model)}:generateContent?key={resolve_key()}"
    def _attempt():
        req = urllib.request.Request(url, data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
        return json.load(urllib.request.urlopen(req, timeout=timeout))
    # retry transient errors (503/429/5xx, network); fall back if imageSize unsupported
    retries, d, last = 4, None, None
    for i in range(retries):
        try:
            d = _attempt(); break
        except urllib.error.HTTPError as e:
            msg = e.read().decode(); last = f"HTTP {e.code}: {msg[:200]}"
            if size and ("imageSize" in msg or "image_size" in msg):
                cfg["imageConfig"].pop("imageSize", None); body["generationConfig"] = cfg; continue
            if e.code in (429, 500, 502, 503, 504) and i < retries - 1:
                time.sleep(2 * (i + 1)); continue
            raise RuntimeError(f"Gemini {last}")
        except urllib.error.URLError as e:
            last = f"network: {e}"
            if i < retries - 1:
                time.sleep(2 * (i + 1)); continue
            raise RuntimeError(f"Gemini {last}")
    if d is None:
        raise RuntimeError(f"Gemini failed after {retries} tries: {last}")
    parts_out = d.get("candidates", [{}])[0].get("content", {}).get("parts", [])
    imgs = [p for p in parts_out if "inlineData" in p]
    if not imgs:
        raise RuntimeError(f"no image returned: {json.dumps(d)[:300]}")
    return base64.b64decode(imgs[0]["inlineData"]["data"])


def generate(prompt, out, model=FLASH, aspect="3:4", size=None):
    """text -> image."""
    data = _post(model, [{"text": prompt}], aspect, size)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    open(out, "wb").write(data)
    return out


def edit(image_path, prompt, out, model=FLASH, aspect="3:4", size=None):
    """image + instruction -> image (refine / hi-res re-render)."""
    src = base64.b64encode(open(image_path, "rb").read()).decode()
    mime = "image/png" if image_path.lower().endswith("png") else "image/jpeg"
    parts = [{"inlineData": {"mimeType": mime, "data": src}}, {"text": prompt}]
    data = _post(model, parts, aspect, size)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    open(out, "wb").write(data)
    return out


def list_image_models():
    url = f"{_API}?key={resolve_key()}"
    d = json.load(urllib.request.urlopen(url, timeout=60))
    out = []
    for m in d.get("models", []):
        n = m.get("name", "")
        if "image" in n or "imagen" in n:
            out.append(n.replace("models/", ""))
    return sorted(set(out))


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        print(__doc__); sys.exit(0)
    cmd = a[0]
    def opt(flag, default=None):
        return a[a.index(flag) + 1] if flag in a else default
    if cmd == "models":
        print("\n".join(list_image_models()))
    elif cmd == "gen":
        out = generate(a[1], a[2], model=opt("--model", "flash"),
                       aspect=opt("--aspect", "3:4"), size=opt("--size"))
        print("wrote", out)
    elif cmd == "edit":
        out = edit(a[1], a[2], a[3], model=opt("--model", "pro"),
                   aspect=opt("--aspect", "3:4"), size=opt("--size", "4K"))
        print("wrote", out)
    else:
        print("unknown cmd:", cmd); sys.exit(1)
