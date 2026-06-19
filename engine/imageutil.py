#!/usr/bin/env python3
"""zografee engine — ImageMagick helpers (offline, no Pillow/network needed).

Validated 2026-06-15: luminance alpha-knockout, composite, Lanczos upscale.
Note: ImageMagick upscale is INTERPOLATION (no new detail) — for true hi-res use
generate.finalize() (Nano Banana Pro 4K). Use upscale() only for light bumps.
"""
import subprocess, os


def _run(args):
    subprocess.run(args, check=True)


def dims(path):
    out = subprocess.check_output(["identify", "-format", "%w %h", path]).decode().split()
    return int(out[0]), int(out[1])


def upscale(src, out, percent=230, sharpen=True):
    args = ["magick", src, "-filter", "Lanczos", "-resize", f"{percent}%"]
    if sharpen:
        args += ["-unsharp", "0x0.5+0.5+0.008"]
    args += [out]
    _run(args)
    return out


def alpha_knockout(src, out, level="3%,22%"):
    """Make the (near-)black background transparent via the image's own luminance.
    Better than `-transparent black` (won't punch holes in dark reflections)."""
    _run(["magick", src, "(", "+clone", "-colorspace", "Gray", "-level", level, ")",
          "-alpha", "off", "-compose", "CopyOpacity", "-composite", out])
    return out


def composite_over(base, overlay, out, x=0, y=0):
    _run(["magick", base, overlay, "-geometry", f"+{x}+{y}", "-compose", "over",
          "-composite", out])
    return out


if __name__ == "__main__":
    import sys
    if len(sys.argv) >= 4 and sys.argv[1] == "upscale":
        print(upscale(sys.argv[2], sys.argv[3],
                      percent=int(sys.argv[4]) if len(sys.argv) > 4 else 230))
    elif len(sys.argv) >= 4 and sys.argv[1] == "knockout":
        print(alpha_knockout(sys.argv[2], sys.argv[3]))
    else:
        print("usage: imageutil.py upscale|knockout <src> <out> [percent]")
